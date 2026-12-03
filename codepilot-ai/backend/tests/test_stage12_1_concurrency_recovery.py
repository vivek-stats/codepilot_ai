"""Stage 12.1 Audit Suite: Scheduler Concurrency, Durable Locks, and Crash Recovery.

Verifies:
1. Simultaneous manual triggers: first acquires lock, second receives 409 Conflict.
2. Scheduled trigger racing with active manual trigger: safely skips duplicate execution.
3. Multiple requests arriving during active run: all return 409 Conflict.
4. Durable file-backed pipeline lock with TTL expiration and stale lock recovery.
5. Server restart during problem selection / generation / validation: recovered to 'failed' with crash message.
6. Server restart during 'pending_review': PRESERVED as 'pending_review' for human review.
7. Zombie run cleanup force-releases dangling pipeline locks.
8. Corrupted / truncated scheduler_state.json: recovers safely without crashing.
9. Missed-run catch-up policies: 'run_immediately' vs 'skip_and_notify'.
"""
import asyncio
import json
import os
import tempfile
import time
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import AsyncMock, patch, MagicMock

from fastapi.testclient import TestClient

from app.main import app
from app.config import settings
from app.store import (
    acquire_pipeline_lock,
    cleanup_zombie_runs,
    get_pipeline_lock_info,
    get_run,
    get_scheduler_state,
    is_pipeline_locked,
    list_runs,
    release_pipeline_lock,
    save_run,
    update_run,
    save_scheduler_state,
    DEFAULT_SCHEDULER_STATE,
)
from app.scheduler_manager import scheduler_manager, compute_next_run


class TestStage121ConcurrencyRecovery(unittest.TestCase):
    """Test durable concurrency locks, race conditions, and crash recovery."""

    def setUp(self):
        self.client = TestClient(app)
        # Ensure lock is released before each test
        release_pipeline_lock(force=True)

    def tearDown(self):
        release_pipeline_lock(force=True)

    def test_01_two_simultaneous_manual_triggers_conflict(self):
        """When a manual pipeline run is active, a second simultaneous manual trigger returns 409 Conflict."""
        # Simulate active lock held by Run 1
        acquired = acquire_pipeline_lock(owner_id="manual-run-1", ttl_seconds=60)
        self.assertTrue(acquired)
        self.assertTrue(is_pipeline_locked())

        # Second trigger should immediately receive 409 Conflict
        resp = self.client.post("/api/run", json={"problem_id": "two-sum"})
        self.assertEqual(resp.status_code, 409)
        self.assertIn("already in progress", resp.json()["detail"].lower())

        # Second trigger via scheduler endpoint should also receive 409 Conflict
        resp_sched = self.client.post("/api/scheduler/trigger", json={"problem_id": "two-sum"})
        self.assertEqual(resp_sched.status_code, 409)
        self.assertIn("already in progress", resp_sched.json()["detail"].lower())

        # Clean up
        release_pipeline_lock(owner_id="manual-run-1")
        self.assertFalse(is_pipeline_locked())

    def test_02_scheduled_racing_with_manual_skips_gracefully(self):
        """When APScheduler cron fires while a manual run is in progress, it skips without error or double-execution."""
        acquire_pipeline_lock(owner_id="active-manual-run", ttl_seconds=60)

        # Execute scheduled pipeline while lock is held
        res = asyncio.run(scheduler_manager.run_scheduled_pipeline())
        self.assertEqual(res.get("status"), "skipped")
        self.assertIn("already in progress", res.get("reason", "").lower())

        release_pipeline_lock(owner_id="active-manual-run")

    def test_03_multiple_requests_during_active_run_rejected(self):
        """Multiple concurrent requests while pipeline is running all receive 409 Conflict."""
        acquire_pipeline_lock(owner_id="long-running-agent", ttl_seconds=120)

        for _ in range(5):
            resp = self.client.post("/api/run")
            self.assertEqual(resp.status_code, 409)

        release_pipeline_lock(owner_id="long-running-agent")

    def test_04_durable_lock_ttl_expiration_recovery(self):
        """If a worker process dies mid-run, expired lock TTL allows subsequent runs to acquire the lock."""
        # Acquire lock with 0-second TTL (immediately expired)
        acquire_pipeline_lock(owner_id="dead-process", ttl_seconds=0)
        time.sleep(0.05)

        # Check lock is detected as stale/expired
        self.assertFalse(is_pipeline_locked())

        # New owner can acquire
        acquired = acquire_pipeline_lock(owner_id="new-active-run", ttl_seconds=60)
        self.assertTrue(acquired)
        self.assertEqual(get_pipeline_lock_info()["owner_id"], "new-active-run")

        release_pipeline_lock(owner_id="new-active-run")

    def test_05_restart_during_problem_selection_recovers_to_failed(self):
        """Runs in 'running' state during restart are transitioned to 'failed' with crash message."""
        run = {
            "id": "crash-test-selecting-001",
            "trigger": "manual",
            "problem": {"id": "two-sum", "title": "Two Sum"},
            "status": "running",
            "step": "selecting",
            "validation_status": "not_run",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        save_run(run)

        cleaned = cleanup_zombie_runs()
        self.assertIn("crash-test-selecting-001", cleaned)

        recovered = get_run("crash-test-selecting-001")
        self.assertEqual(recovered["status"], "failed")
        self.assertIn("interrupted by server restart", recovered.get("error", "").lower())

    def test_06_restart_during_generation_recovers_to_failed(self):
        """Runs in 'generating' state during restart are transitioned to 'failed'."""
        run = {
            "id": "crash-test-generating-002",
            "trigger": "manual",
            "problem": {"id": "two-sum", "title": "Two Sum"},
            "status": "generating",
            "step": "generating",
            "generation_status": "in_progress",
            "validation_status": "not_run",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        save_run(run)

        cleaned = cleanup_zombie_runs()
        self.assertIn("crash-test-generating-002", cleaned)

        recovered = get_run("crash-test-generating-002")
        self.assertEqual(recovered["status"], "failed")
        self.assertEqual(recovered["generation_status"], "failed")

    def test_07_restart_during_docker_validation_recovers_to_failed(self):
        """Runs in 'validating' or 'repairing' state during restart are transitioned to 'failed'."""
        run = {
            "id": "crash-test-validating-003",
            "trigger": "manual",
            "problem": {"id": "two-sum", "title": "Two Sum"},
            "status": "validating",
            "step": "validating",
            "validation_status": "in_progress",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        save_run(run)

        cleaned = cleanup_zombie_runs()
        self.assertIn("crash-test-validating-003", cleaned)

        recovered = get_run("crash-test-validating-003")
        self.assertEqual(recovered["status"], "failed")
        self.assertEqual(recovered["validation_status"], "failed")

    def test_08_restart_during_pending_review_is_preserved(self):
        """Runs in 'pending_review' MUST NOT be failed on server restart; they remain pending for human review."""
        run = {
            "id": "safe-pending-review-004",
            "trigger": "scheduled",
            "problem": {"id": "two-sum", "title": "Two Sum"},
            "status": "pending_review",
            "step": "awaiting_approval",
            "validation_status": "passed",
            "review_status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        save_run(run)

        cleaned = cleanup_zombie_runs()
        self.assertNotIn("safe-pending-review-004", cleaned)

        preserved = get_run("safe-pending-review-004")
        self.assertEqual(preserved["status"], "pending_review")
        self.assertEqual(preserved["review_status"], "pending")
        self.assertEqual(preserved["validation_status"], "passed")

    def test_09_zombie_cleanup_releases_dangling_pipeline_locks(self):
        """cleanup_zombie_runs releases any persistent pipeline lock held at time of restart."""
        acquire_pipeline_lock(owner_id="crashed-run-123", ttl_seconds=600)
        self.assertTrue(is_pipeline_locked())

        cleanup_zombie_runs()
        self.assertFalse(is_pipeline_locked())

    def test_10_corrupted_scheduler_state_file_recovery(self):
        """When scheduler_state.json contains invalid/corrupted JSON, get_scheduler_state falls back gracefully."""
        data_dir = Path(settings.data_dir)
        state_file = data_dir / "scheduler_state.json"
        original_content = state_file.read_text(encoding="utf-8") if state_file.exists() else None

        try:
            # Clear memory cache so it attempts to read corrupted disk file
            from app.store import _memory_scheduler_state
            _memory_scheduler_state.clear()

            # Write corrupted JSON
            state_file.write_text("{corrupt: true, invalid json !!!", encoding="utf-8")

            # Must not raise exception, falls back to defaults
            state = get_scheduler_state()
            self.assertIsInstance(state, dict)
            self.assertEqual(state.get("timezone"), "Asia/Kolkata")
            self.assertEqual(state.get("hour"), 9)
            self.assertEqual(state.get("minute"), 0)
            self.assertIsInstance(state.get("missed_runs"), list)
        finally:
            if original_content is not None:
                state_file.write_text(original_content, encoding="utf-8")
            else:
                save_scheduler_state(DEFAULT_SCHEDULER_STATE)

    def test_11_missed_run_recovery_policies(self):
        """Verify missed-run handling under both run_immediately and skip_and_notify policies."""
        # Mock list_runs to empty so prior test runs do not mask missed run detection
        with patch("app.scheduler_manager.list_runs", return_value=[]):
            # 1. Test skip_and_notify policy
            save_scheduler_state({
                "catchup_policy": "skip_and_notify",
                "paused": False,
                "enabled": True,
                "hour": 0,  # Midnight (already passed today)
                "minute": 0,
                "timezone": "Asia/Kolkata",
            })

            with patch("app.agent.run_daily_agent", new_callable=AsyncMock) as mock_agent:
                event = asyncio.run(scheduler_manager.check_and_handle_missed_runs())
                self.assertIsNotNone(event)
                self.assertEqual(event["policy"], "skip_and_notify")
                # Agent should NOT have been called under skip_and_notify
                mock_agent.assert_not_called()

            # 2. Test run_immediately policy
            save_scheduler_state({
                "catchup_policy": "run_immediately",
                "paused": False,
                "enabled": True,
                "hour": 0,
                "minute": 0,
                "timezone": "Asia/Kolkata",
            })

            with patch("app.agent.run_daily_agent", new_callable=AsyncMock) as mock_agent:
                event = asyncio.run(scheduler_manager.check_and_handle_missed_runs())
                self.assertIsNotNone(event)
                self.assertEqual(event["policy"], "run_immediately")

    def test_12_409_response_carries_active_run_and_lock_info(self):
        """When 409 is returned, response contains structured active_run and lock info."""
        run = {
            "id": "active-test-409-run",
            "trigger": "manual",
            "problem": {"id": "two-sum", "title": "Two Sum"},
            "status": "running",
            "step": "generating",
            "validation_status": "not_run",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        save_run(run)
        acquire_pipeline_lock(owner_id="active-test-409-run", ttl_seconds=60)

        resp = self.client.post("/api/run", json={"problem_id": "two-sum"})
        self.assertEqual(resp.status_code, 409)
        data = resp.json()
        self.assertIn("already in progress", data["detail"].lower())
        self.assertIn("active_run", data)
        self.assertIn("lock", data)
        self.assertEqual(data["active_run"]["id"], "active-test-409-run")
        self.assertEqual(data["active_run"]["step"], "generating")
        self.assertTrue(data["lock"]["locked"])
        self.assertEqual(data["lock"]["owner_id"], "active-test-409-run")

        update_run("active-test-409-run", {"status": "passed"})
        release_pipeline_lock(force=True)

    def test_13_orphan_lock_auto_recovery(self):
        """When lock is held but no run is active and age > 15s, is_pipeline_locked auto-recovers."""
        from app.store import _atomic_write_json, _PIPELINE_LOCK_FILE, _memory_runs
        past_iso = (datetime.now(timezone.utc) - timedelta(seconds=20)).isoformat()
        _atomic_write_json(_PIPELINE_LOCK_FILE, {
            "locked": True,
            "owner_id": "orphan-owner",
            "acquired_at": past_iso,
            "ttl_seconds": 600,
            "expires_at": time.time() + 580,
        })
        for r in _memory_runs:
            if r.get("status") in ("started", "running", "generating", "validating", "repairing"):
                r["status"] = "failed"
        _atomic_write_json("runs.json", _memory_runs)

        self.assertFalse(is_pipeline_locked())
        self.assertFalse(get_pipeline_lock_info()["locked"])

    def test_14_agent_status_and_recover_endpoints(self):
        """GET /api/agent/status and POST /api/agent/recover function properly."""
        acquire_pipeline_lock(owner_id="busy-agent", ttl_seconds=60)

        resp = self.client.get("/api/agent/status")
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()["locked"])
        self.assertTrue(resp.json()["is_busy"])

        rec_resp = self.client.post("/api/agent/recover")
        self.assertEqual(rec_resp.status_code, 200)
        self.assertEqual(rec_resp.json()["status"], "recovered")
        self.assertTrue(rec_resp.json()["released"])

        self.assertFalse(is_pipeline_locked())


if __name__ == "__main__":
    unittest.main()

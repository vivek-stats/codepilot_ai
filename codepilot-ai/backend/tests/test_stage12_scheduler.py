import unittest
from datetime import datetime, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo
from fastapi.testclient import TestClient

from app.main import app
from app.scheduler_manager import scheduler_manager
from app.store import (
    get_scheduler_state,
    save_scheduler_state,
    cleanup_zombie_runs,
    save_run,
    get_run,
)


class TestStage12Scheduler(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        # Reset scheduler state for testing
        save_scheduler_state({
            "timezone": "Asia/Kolkata",
            "hour": 9,
            "minute": 0,
            "enabled": True,
            "paused": False,
            "catchup_policy": "run_immediately",
            "last_run_date": None,
            "last_run_timestamp": None,
            "last_run_id": None,
            "last_run_status": None,
            "missed_runs": [],
        })

    def test_01_scheduler_status_endpoint(self):
        """Verify GET /api/scheduler/status returns complete operational state."""
        resp = self.client.get("/api/scheduler/status")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()

        self.assertEqual(data["timezone"], "Asia/Kolkata")
        self.assertEqual(data["hour"], 9)
        self.assertEqual(data["minute"], 0)
        self.assertTrue(data["enabled"])
        self.assertFalse(data["paused"])
        self.assertFalse(data["is_paused"])
        self.assertEqual(data["catchup_policy"], "run_immediately")
        self.assertIn("next_run_at", data)
        self.assertIn("server_time_ist", data)

    def test_02_pause_and_resume(self):
        """Verify scheduler pause and resume endpoints and state transitions."""
        # Pause
        resp = self.client.post("/api/scheduler/pause")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["paused"])
        self.assertEqual(data["status"], "paused")

        # Status reflects paused
        status_resp = self.client.get("/api/scheduler/status")
        self.assertTrue(status_resp.json()["paused"])
        self.assertEqual(status_resp.json()["status"], "paused")

        # Resume
        resume_resp = self.client.post("/api/scheduler/resume")
        self.assertEqual(resume_resp.status_code, 200)
        resume_data = resume_resp.json()
        self.assertFalse(resume_data["paused"])

    def test_03_config_update(self):
        """Verify updating scheduler hour, minute, and catchup policy."""
        payload = {
            "hour": 10,
            "minute": 30,
            "catchup_policy": "skip_and_notify",
        }
        resp = self.client.post("/api/scheduler/config", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["hour"], 10)
        self.assertEqual(data["minute"], 30)
        self.assertEqual(data["catchup_policy"], "skip_and_notify")

        # Restore default
        scheduler_manager.update_config(hour=9, minute=0, catchup_policy="run_immediately")

    def test_04_next_run_calculation_in_asia_kolkata(self):
        """Verify next run calculation correctly uses Asia/Kolkata timezone."""
        next_run = scheduler_manager.get_next_run_time()
        self.assertIsNotNone(next_run)
        self.assertEqual(str(next_run.tzinfo), "Asia/Kolkata")
        self.assertEqual(next_run.hour, 9)
        self.assertEqual(next_run.minute, 0)

        # Next run should be in the future
        now_ist = datetime.now(ZoneInfo("Asia/Kolkata"))
        self.assertGreater(next_run, now_ist)

    def test_05_prevent_duplicate_runs_same_day(self):
        """Verify that a run on the same calendar day in Asia/Kolkata prevents duplicate execution."""
        now_ist = datetime.now(ZoneInfo("Asia/Kolkata"))
        today_str = now_ist.strftime("%Y-%m-%d")

        # Simulate a completed run today
        state = get_scheduler_state()
        state["last_run_date"] = today_str
        save_scheduler_state(state)

        # Trigger scheduled run check
        import asyncio
        result = asyncio.run(scheduler_manager.run_scheduled_pipeline())
        self.assertEqual(result.get("status"), "skipped")
        self.assertIn("Already executed today", result.get("reason", ""))

    def test_06_zombie_run_cleanup_on_restart(self):
        """Verify that interrupted/crashed runs are recovered to failed status."""
        test_run_id = "test-zombie-run-stage12"
        save_run({
            "id": test_run_id,
            "status": "validating",
            "generation_status": "generated",
            "validation_status": "in_progress",
            "created_at": datetime.now(ZoneInfo("UTC")).isoformat(),
        })

        # Run cleanup
        cleaned_runs = cleanup_zombie_runs()
        self.assertIsInstance(cleaned_runs, list)
        self.assertIn(test_run_id, cleaned_runs)

        # Check run status
        zombie_run = get_run(test_run_id)
        self.assertIsNotNone(zombie_run)
        self.assertEqual(zombie_run.get("status"), "failed")
        self.assertEqual(zombie_run.get("validation_status"), "failed")
        self.assertIn("interrupted by server restart", zombie_run.get("error", "").lower())

    def test_07_missed_run_detection(self):
        """Verify missed run detection handles downtime correctly."""
        now_ist = datetime.now(ZoneInfo("Asia/Kolkata"))
        yesterday_str = (now_ist - timedelta(days=2)).strftime("%Y-%m-%d")

        state = get_scheduler_state()
        state["last_run_date"] = yesterday_str
        state["catchup_policy"] = "skip_and_notify"
        save_scheduler_state(state)

        import asyncio
        # Mock list_runs to return empty list so we simulate downtime with no prior runs today
        with patch("app.scheduler_manager.list_runs", return_value=[]):
            detected = asyncio.run(scheduler_manager.check_and_handle_missed_runs())
            scheduled_today = now_ist.replace(hour=state["hour"], minute=state["minute"], second=0, microsecond=0)
            if now_ist > scheduled_today:
                self.assertIsNotNone(detected)
                self.assertEqual(detected["date"], now_ist.strftime("%Y-%m-%d"))
                fresh_state = get_scheduler_state()
                self.assertGreater(len(fresh_state.get("missed_runs", [])), 0)


if __name__ == "__main__":
    unittest.main()

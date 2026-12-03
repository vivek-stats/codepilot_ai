"""Stage 12.1 Audit Suite: Full Daily Pipeline Integration Test.

Tests the complete end-to-end lifecycle:
1. Scheduled / Manual Trigger
2. Adaptive Selection with empirical compatibility scoring
3. AI Generation
4. Universal Dynamic Harness Construction
5. Real Isolated Docker Container Validation
6. Stage 11 Bounded Self-Repair (if tests fail)
7. Transition to 'pending_review'
8. Explicit User Review & Approval
9. Validated GitHub Sync
10. Gated LeetCode Submission
11. Adaptive Analytics & Practice Streaks calculation in Asia/Kolkata
12. Dashboard & State Consistency
"""
import asyncio
import unittest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient

from app.main import app
from app.config import settings
from app.runner import _docker_available
from app.store import (
    get_run,
    save_github_config,
    save_leetcode_config,
    save_scheduler_state,
    release_pipeline_lock,
)


class TestStage121E2EPipeline(unittest.TestCase):
    """Full end-to-end pipeline integration test with real Docker validation."""

    def setUp(self):
        self.client = TestClient(app)
        release_pipeline_lock(force=True)

        save_github_config({
            "token": "gho_mock_e2e_token",
            "repo": "test-user/leetcode-solutions",
            "branch": "main",
            "auto_sync": True,
        })
        save_leetcode_config({
            "session": "mock_e2e_leetcode_session",
            "csrftoken": "mock_e2e_csrftoken",
            "username": "e2e_tester",
            "auto_submit": False,
        })
        save_scheduler_state({
            "enabled": True,
            "paused": False,
            "timezone": "Asia/Kolkata",
            "hour": 9,
            "minute": 0,
        })

    def tearDown(self):
        release_pipeline_lock(force=True)

    def test_e2e_full_daily_lifecycle_with_real_docker(self):
        """Execute complete pipeline: selection -> generation -> Docker -> review -> approval -> sync -> submit -> analytics."""
        docker_ok = _docker_available()
        if not docker_ok:
            self.skipTest("Docker daemon unavailable on host")

        # Mock Ollama generation to return known working Two Sum solutions
        mock_gen_response = {
            "status": "success",
            "solutions": {
                "python": {
                    "code": (
                        "class Solution:\n"
                        "    def twoSum(self, nums: list[int], target: int) -> list[int]:\n"
                        "        lookup = {}\n"
                        "        for i, num in enumerate(nums):\n"
                        "            complement = target - num\n"
                        "            if complement in lookup:\n"
                        "                return [lookup[complement], i]\n"
                        "            lookup[num] = i\n"
                        "        return []\n"
                    ),
                    "approach": "Hash map single pass",
                    "time_complexity": "O(n)",
                    "space_complexity": "O(n)",
                }
            },
            "generation_provenance": {
                "model": "qwen2.5-coder:3b",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        }

        # Mock external GitHub and LeetCode network endpoints
        mock_gh_res = {
            "status": "synced",
            "repository": "test-user/leetcode-solutions",
            "branch": "main",
            "commit_sha": "e2e_commit_sha_123456",
            "files": [{"path": "solutions/two-sum/python/solution.py", "status": "synced"}],
        }

        mock_lc_res = {
            "status": "submitted",
            "verdict": "accepted",
            "id": "e2e-sub-7890",
            "runtime": "48 ms",
            "memory": "17.2 MB",
        }

        with patch("app.agent.generate_solutions", new_callable=AsyncMock, return_value=mock_gen_response), \
             patch("app.agent.sync_run_to_github", new_callable=AsyncMock, return_value=mock_gh_res), \
             patch("app.main.sync_run_to_github", new_callable=AsyncMock, return_value=mock_gh_res), \
             patch("app.main.submit_run_to_leetcode", new_callable=AsyncMock, return_value=mock_lc_res):

            # Step 1: Trigger Daily Practice Pipeline
            resp = self.client.post("/api/run", json={"problem_id": "two-sum", "language": "python"})
            self.assertEqual(resp.status_code, 200, f"Trigger failed: {resp.text}")
            run_data = resp.json()
            run_id = run_data["id"]

            # Step 2: Verify Real Docker Validation Passed
            self.assertEqual(run_data["validation_status"], "passed")
            val_res = run_data.get("validation_result", {})
            self.assertEqual(val_res.get("status"), "passed")
            py_res = val_res.get("languages", {}).get("python", {})
            self.assertEqual(py_res.get("status"), "passed")
            self.assertGreater(py_res.get("tests_passed", 0), 0)

            # Step 3: Verify Status is 'pending_review'
            self.assertEqual(run_data["status"], "pending_review")
            self.assertEqual(run_data["review_status"], "pending")
            self.assertEqual(run_data["step"], "awaiting_approval")

            # Step 4: Verify Selection Rationale and Compatibility
            rationale = run_data.get("selection_rationale", {})
            self.assertIn("score", rationale)
            self.assertEqual(run_data["target_language"], "python")

            # Step 5: Check Dashboard before approval
            dash_resp = self.client.get("/api/dashboard")
            self.assertEqual(dash_resp.status_code, 200)
            dash = dash_resp.json()
            self.assertEqual(dash["scheduler"]["timezone"], "Asia/Kolkata")

            # Step 6: User Approves Run with submit=True and sync=True
            approve_resp = self.client.post(
                f"/api/runs/{run_id}/approve",
                json={"submit": True, "sync": True},
            )
            self.assertEqual(approve_resp.status_code, 200)
            approved_data = approve_resp.json()
            self.assertEqual(approved_data["status"], "approved")

            # Step 7: Verify Sync and Submission verdicts
            self.assertIsNotNone(approved_data["sync"])
            self.assertEqual(approved_data["sync"]["commit_sha"], "e2e_commit_sha_123456")
            self.assertIsNotNone(approved_data["submission"])
            self.assertIn(approved_data["submission"].get("verdict"), ("accepted", "queued"))

            # Step 8: Verify Run Record in Store
            final_run = get_run(run_id)
            self.assertEqual(final_run["status"], "approved")
            self.assertEqual(final_run["review_status"], "approved")

            # Step 9: Verify Analytics Streaks in Asia/Kolkata
            streaks_resp = self.client.get("/api/analytics/streaks")
            self.assertEqual(streaks_resp.status_code, 200)
            streaks = streaks_resp.json()
            self.assertEqual(streaks.get("timezone"), "Asia/Kolkata")
            self.assertGreaterEqual(streaks.get("current_streak", 0), 1)


if __name__ == "__main__":
    unittest.main()

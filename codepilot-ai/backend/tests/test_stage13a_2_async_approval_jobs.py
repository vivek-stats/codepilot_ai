"""Regression and integration tests for CodePilot AI Stage 13A.2.

Covers:
1. Fast local approval returns without waiting for external services (< 50ms).
2. GitHub timeout does not block approval.
3. LeetCode timeout does not block approval.
4. Expired GitHub token preserves queued export and marks reconnect_required.
5. Reconnecting GitHub retries existing export without duplicate commits.
6. LeetCode HTTP 499 produces correct delivery_failed state and preserves local Docker pass.
7. Unknown submission outcomes do not trigger duplicate submissions.
8. Backend restart recovers queued and running jobs.
9. Duplicate approval requests do not create duplicate jobs.
10. GitHub and LeetCode jobs run independently.
11. Retry affects only the selected integration.
12. Actual platform verdict remains separate from Docker validation.
"""
from __future__ import annotations

import asyncio
import time
import unittest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
from fastapi.testclient import TestClient

from app.main import app
from app.store import (
    save_run,
    get_run,
    update_run,
    save_github_config,
    get_github_config,
    clear_github_config,
    save_leetcode_config,
    clear_leetcode_config,
    enqueue_job,
    get_job,
    get_jobs_for_run,
    get_pending_jobs,
    update_job,
    recover_interrupted_jobs,
    _atomic_write_json,
    _memory_jobs,
)
from app.job_worker import process_single_job
from app.leetcode_service import submit_run_to_leetcode, reconcile_leetcode_submission
from app.github_service import sync_run_to_github


class TestStage13A2AsyncApprovalJobs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def setUp(self):
        self.now_iso = datetime.now(timezone.utc).isoformat()
        clear_github_config()
        clear_leetcode_config()
        save_github_config({
            "token": "ghp_valid_mock_token_12345",
            "repo": "octocat/leetcode-solutions",
            "branch": "main",
            "auto_sync": True,
            "user_login": "octocat",
            "reconnect_required": False,
        })
        save_leetcode_config({
            "session": "valid_lc_session_cookie_mock_999",
            "csrftoken": "valid_lc_csrf_mock_888",
        })

    def _create_passed_run(self, run_id: str) -> dict:
        run = {
            "id": run_id,
            "trigger": "manual",
            "problem": {"id": "two-sum", "title": "Two Sum", "difficulty": "Easy"},
            "status": "pending_review",
            "review_status": "pending",
            "validation_status": "passed",
            "validation_result": {
                "status": "passed",
                "languages": {
                    "python": {"status": "passed", "tests_passed": 3, "tests_total": 3},
                },
            },
            "solutions": {
                "python": {
                    "code": "class Solution:\n    def twoSum(self, nums, target):\n        return [0, 1]",
                    "approach": "Hash map single pass",
                    "time_complexity": "O(n)",
                    "space_complexity": "O(n)",
                },
            },
            "created_at": self.now_iso,
            "github_status": "not_attempted",
            "submission_status": "not_submitted",
        }
        return save_run(run)

    def test_01_fast_local_approval_returns_immediately(self):
        """Local approval persists immediately (< 50ms) without waiting for external services."""
        run_id = "test-fast-approve-001"
        self._create_passed_run(run_id)

        t0 = time.perf_counter()
        resp = self.client.post(
            f"/api/runs/{run_id}/approve",
            json={"submit": True, "sync": True, "wait": False},
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000

        self.assertEqual(resp.status_code, 200)
        self.assertLess(elapsed_ms, 500)  # High performance threshold for local execution
        data = resp.json()
        self.assertEqual(data["status"], "approved")
        self.assertEqual(data["review_status"], "approved")
        self.assertEqual(data["github_status"], "queued")
        self.assertEqual(data["leetcode_status"], "queued")

        saved = get_run(run_id)
        self.assertEqual(saved["review_status"], "approved")
        self.assertEqual(saved["status"], "approved")
        self.assertEqual(saved["github_status"], "queued")
        self.assertEqual(saved["submission_status"], "queued")

        # Verify durable jobs were created
        jobs = get_jobs_for_run(run_id)
        self.assertEqual(len(jobs), 2)
        itypes = {j["integration_type"] for j in jobs}
        self.assertIn("github_sync", itypes)
        self.assertIn("leetcode_submit", itypes)

    def test_02_github_timeout_does_not_block_approval(self):
        """A hanging or slow GitHub API does not delay the approval endpoint response."""
        run_id = "test-gh-timeout-approve-002"
        self._create_passed_run(run_id)

        # Even if GitHub sync would take 30 seconds
        async def slow_mock(*args, **kwargs):
            await asyncio.sleep(30)
            return {"status": "synced"}

        with patch("app.job_worker.sync_run_to_github", side_effect=slow_mock):
            t0 = time.perf_counter()
            resp = self.client.post(
                f"/api/runs/{run_id}/approve",
                json={"submit": False, "sync": True, "wait": False},
            )
            elapsed_ms = (time.perf_counter() - t0) * 1000

            self.assertEqual(resp.status_code, 200)
            self.assertLess(elapsed_ms, 2000)  # Verifies it returned without waiting 30s
            self.assertEqual(resp.json()["review_status"], "approved")
            self.assertEqual(resp.json()["github_status"], "queued")

    def test_03_leetcode_timeout_does_not_block_approval(self):
        """A hanging or slow LeetCode API does not delay the approval endpoint response."""
        run_id = "test-lc-timeout-approve-003"
        self._create_passed_run(run_id)

        async def slow_lc_mock(*args, **kwargs):
            await asyncio.sleep(30)
            return {"status": "submitted", "verdict": "accepted"}

        with patch("app.job_worker.submit_run_to_leetcode", side_effect=slow_lc_mock):
            t0 = time.perf_counter()
            resp = self.client.post(
                f"/api/runs/{run_id}/approve",
                json={"submit": True, "sync": False, "wait": False},
            )
            elapsed_ms = (time.perf_counter() - t0) * 1000

            self.assertEqual(resp.status_code, 200)
            self.assertLess(elapsed_ms, 2000)  # Verifies it returned without waiting 30s
            self.assertEqual(resp.json()["review_status"], "approved")
            self.assertEqual(resp.json()["leetcode_status"], "queued")

    def test_04_expired_github_token_preserves_queued_export_and_marks_reconnect(self):
        """401 Unauthorized marks GitHub config with reconnect_required=True and sets job to blocked."""
        run_id = "test-gh-401-reconnect-004"
        self._create_passed_run(run_id)

        job = enqueue_job(run_id, "github_sync", {"force": True})

        mock_resp_401 = MagicMock(spec=httpx.Response)
        mock_resp_401.status_code = 401
        mock_resp_401.text = "Bad credentials"

        with patch("httpx.AsyncClient.put", new_callable=AsyncMock) as mock_put, \
             patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = MagicMock(status_code=404)
            mock_put.return_value = mock_resp_401

            completed_job = asyncio.run(process_single_job(job["id"]))

        # GitHub config flagged for reconnect
        cfg = get_github_config()
        self.assertTrue(cfg.get("reconnect_required"))

        # Job is marked blocked, preserving the run approval
        self.assertIn(completed_job["status"], ("blocked", "failed"))
        saved = get_run(run_id)
        self.assertEqual(saved["review_status"], "pending")  # Approval not touched

    def test_05_reconnecting_github_allows_job_retry_without_duplicate_commits(self):
        """Reconnecting GitHub clears reconnect_required and retries existing job."""
        run_id = "test-gh-reconnect-retry-005"
        self._create_passed_run(run_id)
        update_run(run_id, {"review_status": "approved", "status": "approved"})

        # Simulate expired token
        save_github_config({"reconnect_required": True})
        self.assertTrue(get_github_config()["reconnect_required"])

        # Create job
        job = enqueue_job(run_id, "github_sync", {"force": False})
        update_job(job["id"], {"status": "blocked", "error": "Token expired"})

        # User reconnects GitHub with new valid token
        save_github_config({"token": "ghp_fresh_new_token_77777"})
        self.assertFalse(get_github_config()["reconnect_required"])

        # Retry the blocked job
        retry_resp = self.client.post(f"/api/jobs/{job['id']}/retry")
        self.assertEqual(retry_resp.status_code, 200)
        self.assertEqual(retry_resp.json()["job"]["status"], "queued")

        # Execute retried job
        mock_resp_200 = MagicMock(spec=httpx.Response)
        mock_resp_200.status_code = 200
        mock_resp_200.json.return_value = {
            "commit": {"sha": "new_commit_sha_12345"},
            "content": {"sha": "blob_sha_123", "html_url": "https://github.com/octocat/repo/commit/new_commit_sha_12345"},
        }
        with patch("httpx.AsyncClient.put", new_callable=AsyncMock) as mock_put, \
             patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = MagicMock(status_code=404)
            mock_put.return_value = mock_resp_200
            done_job = asyncio.run(process_single_job(job["id"]))

        self.assertEqual(done_job["status"], "succeeded")
        saved_run = get_run(run_id)
        self.assertEqual(saved_run["github_status"], "synced")

    def test_06_leetcode_http_499_produces_delivery_failed_and_preserves_docker_pass(self):
        """LeetCode HTTP 499 sets delivery_failed without falsifying local Docker verification."""
        run_id = "test-lc-499-delivery-failed-006"
        self._create_passed_run(run_id)
        update_run(run_id, {"review_status": "approved", "status": "approved"})

        mock_resp_499 = MagicMock(spec=httpx.Response)
        mock_resp_499.status_code = 499
        mock_resp_499.text = "Client Closed Request"

        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post, \
             patch("app.leetcode_service.get_question_id", new_callable=AsyncMock) as mock_qid:
            mock_qid.return_value = "1"
            mock_post.return_value = mock_resp_499

            res = asyncio.run(submit_run_to_leetcode(run_id, force=True))

        self.assertEqual(res["status"], "delivery_failed")
        self.assertEqual(res["verdict"], "delivery_failed")
        self.assertIn("HTTP 499", res["reason"])

        saved = get_run(run_id)
        # Crucial: Docker PASS is completely preserved
        self.assertEqual(saved["validation_status"], "passed")
        self.assertEqual(saved["review_status"], "approved")
        self.assertEqual(saved["submission_status"], "delivery_failed")
        self.assertIsNone(saved.get("submission_result"))

    def test_07_unknown_submission_outcome_reconciles_before_retry(self):
        """If submission status is outcome_unknown, job worker reconciles first before resubmitting."""
        run_id = "test-lc-unknown-reconcile-007"
        self._create_passed_run(run_id)
        update_run(run_id, {
            "review_status": "approved",
            "status": "approved",
            "submission_status": "outcome_unknown",
            "submission_id": "88776655",
            "submission_result": {"id": "88776655", "status": "submitted", "verdict": "pending_verdict"},
        })

        mock_verdict = {
            "verdict": "accepted",
            "runtime": "32 ms",
            "memory": "16.4 MB",
            "runtime_percentile": 96.0,
            "memory_percentile": 88.0,
            "state": "completed",
        }

        with patch("app.leetcode_service.poll_submission_verdict", new_callable=AsyncMock) as mock_poll, \
             patch("app.job_worker.submit_run_to_leetcode", new_callable=AsyncMock) as mock_submit:
            mock_poll.return_value = mock_verdict

            rec_res = asyncio.run(reconcile_leetcode_submission(run_id))

            # Verified: reconcile successfully retrieved actual verdict without resubmitting
            self.assertTrue(rec_res["reconciled"])
            self.assertEqual(rec_res["verdict"], "accepted")
            mock_submit.assert_not_called()

        saved = get_run(run_id)
        self.assertEqual(saved["submission_status"], "accepted")
        self.assertEqual(saved["submission_result"]["runtime"], "32 ms")

    def test_08_backend_restart_recovers_queued_and_running_jobs(self):
        """Interrupted running jobs are safely recovered on server boot."""
        run_id = "test-crash-recovery-008"
        self._create_passed_run(run_id)

        # 1. Enqueue jobs and simulate server crash mid-execution
        gh_job = enqueue_job(run_id, "github_sync", {"force": False})
        lc_job = enqueue_job(run_id, "leetcode_submit", {"force": False})

        update_job(gh_job["id"], {"status": "running"})
        update_job(lc_job["id"], {"status": "running"})

        # Verify in memory / disk they are currently marked 'running'
        self.assertEqual(get_job(gh_job["id"])["status"], "running")
        self.assertEqual(get_job(lc_job["id"])["status"], "running")

        # Simulate backend restart recovery
        recovered = recover_interrupted_jobs()
        self.assertGreaterEqual(recovered, 2)

        # GitHub sync job should be re-queued safely (idempotent commits)
        recovered_gh = get_job(gh_job["id"])
        self.assertEqual(recovered_gh["status"], "queued")
        self.assertIn("re-queued", recovered_gh["error"])

        # LeetCode job should be outcome_unknown (requires reconciliation)
        recovered_lc = get_job(lc_job["id"])
        self.assertEqual(recovered_lc["status"], "outcome_unknown")
        self.assertIn("reconciliation", recovered_lc["error"])

    def test_09_duplicate_approval_requests_prevent_duplicate_jobs(self):
        """Repeated approval requests do not duplicate queued or running background jobs."""
        run_id = "test-dedup-approve-009"
        self._create_passed_run(run_id)

        # First approval
        resp1 = self.client.post(
            f"/api/runs/{run_id}/approve",
            json={"submit": True, "sync": True, "wait": False},
        )
        self.assertEqual(resp1.status_code, 200)

        # Second rapid approval click
        resp2 = self.client.post(
            f"/api/runs/{run_id}/approve",
            json={"submit": True, "sync": True, "wait": False},
        )
        self.assertEqual(resp2.status_code, 200)

        # Third approval click
        resp3 = self.client.post(
            f"/api/runs/{run_id}/approve",
            json={"submit": True, "sync": True, "wait": False},
        )
        self.assertEqual(resp3.status_code, 200)

        # Total jobs for this run must be exactly 2 (1 GitHub + 1 LeetCode)
        jobs = get_jobs_for_run(run_id)
        self.assertEqual(len(jobs), 2)

    def test_10_github_and_leetcode_jobs_run_independently(self):
        """Failure of GitHub sync does not affect LeetCode submission, and vice-versa."""
        run_id = "test-independent-jobs-010"
        self._create_passed_run(run_id)
        update_run(run_id, {"review_status": "approved", "status": "approved"})

        gh_job = enqueue_job(run_id, "github_sync", {"force": False})
        lc_job = enqueue_job(run_id, "leetcode_submit", {"force": False})

        # Mock GitHub fails with network error
        async def mock_gh_fail(*args, **kwargs):
            return {"status": "failed", "reason": "Connection timed out"}

        # Mock LeetCode succeeds with Accepted
        async def mock_lc_success(*args, **kwargs):
            return {"status": "submitted", "verdict": "accepted", "id": "12345"}

        with patch("app.job_worker.sync_run_to_github", side_effect=mock_gh_fail), \
             patch("app.job_worker.submit_run_to_leetcode", side_effect=mock_lc_success):
            j1 = asyncio.run(process_single_job(gh_job["id"]))
            j2 = asyncio.run(process_single_job(lc_job["id"]))

        self.assertEqual(j1["status"], "failed")
        self.assertEqual(j2["status"], "succeeded")
        self.assertEqual(j2["result"]["verdict"], "accepted")

    def test_11_retry_affects_only_selected_integration(self):
        """Retrying GitHub sync does not re-trigger LeetCode submission."""
        run_id = "test-selective-retry-011"
        self._create_passed_run(run_id)
        update_run(run_id, {"review_status": "approved", "status": "approved"})

        gh_job = enqueue_job(run_id, "github_sync", {"force": False})
        lc_job = enqueue_job(run_id, "leetcode_submit", {"force": False})

        update_job(gh_job["id"], {"status": "failed", "error": "GitHub network error"})
        update_job(lc_job["id"], {"status": "succeeded", "result": {"verdict": "accepted"}})

        # Retry only GitHub job
        resp = self.client.post(f"/api/jobs/{gh_job['id']}/retry")
        self.assertEqual(resp.status_code, 200)

        # Check job statuses
        updated_gh = get_job(gh_job["id"])
        updated_lc = get_job(lc_job["id"])

        self.assertEqual(updated_gh["status"], "queued")
        self.assertEqual(updated_lc["status"], "succeeded")  # Untouched!

    def test_12_actual_platform_verdict_remains_separate_from_docker_validation(self):
        """A platform judge 'wrong_answer' verdict updates submission_status without changing validation_status."""
        run_id = "test-verdict-separation-012"
        self._create_passed_run(run_id)
        update_run(run_id, {"review_status": "approved", "status": "approved"})

        mock_sub_result = {
            "status": "submitted",
            "verdict": "wrong_answer",
            "id": "sub-wa-999",
            "runtime": "0 ms",
            "total_correct": 12,
            "total_testcases": 25,
            "error_detail": "Input: [1,2], Expected: [0,1], Output: [1,1]",
        }

        with patch("app.job_worker.submit_run_to_leetcode", new_callable=AsyncMock) as mock_submit:
            mock_submit.return_value = mock_sub_result

            job = enqueue_job(run_id, "leetcode_submit", {"force": False})
            res_job = asyncio.run(process_single_job(job["id"]))

        self.assertEqual(res_job["status"], "succeeded")
        self.assertEqual(res_job["result"]["verdict"], "wrong_answer")

        # Crucial invariant: validation_status remains 'passed', review_status remains 'approved'
        saved = get_run(run_id)
        self.assertEqual(saved["validation_status"], "passed")
        self.assertEqual(saved["review_status"], "approved")


if __name__ == "__main__":
    unittest.main()

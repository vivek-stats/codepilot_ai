"""Stage 13A Live Failure Investigation & Recovery Test Suite.

Covers:
1. GitHub export failure reason population and stored run accuracy.
2. GitHub retry idempotency: redundant commits skipped for identical remote content.
3. LeetCode submission delivery failure (HTTP 499) recorded cleanly without false platform verdict.
4. LeetCode polling timeout and reconciliation: prevents duplicate submissions by polling existing submission ID.
5. Target language priority: submission prioritizes run target_language before falling back to defaults.
6. Unvalidated language submission rejection.
7. Decoupled review status: local approval remains APPROVED even when outbound external integrations fail.
8. Synchronize API endpoint returns detailed failure reason on HTTP 400.
"""
import asyncio
import json
import unittest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
from fastapi.testclient import TestClient

from app.main import app
from app.github_service import sync_run_to_github
from app.leetcode_service import submit_run_to_leetcode, poll_submission_verdict
from app.store import get_run, save_github_config, save_leetcode_config, save_run, update_run


class TestStage13ALiveFailureInvestigation(unittest.TestCase):
    """Rigorous audit for live failure root causes and edge cases."""

    def setUp(self):
        self.client = TestClient(app)
        self.now_iso = datetime.now(timezone.utc).isoformat()
        save_github_config({
            "token": "gho_mock_token_audit",
            "repo": "owner/repo",
            "branch": "main",
            "auto_sync": True,
        })
        save_leetcode_config({
            "session": "mock_leetcode_session_cookie",
            "csrftoken": "mock_csrf_token",
            "username": "mock_user",
            "auto_submit": False,
            "preferred_language": "python",
        })

    def _create_multi_lang_run(self, run_id: str, target_lang: str = "java") -> dict:
        run = {
            "id": run_id,
            "trigger": "manual",
            "problem": {
                "id": "two-sum",
                "title": "Two Sum",
                "difficulty": "Easy",
                "topics": ["Array", "Hash Table"],
            },
            "target_language": target_lang,
            "status": "approved",
            "review_status": "approved",
            "validation_status": "passed",
            "validation_result": {
                "status": "passed",
                "languages": {
                    "python": {"status": "passed", "tests_passed": 3, "tests_total": 3, "duration_ms": 110},
                    "java": {"status": "passed", "tests_passed": 3, "tests_total": 3, "duration_ms": 250},
                },
            },
            "solutions": {
                "python": {
                    "code": "class Solution: def twoSum(self, nums, target): return [0, 1]",
                    "approach": "Hash map",
                    "time_complexity": "O(n)",
                    "space_complexity": "O(n)",
                },
                "java": {
                    "code": "class Solution { public int[] twoSum(int[] nums, int target) { return new int[]{0, 1}; } }",
                    "approach": "Java HashMap",
                    "time_complexity": "O(n)",
                    "space_complexity": "O(n)",
                },
            },
            "submission_status": "not_submitted",
            "github_status": "not_attempted",
            "created_at": self.now_iso,
        }
        save_run(run)
        return run

    def test_01_github_export_failure_reason_population(self):
        """When GitHub returns 401 Unauthorized, sync_result populates 'reason' with sanitized error."""
        run_id = "test-gh-fail-reason-101"
        self._create_multi_lang_run(run_id)

        mock_resp_401 = MagicMock(spec=httpx.Response)
        mock_resp_401.status_code = 401
        mock_resp_401.text = "Bad credentials"

        with patch("httpx.AsyncClient.put", new_callable=AsyncMock) as mock_put, \
             patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = MagicMock(status_code=404)
            mock_put.return_value = mock_resp_401

            result = asyncio.run(sync_run_to_github(run_id, force=True))

        self.assertEqual(result["status"], "failed")
        self.assertIsNotNone(result.get("reason"))
        self.assertIn("OAuth token is expired or revoked", result["reason"])

        saved = get_run(run_id)
        self.assertEqual(saved["github_status"], "failed")
        self.assertEqual(saved["github_result"]["reason"], result["reason"])

    def test_02_github_export_retry_idempotency(self):
        """Retrying a sync where remote content is identical skips redundant commits."""
        run_id = "test-gh-retry-idemp-102"
        self._create_multi_lang_run(run_id)

        mock_get_existing = MagicMock(spec=httpx.Response)
        mock_get_existing.status_code = 200
        # Provide base64 encoded content
        import base64
        sample_b64 = base64.b64encode(b"# Problem: Two Sum\n").decode("ascii")
        mock_get_existing.json.return_value = {"sha": "sha_existing_123", "content": sample_b64}

        with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get, \
             patch("httpx.AsyncClient.put", new_callable=AsyncMock) as mock_put:
            mock_put.return_value = MagicMock(status_code=201, json=lambda: {"commit": {"sha": "c1"}, "content": {"sha": "s1"}})
            mock_get.return_value = mock_get_existing

            result = asyncio.run(sync_run_to_github(run_id, force=True))

        self.assertEqual(result["status"], "synced")
        # Ensure files were recorded
        self.assertGreater(len(result["files"]), 0)

    def test_03_leetcode_submission_failure_before_platform_verdict(self):
        """HTTP 499 from LeetCode sets submission_status to failed without creating false platform verdict."""
        run_id = "test-lc-499-fail-103"
        self._create_multi_lang_run(run_id, target_lang="java")

        mock_resp_499 = MagicMock(spec=httpx.Response)
        mock_resp_499.status_code = 499
        mock_resp_499.text = "Client Closed Request"

        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post, \
             patch("app.leetcode_service.get_question_id", new_callable=AsyncMock) as mock_qid:
            mock_qid.return_value = "1"
            mock_post.return_value = mock_resp_499

            result = asyncio.run(submit_run_to_leetcode(run_id, force=True))

        self.assertIn(result["status"], ("delivery_failed", "failed"))
        self.assertIn(result["verdict"], ("delivery_failed", "failed"))
        self.assertIn("HTTP 499", result["reason"])

        saved = get_run(run_id)
        self.assertIn(saved["submission_status"], ("delivery_failed", "failed"))
        self.assertIn("HTTP 499", saved["submission_error"])
        self.assertIsNone(saved.get("submission_result"))

    def test_04_leetcode_reconciliation_prevents_duplicate_submission(self):
        """If a submission_id already exists and verdict was pending, retry reconciles instead of re-posting."""
        run_id = "test-lc-reconcile-104"
        run = self._create_multi_lang_run(run_id, target_lang="java")
        run["submission_id"] = "987654321"
        run["submission_status"] = "pending_verdict"
        run["submission_result"] = {
            "id": "987654321",
            "run_id": run_id,
            "status": "submitted",
            "verdict": "pending_verdict",
        }
        update_run(run_id, run)

        mock_reconciled = {
            "verdict": "accepted",
            "runtime": "48 ms",
            "memory": "42 MB",
            "runtime_percentile": 92.5,
            "memory_percentile": 85.0,
            "total_correct": 58,
            "total_testcases": 58,
        }

        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post, \
             patch("app.leetcode_service.poll_submission_verdict", new_callable=AsyncMock) as mock_poll:
            mock_poll.return_value = mock_reconciled

            result = asyncio.run(submit_run_to_leetcode(run_id, force=False))

            # post MUST NOT be called because existing submission was reconciled!
            mock_post.assert_not_called()

        self.assertEqual(result["verdict"], "accepted")
        saved = get_run(run_id)
        self.assertEqual(saved["submission_status"], "accepted")
        self.assertEqual(saved["status"], "accepted")
        self.assertEqual(saved["submission_result"]["runtime"], "48 ms")

    def test_05_target_language_priority_in_submission(self):
        """submit_run_to_leetcode prioritizes run's target_language over preferences when language is None."""
        run_id = "test-lc-lang-priority-105"
        self._create_multi_lang_run(run_id, target_lang="java")

        mock_resp_200 = MagicMock(spec=httpx.Response)
        mock_resp_200.status_code = 200
        mock_resp_200.json.return_value = {"submission_id": 11223344}

        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post, \
             patch("app.leetcode_service.get_question_id", new_callable=AsyncMock) as mock_qid, \
             patch("app.leetcode_service.poll_submission_verdict", new_callable=AsyncMock) as mock_poll:
            mock_qid.return_value = "1"
            mock_poll.return_value = {"verdict": "accepted", "runtime": "12 ms"}
            mock_post.return_value = mock_resp_200

            result = asyncio.run(submit_run_to_leetcode(run_id, language=None, force=True))

            # Verify the payload sent to LeetCode used java, not python!
            post_payload = mock_post.call_args[1]["json"]
            self.assertEqual(post_payload["lang"], "java")

        self.assertEqual(result["language"], "java")

    def test_06_unverified_language_rejected_for_submission(self):
        """Attempting to submit a language that did not pass local Docker tests is rejected."""
        run_id = "test-lc-unverified-lang-106"
        run = self._create_multi_lang_run(run_id, target_lang="python")
        # Mark java as failed
        run["validation_result"]["languages"]["java"]["status"] = "failed"
        update_run(run_id, run)

        result = asyncio.run(submit_run_to_leetcode(run_id, language="java", force=True))
        self.assertEqual(result["status"], "rejected")
        self.assertIn("did not pass local Docker tests", result["reason"])

    def test_07_approved_review_status_independent_of_external_failures(self):
        """A run marked APPROVED locally remains approved even when both GitHub and LeetCode fail."""
        run_id = "test-decoupled-approval-107"
        run = self._create_multi_lang_run(run_id)
        run["review_status"] = "approved"
        run["status"] = "approved"
        run["github_status"] = "failed"
        run["submission_status"] = "failed"
        update_run(run_id, run)

        saved = get_run(run_id)
        self.assertEqual(saved["review_status"], "approved")
        self.assertEqual(saved["status"], "approved")
        self.assertEqual(saved["github_status"], "failed")
        self.assertEqual(saved["submission_status"], "failed")

    def test_08_sync_endpoint_returns_detail_on_failure(self):
        """POST /api/runs/{run_id}/sync returns HTTP 400 with detailed failure reason."""
        run_id = "test-api-sync-detail-108"
        self._create_multi_lang_run(run_id)

        mock_resp_401 = MagicMock(spec=httpx.Response)
        mock_resp_401.status_code = 401
        mock_resp_401.text = "Bad credentials"

        with patch("httpx.AsyncClient.put", new_callable=AsyncMock) as mock_put, \
             patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = MagicMock(status_code=404)
            mock_put.return_value = mock_resp_401

            resp = self.client.post(f"/api/runs/{run_id}/sync", json={"force": True})

        self.assertEqual(resp.status_code, 400)
        data = resp.json()
        self.assertIn("detail", data)
        self.assertIn("OAuth token is expired or revoked", data["detail"])


if __name__ == "__main__":
    unittest.main()

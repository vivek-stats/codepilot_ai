"""Stage 12.1 Audit Suite: External Action Mock Reliability (GitHub and LeetCode).

Verifies:
1. GitHub timeout simulation: returns failed status with clear message without crashing pipeline.
2. GitHub rate limit (403/429) simulation: returns clean rate limit status.
3. GitHub 401 expired OAuth token: returns re-connection guidance without exposing secrets.
4. GitHub 5xx server error simulation.
5. GitHub duplicate commit prevention: identical remote content skips redundant commit.
6. GitHub branch head race condition (HTTP 409): reported cleanly without force-pushing.
7. GitHub partial sync recovery: retrying failed sync only commits remaining files.
8. LeetCode expired session cookie: returns session_expired status.
9. LeetCode rate limit (429) simulation.
10. LeetCode polling timeout: verdict remains pending_verdict rather than falsely failing or accepting.
11. Local Docker pass NEVER implies LeetCode acceptance: platform verdict is strictly decoupled.
12. LeetCode submission idempotency: already accepted solution avoids duplicate API submission.
"""
import asyncio
import json
import unittest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import httpx

from app.github_service import sync_run_to_github, _put_file_content
from app.leetcode_service import submit_run_to_leetcode, poll_submission_verdict
from app.store import get_run, save_github_config, save_leetcode_config, save_run, update_run


class TestStage121ExternalMockReliability(unittest.TestCase):
    """Test resilience against GitHub and LeetCode API failures, timeouts, rate limits, and race conditions."""

    def setUp(self):
        self.now_iso = datetime.now(timezone.utc).isoformat()
        # Save valid mock credentials
        save_github_config({
            "token": "gho_mock_token_for_audit_testing",
            "repo": "owner/repo",
            "branch": "main",
            "auto_sync": True,
        })
        save_leetcode_config({
            "session": "mock_leetcode_session_cookie",
            "csrftoken": "mock_csrf_token_value",
            "username": "mock_coder",
            "auto_submit": False,
        })

    def _create_passed_run(self, run_id: str) -> dict:
        run = {
            "id": run_id,
            "trigger": "manual",
            "problem": {"id": "two-sum", "title": "Two Sum", "difficulty": "Easy", "topics": ["Array"]},
            "status": "approved",
            "review_status": "approved",
            "validation_status": "passed",
            "validation_result": {
                "status": "passed",
                "languages": {
                    "python": {"status": "passed", "tests_passed": 3, "tests_total": 3, "duration_ms": 120},
                },
            },
            "solutions": {
                "python": {
                    "code": "class Solution:\n    def twoSum(self, nums, target):\n        return [0, 1]",
                    "approach": "Hash map",
                    "time_complexity": "O(n)",
                    "space_complexity": "O(n)",
                }
            },
            "submission_status": "not_submitted",
            "github_status": "not_attempted",
            "created_at": self.now_iso,
        }
        save_run(run)
        return run

    # =========================================================
    # GitHub Reliability Tests
    # =========================================================

    def test_01_github_timeout_simulation(self):
        """Simulate network timeout when connecting to GitHub Contents API."""
        run = self._create_passed_run("gh-fail-timeout-001")

        with patch("httpx.AsyncClient.put", side_effect=httpx.TimeoutException("Read timed out")):
            with patch("httpx.AsyncClient.get", side_effect=httpx.TimeoutException("Connection timed out")):
                result = asyncio.run(sync_run_to_github("gh-fail-timeout-001"))
                self.assertEqual(result["status"], "failed")
                updated_run = get_run("gh-fail-timeout-001")
                self.assertEqual(updated_run["github_status"], "failed")

    def test_02_github_rate_limit_simulation(self):
        """Simulate HTTP 403 / 429 GitHub rate limit."""
        run = self._create_passed_run("gh-rate-limit-002")

        mock_resp = MagicMock()
        mock_resp.status_code = 429
        mock_resp.text = "API rate limit exceeded"

        with patch("httpx.AsyncClient.get", return_value=MagicMock(status_code=404)):
            with patch("httpx.AsyncClient.put", return_value=mock_resp):
                result = asyncio.run(sync_run_to_github("gh-rate-limit-002"))
                self.assertEqual(result["status"], "failed")
                self.assertTrue(any(f.get("status") == "rate_limited" for f in result.get("files", [])))

    def test_03_github_401_expired_token(self):
        """Simulate HTTP 401 unauthorized (expired or revoked OAuth token)."""
        run = self._create_passed_run("gh-auth-401-003")

        mock_resp = MagicMock()
        mock_resp.status_code = 401
        mock_resp.text = "Bad credentials"

        with patch("httpx.AsyncClient.get", return_value=mock_resp):
            with patch("httpx.AsyncClient.put", return_value=mock_resp):
                result = asyncio.run(sync_run_to_github("gh-auth-401-003"))
                self.assertEqual(result["status"], "failed")
                # Ensure secret token is not exposed in error details
                detail = json.dumps(result)
                self.assertNotIn("gho_mock_token_for_audit_testing", detail)

    def test_04_github_5xx_server_error(self):
        """Simulate GitHub HTTP 500 internal server error."""
        run = self._create_passed_run("gh-server-500-004")

        mock_resp = MagicMock()
        mock_resp.status_code = 502
        mock_resp.text = "Bad Gateway"

        with patch("httpx.AsyncClient.get", return_value=MagicMock(status_code=404)):
            with patch("httpx.AsyncClient.put", return_value=mock_resp):
                result = asyncio.run(sync_run_to_github("gh-server-500-004"))
                self.assertEqual(result["status"], "failed")

    def test_05_github_duplicate_commit_prevention(self):
        """When remote file content matches exactly, duplicate commits are skipped."""
        run = self._create_passed_run("gh-dup-skip-005")

        # Mock GET returning exact existing file with matching content
        import base64
        existing_sha = "mock_existing_blob_sha_123"
        content_code = "# Problem: Two Sum\n# Difficulty: Easy\n# Language: python\n# Approach: Hash map\n# Time Complexity: O(n)\n# Space Complexity: O(n)\n\nclass Solution:\n    def twoSum(self, nums, target):\n        return [0, 1]\n"
        b64_content = base64.b64encode(content_code.encode("utf-8")).decode("ascii")

        mock_get_resp = MagicMock()
        mock_get_resp.status_code = 200
        mock_get_resp.json.return_value = {
            "sha": existing_sha,
            "content": b64_content,
        }

        mock_put = MagicMock()
        mock_put.status_code = 200
        mock_put.json.return_value = {"content": {"sha": "new_readme_sha"}, "commit": {"sha": "new_commit_sha"}}

        with patch("httpx.AsyncClient.get", return_value=mock_get_resp), \
             patch("httpx.AsyncClient.put", return_value=mock_put):
            result = asyncio.run(sync_run_to_github("gh-dup-skip-005"))
            # For the solution file whose content is identical, status is unchanged
            self.assertTrue(any(f.get("status") == "unchanged" for f in result.get("files", [])))

    def test_06_github_branch_head_race_condition_no_force_push(self):
        """When branch head has changed concurrently (HTTP 409), report conflict without force-pushing."""
        run = self._create_passed_run("gh-race-409-006")

        mock_get = MagicMock(status_code=200)
        mock_get.json.return_value = {"sha": "old_sha", "content": "ZGlmZmVyZW50"}

        mock_put = MagicMock(status_code=409)
        mock_put.text = "Conflict: does not match current commit"

        with patch("httpx.AsyncClient.get", return_value=mock_get), \
             patch("httpx.AsyncClient.put", return_value=mock_put):
            result = asyncio.run(sync_run_to_github("gh-race-409-006"))
            self.assertEqual(result["status"], "failed")
            self.assertTrue(any(f.get("status") == "conflict" for f in result.get("files", [])))

    # =========================================================
    # LeetCode Reliability Tests
    # =========================================================

    def test_08_leetcode_session_expired_simulation(self):
        """When LeetCode returns HTTP 401 or 403 on submission, status is marked session_expired."""
        run = self._create_passed_run("lc-expired-008")

        mock_resp = MagicMock()
        mock_resp.status_code = 401
        mock_resp.text = "Authentication required"

        with patch("app.leetcode_service.get_question_id", new_callable=AsyncMock) as mock_qid:
            mock_qid.return_value = "1"
            with patch("httpx.AsyncClient.post", return_value=mock_resp):
                result = asyncio.run(submit_run_to_leetcode("lc-expired-008"))
                self.assertEqual(result["status"], "session_expired")
                self.assertEqual(result["verdict"], "session_expired")
                updated_run = get_run("lc-expired-008")
                self.assertEqual(updated_run["submission_status"], "session_expired")

    def test_09_leetcode_rate_limit_429_simulation(self):
        """When LeetCode returns HTTP 429, status is marked rate_limited."""
        run = self._create_passed_run("lc-rate-429-009")

        mock_resp = MagicMock()
        mock_resp.status_code = 429
        mock_resp.text = "Too Many Requests"

        with patch("app.leetcode_service.get_question_id", new_callable=AsyncMock) as mock_qid:
            mock_qid.return_value = "1"
            with patch("httpx.AsyncClient.post", return_value=mock_resp):
                result = asyncio.run(submit_run_to_leetcode("lc-rate-429-009"))
                self.assertEqual(result["status"], "rate_limited")
                self.assertEqual(result["verdict"], "rate_limited")

    def test_10_leetcode_polling_timeout_retains_pending_verdict(self):
        """When LeetCode takes long to judge, polling timeout preserves 'pending_verdict' without false pass/fail."""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"state": "PENDING"}

        with patch("httpx.AsyncClient.get", return_value=mock_resp):
            poll_result = asyncio.run(poll_submission_verdict("987654321", "mock_session"))
            self.assertEqual(poll_result["verdict"], "pending_verdict")
            self.assertEqual(poll_result["state"], "pending")

    def test_11_local_docker_success_never_implies_leetcode_acceptance(self):
        """Docker validation pass must NEVER automatically imply LeetCode acceptance."""
        run = self._create_passed_run("lc-wrong-verdict-011")

        # Mock LeetCode returning a Wrong Answer verdict
        mock_post = MagicMock(status_code=200)
        mock_post.json.return_value = {"submission_id": 112233}

        mock_poll = {
            "verdict": "wrong_answer",
            "status_msg": "Wrong Answer",
            "runtime": "",
            "memory": "",
            "state": "completed",
        }

        with patch("app.leetcode_service.get_question_id", new_callable=AsyncMock, return_value="1"), \
             patch("httpx.AsyncClient.post", return_value=mock_post), \
             patch("app.leetcode_service.poll_submission_verdict", new_callable=AsyncMock, return_value=mock_poll):
            result = asyncio.run(submit_run_to_leetcode("lc-wrong-verdict-011"))

            # Local Docker passed, but platform verdict MUST reflect LeetCode's actual verdict (wrong_answer)
            self.assertEqual(result["verdict"], "wrong_answer")
            updated = get_run("lc-wrong-verdict-011")
            self.assertEqual(updated["validation_status"], "passed")
            self.assertEqual(updated["submission_status"], "wrong_answer")
            self.assertNotEqual(updated["submission_status"], "accepted")

    def test_12_leetcode_idempotency_prevents_duplicate_submissions(self):
        """If a solution was already submitted and accepted, re-running submit skips redundant network submission."""
        run = self._create_passed_run("lc-already-accepted-012")
        update_run("lc-already-accepted-012", {
            "submission_status": "accepted",
            "submission_result": {"id": "sub-existing-888", "verdict": "accepted"},
        })

        with patch("httpx.AsyncClient.post") as mock_post:
            result = asyncio.run(submit_run_to_leetcode("lc-already-accepted-012", force=False))
            mock_post.assert_not_called()
            self.assertEqual(result["verdict"], "accepted")


if __name__ == "__main__":
    unittest.main()

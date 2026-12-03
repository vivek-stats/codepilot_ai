"""Tests for LeetCode account integration and submission tracking (Stage 4)."""
import unittest
from unittest.mock import AsyncMock, MagicMock, patch
import httpx
from fastapi.testclient import TestClient

from app.main import app
from app.config import settings
from app.store import (
    save_run,
    get_run,
    save_leetcode_config,
    get_leetcode_config,
    clear_leetcode_config,
    record_submission,
    get_submission,
    list_submissions,
)
from app.leetcode_service import (
    verify_session,
    get_current_leetcode_status,
    get_question_id,
    poll_submission_verdict,
    submit_run_to_leetcode,
    LANGUAGE_LEETCODE_MAP,
    LEETCODE_SLUG_MAP,
)


class TestLeetCodeService(unittest.IsolatedAsyncioTestCase):
    """Unit tests for leetcode_service functions."""

    def setUp(self):
        clear_leetcode_config()

    def tearDown(self):
        clear_leetcode_config()

    async def test_verify_session_empty(self):
        """Empty session cookie is rejected immediately."""
        res = await verify_session("")
        self.assertFalse(res["valid"])
        self.assertIn("required", res["error"])

        res2 = await verify_session("   ")
        self.assertFalse(res2["valid"])

    @patch("httpx.AsyncClient.post")
    async def test_verify_session_success(self, mock_post):
        """Valid session returns username and signed-in status."""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "data": {
                "userStatus": {
                    "isSignedIn": True,
                    "username": "codepilot_tester",
                    "userSlug": "codepilot_tester",
                    "isPremium": False,
                }
            }
        }
        mock_post.return_value = mock_resp

        res = await verify_session("valid_session_cookie", "dummy_csrftoken")
        self.assertTrue(res["valid"])
        self.assertEqual(res["username"], "codepilot_tester")

    @patch("httpx.AsyncClient.post")
    async def test_verify_session_expired_or_not_signed_in(self, mock_post):
        """Expired or unauthenticated session returns invalid."""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "data": {
                "userStatus": {
                    "isSignedIn": False,
                    "username": "",
                }
            }
        }
        mock_post.return_value = mock_resp

        res = await verify_session("expired_session")
        self.assertFalse(res["valid"])
        self.assertIn("expired", res["error"].lower())

    @patch("httpx.AsyncClient.post")
    async def test_verify_session_http_error(self, mock_post):
        """HTTP 403 or network failure handled gracefully."""
        mock_resp = MagicMock()
        mock_resp.status_code = 403
        mock_post.return_value = mock_resp

        res = await verify_session("bad_cookie")
        self.assertFalse(res["valid"])
        self.assertIn("401/403", res["error"])

    def test_get_current_leetcode_status_sanitization(self):
        """Status never leaks the raw session cookie or csrftoken."""
        save_leetcode_config({
            "session": "super_secret_cookie_value_12345",
            "csrftoken": "secret_csrf_token_abcde",
            "username": "coder_bob",
            "auto_submit": False,
            "preferred_language": "python",
        })

        status = get_current_leetcode_status()
        self.assertTrue(status["configured"])
        self.assertTrue(status["connected"])
        self.assertEqual(status["username"], "coder_bob")
        self.assertFalse(status["auto_submit"])
        self.assertEqual(status["preferred_language"], "python")

        # Crucial security assertion: credentials must never be in status dict
        self.assertNotIn("session", status)
        self.assertNotIn("csrftoken", status)
        self.assertNotIn("super_secret_cookie_value_12345", str(status))
        self.assertNotIn("secret_csrf_token_abcde", str(status))

    @patch("httpx.AsyncClient.get")
    async def test_poll_submission_verdict_accepted(self, mock_get):
        """Poll verdict correctly extracts accepted runtime/memory."""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "state": "SUCCESS",
            "status_msg": "Accepted",
            "status_runtime": "42 ms",
            "runtime_percentile": 88.5,
            "status_memory": "16.4 MB",
            "memory_percentile": 72.1,
            "total_correct": 58,
            "total_testcases": 58,
        }
        mock_get.return_value = mock_resp

        verdict = await poll_submission_verdict("123456", "session_token")
        self.assertEqual(verdict["verdict"], "accepted")
        self.assertEqual(verdict["runtime"], "42 ms")
        self.assertEqual(verdict["runtime_percentile"], 88.5)
        self.assertEqual(verdict["total_correct"], 58)

    @patch("httpx.AsyncClient.get")
    async def test_poll_submission_verdict_wrong_answer(self, mock_get):
        """Poll verdict correctly handles wrong answer."""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "state": "SUCCESS",
            "status_msg": "Wrong Answer",
            "total_correct": 12,
            "total_testcases": 58,
            "std_output": "Failed on testcase [1,2,3]",
        }
        mock_get.return_value = mock_resp

        verdict = await poll_submission_verdict("123457", "session_token")
        self.assertEqual(verdict["verdict"], "wrong_answer")
        self.assertEqual(verdict["total_correct"], 12)

    @patch("httpx.AsyncClient.get")
    async def test_poll_submission_verdict_pending(self, mock_get):
        """Pending state returns pending_verdict if polling times out."""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"state": "PENDING"}
        mock_get.return_value = mock_resp

        with patch("asyncio.sleep", new_callable=AsyncMock):
            verdict = await poll_submission_verdict("123458", "session_token")
            self.assertEqual(verdict["verdict"], "pending_verdict")

    async def test_submit_run_gating_unvalidated_run(self):
        """Unvalidated or failed runs cannot be submitted without force."""
        run_data = {
            "id": "test-gating-run-fail",
            "status": "partial",
            "validation_status": "partial",
            "problem": {"id": "two-sum", "title": "Two Sum"},
            "validation_result": {
                "status": "partial",
                "languages": {
                    "python": {"status": "passed"},
                    "cpp": {"status": "failed"},
                },
            },
            "solutions": {
                "python": {"language": "python", "code": "class Solution: pass"},
            },
        }
        save_run(run_data)

        # Without force, non-passed run is rejected
        res = await submit_run_to_leetcode("test-gating-run-fail")
        self.assertEqual(res["status"], "rejected")
        self.assertIn("validation status is 'partial'", res["reason"])

    async def test_submit_run_gating_missing_code(self):
        """Run with passed status but missing target language code fails."""
        save_leetcode_config({
            "session": "test_session",
            "username": "tester",
            "auto_submit": False,
        })
        run_data = {
            "id": "test-gating-missing-code",
            "status": "validated",
            "validation_status": "passed",
            "problem": {"id": "two-sum", "title": "Two Sum"},
            "validation_result": {
                "status": "passed",
                "languages": {
                    "python": {"status": "passed"},
                },
            },
            "solutions": {},
        }
        save_run(run_data)

        res = await submit_run_to_leetcode("test-gating-missing-code", language="python")
        self.assertEqual(res["status"], "failed")
        self.assertIn("No solution code found", res["reason"])

    @patch("app.leetcode_service.poll_submission_verdict")
    @patch("httpx.AsyncClient.post")
    async def test_submit_run_success_flow(self, mock_post, mock_poll):
        """Complete successful submission flow creates record and updates run."""
        save_leetcode_config({
            "session": "active_sess",
            "csrftoken": "csrf_val",
            "username": "leet_coder",
            "preferred_language": "python",
        })

        run_data = {
            "id": "test-submit-success-run",
            "status": "validated",
            "validation_status": "passed",
            "problem": {"id": "two-sum", "title": "Two Sum"},
            "validation_result": {
                "status": "passed",
                "languages": {
                    "python": {"status": "passed"},
                },
            },
            "solutions": {
                "python": {
                    "language": "python",
                    "code": "class Solution:\n    def twoSum(self, nums, target):\n        return [0, 1]",
                },
            },
        }
        save_run(run_data)

        mock_post_resp = MagicMock()
        mock_post_resp.status_code = 200
        mock_post_resp.json.return_value = {"submission_id": 99887766}
        mock_post.return_value = mock_post_resp

        mock_poll.return_value = {
            "verdict": "accepted",
            "runtime": "45 ms",
            "runtime_percentile": 92.0,
            "memory": "17.1 MB",
            "memory_percentile": 80.5,
            "total_correct": 62,
            "total_testcases": 62,
        }

        res = await submit_run_to_leetcode("test-submit-success-run", language="python")
        self.assertEqual(res["status"], "submitted")
        self.assertEqual(res["verdict"], "accepted")
        self.assertEqual(res["id"], "99887766")

        # Verify run in store was updated with verdict
        updated_run = get_run("test-submit-success-run")
        self.assertEqual(updated_run["submission_status"], "accepted")
        self.assertEqual(updated_run["submission_id"], "99887766")

        # Verify submission record stored
        stored_sub = get_submission("99887766")
        self.assertIsNotNone(stored_sub)
        self.assertEqual(stored_sub["run_id"], "test-submit-success-run")


class TestLeetCodeApiEndpoints(unittest.TestCase):
    """Integration tests for Stage 4 LeetCode FastAPI routes."""

    def setUp(self):
        self.client = TestClient(app)
        clear_leetcode_config()

    def tearDown(self):
        clear_leetcode_config()

    def test_get_status_default(self):
        """Default status is disconnected and auto_submit is False."""
        resp = self.client.get("/api/leetcode/status")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertFalse(data["configured"])
        self.assertFalse(data["connected"])
        self.assertFalse(data["auto_submit"])
        self.assertEqual(data["username"], "")

    @patch("app.main.verify_session")
    def test_connect_success(self, mock_verify):
        """Connect validates session and saves config."""
        mock_verify.return_value = {"valid": True, "username": "alice_dev"}

        headers = {"x-agent-key": settings.agent_api_key}
        payload = {
            "session": "test_session_123",
            "csrftoken": "test_csrf_456",
            "auto_submit": False,
            "preferred_language": "python",
        }
        resp = self.client.post("/api/leetcode/connect", json=payload, headers=headers)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["configured"])
        self.assertTrue(data["connected"])
        self.assertEqual(data["username"], "alice_dev")
        self.assertFalse(data["auto_submit"])

    @patch("app.main.verify_session")
    def test_connect_invalid_session(self, mock_verify):
        """Connect with invalid session returns 400."""
        mock_verify.return_value = {"valid": False, "error": "Expired cookie"}

        headers = {"x-agent-key": settings.agent_api_key}
        payload = {"session": "expired_token"}
        resp = self.client.post("/api/leetcode/connect", json=payload, headers=headers)
        self.assertEqual(resp.status_code, 400)
        self.assertIn("Expired cookie", resp.json()["detail"])

    def test_disconnect(self):
        """Disconnect clears LeetCode session."""
        save_leetcode_config({
            "session": "dummy",
            "username": "alice",
        })
        headers = {"x-agent-key": settings.agent_api_key}
        resp = self.client.post("/api/leetcode/disconnect", headers=headers)
        self.assertEqual(resp.status_code, 200)

        # Status is now disconnected
        status_resp = self.client.get("/api/leetcode/status")
        self.assertFalse(status_resp.json()["configured"])

    def test_configure_requires_connection(self):
        """Cannot configure auto_submit if not connected."""
        headers = {"x-agent-key": settings.agent_api_key}
        resp = self.client.post("/api/leetcode/config", json={"auto_submit": True}, headers=headers)
        self.assertEqual(resp.status_code, 400)

    def test_configure_updates_settings(self):
        """Configure updates auto_submit and preferred_language."""
        save_leetcode_config({
            "session": "active_sess",
            "username": "alice",
            "auto_submit": False,
            "preferred_language": "python",
        })
        headers = {"x-agent-key": settings.agent_api_key}
        resp = self.client.post("/api/leetcode/config", json={"auto_submit": True, "preferred_language": "cpp"}, headers=headers)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["auto_submit"])
        self.assertEqual(data["preferred_language"], "cpp")

    def test_submit_run_not_found(self):
        """Submitting non-existent run returns 404."""
        headers = {"x-agent-key": settings.agent_api_key}
        resp = self.client.post("/api/runs/non-existent-run-id/submit", headers=headers)
        self.assertEqual(resp.status_code, 404)

    @patch("app.main.submit_run_to_leetcode")
    def test_submit_run_endpoint_success(self, mock_submit):
        """Submitting valid run returns submission record."""
        save_run({"id": "valid-run-for-test", "status": "validated", "validation_status": "passed"})
        mock_submit.return_value = {
            "status": "submitted",
            "verdict": "accepted",
            "id": "112233",
            "run_id": "valid-run-for-test",
        }

        headers = {"x-agent-key": settings.agent_api_key}
        resp = self.client.post("/api/runs/valid-run-for-test/submit", json={"language": "python"}, headers=headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["verdict"], "accepted")

    def test_submissions_list(self):
        """List submissions returns items array."""
        record_submission({
            "id": "sub_test_1",
            "run_id": "run_1",
            "verdict": "accepted",
            "timestamp": "2026-10-28T00:00:00Z",
        })
        resp = self.client.get("/api/leetcode/submissions")
        self.assertEqual(resp.status_code, 200)
        items = resp.json().get("items", [])
        self.assertTrue(any(s["id"] == "sub_test_1" for s in items))


if __name__ == "__main__":
    unittest.main()

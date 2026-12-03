import unittest
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient
from app.main import app
from app.store import (
    save_github_config,
    get_github_config,
    clear_github_config,
    save_leetcode_config,
    get_leetcode_config,
    clear_leetcode_config,
    enqueue_job,
    get_job,
    update_job,
)
from app.github_service import get_current_github_status
from app.leetcode_service import get_current_leetcode_status


class TestStage13A3SettingsAndAccountManagement(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        clear_github_config()
        clear_leetcode_config()

    def tearDown(self):
        clear_github_config()
        clear_leetcode_config()

    def test_github_status_redaction_and_reconnect_required(self):
        """GitHub status must never expose raw tokens and accurately reflect reconnect_required."""
        save_github_config({
            "token": "gho_super_secret_token_12345",
            "auth_type": "oauth",
            "repo": "testuser/my-leetcode-repo",
            "branch": "develop",
            "user_login": "testuser",
            "reconnect_required": True,
        })

        resp = self.client.get("/api/github/status")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()

        self.assertTrue(data["configured"])
        self.assertTrue(data["connected"])
        self.assertEqual(data["auth_type"], "oauth")
        self.assertEqual(data["repository"], "testuser/my-leetcode-repo")
        self.assertEqual(data["branch"], "develop")
        self.assertEqual(data["user"]["login"], "testuser")
        self.assertTrue(data["reconnect_required"])

        # Security assertion: token must not be in response dict or raw text
        self.assertNotIn("token", data)
        self.assertNotIn("gho_super_secret_token_12345", resp.text)

    def test_github_reconnect_preserves_repo_and_branch(self):
        """Reconnecting GitHub clears reconnect_required while preserving repository and branch."""
        save_github_config({
            "token": "gho_expired_token",
            "auth_type": "oauth",
            "repo": "testuser/custom-repo",
            "branch": "feature/solutions",
            "user_login": "testuser",
            "reconnect_required": True,
        })

        # Simulate OAuth reconnect saving new valid token
        save_github_config({
            "token": "gho_fresh_token_67890",
            "auth_type": "oauth",
            "user_login": "testuser",
            "reconnect_required": False,
        })

        status = get_current_github_status()
        self.assertFalse(status["reconnect_required"])
        self.assertEqual(status["repository"], "testuser/custom-repo")
        self.assertEqual(status["branch"], "feature/solutions")
        self.assertEqual(status["user"]["login"], "testuser")

    def test_github_disconnect_endpoint(self):
        """POST /api/github/disconnect safely clears credentials."""
        save_github_config({
            "token": "gho_active_token",
            "user_login": "testuser",
        })

        resp = self.client.post("/api/github/disconnect")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "disconnected")

        status = get_current_github_status()
        self.assertFalse(status["connected"])
        self.assertFalse(status["configured"])
        self.assertIsNone(status["user"])

    def test_leetcode_status_redaction_and_reconnect_required(self):
        """LeetCode status never exposes cookies or CSRF and reports reconnect_required when session is invalid."""
        save_leetcode_config({
            "session": "secret_leetcode_session_cookie",
            "csrftoken": "secret_csrf_token_val",
            "username": "leet_coder",
            "session_valid": False,
            "reconnect_required": True,
        })

        resp = self.client.get("/api/leetcode/status")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()

        self.assertTrue(data["configured"])
        self.assertFalse(data["session_valid"])
        self.assertTrue(data["reconnect_required"])

        # Security assertion: cookie and csrf must never appear in response
        self.assertNotIn("session", data)
        self.assertNotIn("csrftoken", data)
        self.assertNotIn("secret_leetcode_session_cookie", resp.text)
        self.assertNotIn("secret_csrf_token_val", resp.text)

    def test_leetcode_reconnect_clears_expired_status(self):
        """Connecting fresh LeetCode credentials resets reconnect_required and marks session valid."""
        save_leetcode_config({
            "session": "old_session",
            "username": "coder",
            "session_valid": False,
            "reconnect_required": True,
        })

        with patch("app.main.verify_session", new_callable=AsyncMock) as mock_verify:
            mock_verify.return_value = {
                "valid": True,
                "username": "coder",
                "user_slug": "coder",
                "is_premium": True,
            }

            resp = self.client.post(
                "/api/leetcode/connect",
                json={"leetcode_session": "new_working_session_token"},
            )
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertTrue(data["connected"])
            self.assertTrue(data["session_valid"])
            self.assertFalse(data["reconnect_required"])

    def test_leetcode_disconnect_endpoint(self):
        """POST /api/leetcode/disconnect clears session credentials safely."""
        save_leetcode_config({
            "session": "session_to_clear",
            "username": "coder",
        })

        resp = self.client.post("/api/leetcode/disconnect")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "disconnected")

        status = get_current_leetcode_status()
        self.assertFalse(status["configured"])
        self.assertFalse(status["connected"])
        self.assertEqual(status["username"], "")

    def test_background_jobs_listing_and_retry(self):
        """Jobs listing reports pending queue metrics and retry restarts a blocked/failed job."""
        job = enqueue_job("run-123", "github_sync", payload={"force": False})
        update_job(job["id"], {"status": "failed", "error": "GitHub export rate limited"})

        # List jobs
        list_resp = self.client.get("/api/jobs")
        self.assertEqual(list_resp.status_code, 200)
        data = list_resp.json()
        self.assertGreaterEqual(data["count"], 1)

        # Retry job
        retry_resp = self.client.post(f"/api/jobs/{job['id']}/retry")
        self.assertEqual(retry_resp.status_code, 200)
        retry_data = retry_resp.json()
        self.assertEqual(retry_data["status"], "queued")
        self.assertEqual(retry_data["job"]["status"], "queued")
        self.assertIsNone(retry_data["job"]["error"])


if __name__ == "__main__":
    unittest.main()

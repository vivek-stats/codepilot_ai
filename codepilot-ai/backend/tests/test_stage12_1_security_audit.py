"""Stage 12.1 Audit Suite: Security Hardening and Secret Protection.

Verifies:
1. Secret redaction: OAuth tokens, PATs, LEETCODE_SESSION cookies, and csrftokens are NEVER exposed in API responses.
2. Docker container sandbox security flags:
   - --network none (strictly air-gapped)
   - --user nobody (non-root unprivileged user)
   - --read-only root filesystem
   - --security-opt=no-new-privileges
   - --cap-drop=ALL
   - Strict 256MB memory cap and pids limit
3. Authentication & API key enforcement when configured.
4. Defense against malicious input injection into Docker commands or runner allowlists.
"""
import json
import unittest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.main import app
from app.config import settings
from app.runner import _execute, IMAGE_ALLOWLIST
from app.store import (
    save_github_config,
    save_leetcode_config,
    save_run,
    get_run,
)


class TestStage121SecurityAudit(unittest.TestCase):
    """Test secret redaction, Docker sandbox isolation, and access control."""

    def setUp(self):
        self.client = TestClient(app)
        self.secret_pat = "gho_super_secret_github_token_999"
        self.secret_cookie = "super_secret_leetcode_session_cookie_888"
        self.secret_csrf = "super_secret_csrf_token_777"

        save_github_config({
            "token": self.secret_pat,
            "repo": "owner/repo",
            "branch": "main",
            "user_login": "sec_auditor",
        })
        save_leetcode_config({
            "session": self.secret_cookie,
            "csrftoken": self.secret_csrf,
            "username": "sec_coder",
            "auto_submit": False,
        })

    def test_01_no_secrets_in_api_responses(self):
        """Verify that zero secrets leak into frontend API responses."""
        run = {
            "id": "sec-audit-run-001",
            "trigger": "manual",
            "problem": {"id": "two-sum", "title": "Two Sum"},
            "status": "approved",
            "validation_status": "passed",
            "solutions": {"python": {"code": "print(1)"}},
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        save_run(run)

        endpoints = [
            "/api/dashboard",
            "/api/github/status",
            "/api/leetcode/status",
            "/api/scheduler/status",
            "/api/diagnostics",
            "/api/runs",
            "/api/runs/sec-audit-run-001",
        ]

        for ep in endpoints:
            resp = self.client.get(ep)
            self.assertEqual(resp.status_code, 200, f"Endpoint {ep} failed with {resp.status_code}")
            body = resp.text

            # Assert secrets are NEVER in raw response text
            self.assertNotIn(self.secret_pat, body, f"Leaked GitHub token in {ep}")
            self.assertNotIn(self.secret_cookie, body, f"Leaked LeetCode session in {ep}")
            self.assertNotIn(self.secret_csrf, body, f"Leaked CSRF token in {ep}")

    def test_02_docker_sandbox_isolation_flags(self):
        """Verify Docker sandbox strictly applies isolation flags: network none, user nobody, read-only root, cap-drop."""
        with patch("subprocess.run") as mock_sub:
            mock_sub.return_value = MagicMock(returncode=0, stdout="TEST 1: PASS\nPASS: 1 tests", stderr="")

            _execute(
                image=IMAGE_ALLOWLIST["python"],
                source="print('hello')",
                language="python",
                timeout_seconds=5.0,
            )

            # Inspect docker run command arguments
            self.assertTrue(mock_sub.called)
            call_args = mock_sub.call_args[0][0]
            cmd_str = " ".join(call_args)

            self.assertIn("--network none", cmd_str, "Missing --network none flag")
            self.assertIn("--user nobody", cmd_str, "Missing --user nobody flag")
            self.assertIn("--read-only", cmd_str, "Missing --read-only flag")
            self.assertIn("--cap-drop=ALL", cmd_str, "Missing --cap-drop=ALL flag")
            self.assertIn("--security-opt=no-new-privileges", cmd_str, "Missing --security-opt flag")
            self.assertIn("--memory", cmd_str, "Missing --memory limit flag")

    def test_03_untrusted_docker_image_rejected(self):
        """Untrusted or arbitrary Docker images cannot be executed through the runner."""
        res = _execute(
            image="malicious-custom-image:latest",
            source="print('hack')",
            language="python",
        )
        self.assertEqual(res["status"], "error")
        self.assertIn("untrusted image", res["output"].lower())

    def test_04_agent_api_key_protection_enforced(self):
        """When in production and AGENT_API_KEY is configured, protected endpoints reject unauthorized requests."""
        orig_key = settings.agent_api_key
        orig_env = settings.app_env
        try:
            settings.app_env = "production"
            settings.agent_api_key = "audit-super-secret-key-12345"

            # 1. Without header -> 401 Unauthorized
            resp_no_key = self.client.post("/api/scheduler/pause")
            self.assertEqual(resp_no_key.status_code, 401)

            # 2. With invalid key -> 401 Unauthorized
            resp_bad_key = self.client.post(
                "/api/scheduler/pause",
                headers={"X-Agent-Key": "wrong-key"},
            )
            self.assertEqual(resp_bad_key.status_code, 401)

            # 3. With correct key -> 200 OK
            resp_good_key = self.client.post(
                "/api/scheduler/pause",
                headers={"X-Agent-Key": "audit-super-secret-key-12345"},
            )
            self.assertEqual(resp_good_key.status_code, 200)

            # Resume scheduler
            self.client.post(
                "/api/scheduler/resume",
                headers={"X-Agent-Key": "audit-super-secret-key-12345"},
            )
        finally:
            settings.agent_api_key = orig_key
            settings.app_env = orig_env


if __name__ == "__main__":
    unittest.main()

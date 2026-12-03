"""Comprehensive test suite for CodePilot AI Stage 7A: GitHub OAuth Login and Integration."""
import base64
import json
import time
import unittest
from unittest.mock import patch

import httpx
from starlette.testclient import TestClient

from app.config import settings
from app.crypto import encrypt_secret, decrypt_secret
from app.github_oauth import (
    generate_oauth_state,
    validate_oauth_state,
    build_authorization_url,
    exchange_code_for_token,
    sanitize_redirect_url,
    is_oauth_configured,
    _oauth_states,
)
from app.github_service import (
    get_current_github_status,
    sync_run_to_github,
    verify_token,
)
from app.main import app
from app.store import (
    clear_github_config,
    get_github_config,
    save_github_config,
    save_run,
    get_run,
)


class TestGitHubOAuthStateAndSecurity(unittest.TestCase):
    """Test cryptographic state generation, single-use enforcement, TTL expiration, and URL sanitization."""

    def setUp(self):
        clear_github_config()
        _oauth_states.clear()

    def tearDown(self):
        clear_github_config()
        _oauth_states.clear()

    def test_state_generation_is_random_and_unique(self):
        states = {generate_oauth_state() for _ in range(25)}
        self.assertEqual(len(states), 25, "All generated OAuth state values must be distinct")
        for s in states:
            self.assertGreaterEqual(len(s), 32)

    def test_state_single_use_enforcement(self):
        state = generate_oauth_state()
        valid, redirect_url, err = validate_oauth_state(state)
        self.assertTrue(valid)
        self.assertIsNone(err)

        # Attempt to reuse the exact same state -> must fail
        valid_second, _, err_second = validate_oauth_state(state)
        self.assertFalse(valid_second)
        self.assertIn("Invalid, expired, or already used", err_second)

    def test_state_rejection_missing_or_invalid(self):
        valid, _, err = validate_oauth_state(None)
        self.assertFalse(valid)
        self.assertIn("Missing OAuth state", err)

        valid_empty, _, _ = validate_oauth_state("   ")
        self.assertFalse(valid_empty)

        valid_fake, _, err_fake = validate_oauth_state("completely-forged-state-token")
        self.assertFalse(valid_fake)
        self.assertIn("Invalid, expired, or already used", err_fake)

    def test_state_ttl_expiration(self):
        state = generate_oauth_state()
        # Simulate time passage beyond 600s TTL
        _oauth_states[state]["created_at"] = time.time() - 601

        valid, _, err = validate_oauth_state(state)
        self.assertFalse(valid)
        self.assertIn("expired", err.lower())

    def test_sanitize_redirect_url_prevents_open_redirect(self):
        # Trusted local origin
        self.assertEqual(
            sanitize_redirect_url("http://localhost:3000/dashboard"),
            "http://localhost:3000/dashboard",
        )
        # Untrusted malicious origin redirected to default
        malicious = "https://attacker.evil.com/steal-creds"
        sanitized = sanitize_redirect_url(malicious)
        self.assertEqual(sanitized, settings.frontend_url.rstrip("/"))
        self.assertNotIn("attacker.evil.com", sanitized)

        # Javascript or file schemes rejected
        self.assertEqual(sanitize_redirect_url("javascript:alert(1)"), settings.frontend_url.rstrip("/"))

    def test_authorization_url_generation(self):
        with patch.object(settings, "github_client_id", "test_client_id_123"), \
             patch.object(settings, "github_oauth_callback_url", "http://localhost:8000/api/github/oauth/callback"), \
             patch.object(settings, "github_oauth_scope", "repo"):
            
            state = generate_oauth_state()
            auth_url = build_authorization_url(state)
            self.assertIn("https://github.com/login/oauth/authorize", auth_url)
            self.assertIn("client_id=test_client_id_123", auth_url)
            self.assertIn("state=" + state, auth_url)
            self.assertIn("scope=repo", auth_url)
            self.assertIn("redirect_uri=http%3A%2F%2Flocalhost%3A8000%2Fapi%2Fgithub%2Foauth%2Fcallback", auth_url)


class TestGitHubOAuthTokenExchange(unittest.IsolatedAsyncioTestCase):
    """Test server-side code exchange and error handling using mocked HTTP responses."""

    def setUp(self):
        clear_github_config()

    def tearDown(self):
        clear_github_config()

    async def test_successful_token_exchange(self):
        def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.url.path, "/login/oauth/access_token")
            data = json.loads(request.content)
            self.assertEqual(data["code"], "mock_auth_code_123")
            self.assertEqual(data["client_id"], "test_id")
            self.assertEqual(data["client_secret"], "test_secret")
            return httpx.Response(
                200,
                json={
                    "access_token": "gho_mock_user_access_token_abc789",
                    "token_type": "bearer",
                    "scope": "repo,read:user",
                },
            )

        with patch.object(settings, "github_client_id", "test_id"), \
             patch.object(settings, "github_client_secret", "test_secret"), \
             patch("httpx.AsyncClient", return_value=httpx.AsyncClient(transport=httpx.MockTransport(handler))):

            res = await exchange_code_for_token("mock_auth_code_123")
            self.assertTrue(res["success"])
            self.assertEqual(res["access_token"], "gho_mock_user_access_token_abc789")
            self.assertEqual(res["token_type"], "bearer")

    async def test_token_exchange_rejection_bad_code(self):
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={
                    "error": "bad_verification_code",
                    "error_description": "The code passed is incorrect or has expired.",
                },
            )

        with patch.object(settings, "github_client_id", "test_id"), \
             patch.object(settings, "github_client_secret", "test_secret"), \
             patch("httpx.AsyncClient", return_value=httpx.AsyncClient(transport=httpx.MockTransport(handler))):

            res = await exchange_code_for_token("expired_code")
            self.assertFalse(res["success"])
            self.assertIn("incorrect or has expired", res["error"])

    async def test_token_exchange_missing_oauth_config(self):
        with patch.object(settings, "github_client_id", ""), \
             patch.object(settings, "github_client_secret", ""):
            res = await exchange_code_for_token("valid_code")
            self.assertFalse(res["success"])
            self.assertIn("not configured", res["error"].lower())


class TestGitHubOAuthApiEndpoints(unittest.TestCase):
    """Test FastAPI OAuth endpoints including authorize, callback, status, and disconnect."""

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def setUp(self):
        clear_github_config()
        _oauth_states.clear()

    def tearDown(self):
        clear_github_config()
        _oauth_states.clear()

    def test_authorize_endpoint_requires_oauth_config(self):
        with patch.object(settings, "github_client_id", ""), \
             patch.object(settings, "github_client_secret", ""):
            resp = self.client.get("/api/github/oauth/authorize")
            self.assertEqual(resp.status_code, 400)
            self.assertIn("not configured", resp.json()["detail"].lower())

    def test_authorize_endpoint_generates_url_and_state(self):
        with patch.object(settings, "github_client_id", "my_client_id"), \
             patch.object(settings, "github_client_secret", "my_client_secret"):
            resp = self.client.get("/api/github/oauth/authorize")
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertIn("authorization_url", data)
            self.assertIn("state", data)
            self.assertIn("client_id=my_client_id", data["authorization_url"])

    def test_authorize_endpoint_with_redirect_flag(self):
        with patch.object(settings, "github_client_id", "my_client_id"), \
             patch.object(settings, "github_client_secret", "my_client_secret"):
            resp = self.client.get("/api/github/oauth/authorize?redirect=true", follow_redirects=False)
            self.assertEqual(resp.status_code, 307)
            self.assertIn("https://github.com/login/oauth/authorize", resp.headers["location"])

    def test_callback_rejection_user_denied(self):
        # User clicks 'Cancel' on GitHub consent screen
        resp = self.client.get(
            "/api/github/oauth/callback?error=access_denied&error_description=The+user+has+denied+your+application+access",
            headers={"Accept": "application/json"},
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn("denied", resp.json()["detail"].lower())

    def test_callback_browser_redirect_on_user_denied(self):
        resp = self.client.get(
            "/api/github/oauth/callback?error=access_denied&error_description=User+cancelled",
            headers={"Accept": "text/html"},
            follow_redirects=False,
        )
        self.assertEqual(resp.status_code, 302)
        self.assertIn("github_error=", resp.headers["location"])

    def test_callback_rejection_invalid_state(self):
        resp = self.client.get(
            "/api/github/oauth/callback?code=mock_code&state=nonexistent_state",
            headers={"Accept": "application/json"},
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn("invalid, expired, or already used", resp.json()["detail"].lower())

    def test_successful_callback_flow_browser(self):
        state = generate_oauth_state()

        mock_token_result = {
            "success": True,
            "access_token": "gho_test_user_token_456",
            "token_type": "bearer",
            "scope": "repo",
        }
        mock_user_profile = {
            "valid": True,
            "login": "dev_coder",
            "name": "Dev Coder",
            "avatar_url": "https://avatars.githubusercontent.com/u/12345",
            "scopes": ["repo"],
        }

        with patch("app.main.exchange_code_for_token", return_value=mock_token_result), \
             patch("app.main.verify_token", return_value=mock_user_profile):

            resp = self.client.get(
                f"/api/github/oauth/callback?code=good_code&state={state}",
                headers={"Accept": "text/html"},
                follow_redirects=False,
            )
            self.assertEqual(resp.status_code, 302)
            self.assertIn("github_connected=true", resp.headers["location"])

            # Verify saved configuration
            cfg = get_github_config()
            self.assertEqual(cfg["token"], "gho_test_user_token_456")
            self.assertEqual(cfg["auth_type"], "oauth")
            self.assertEqual(cfg["user_login"], "dev_coder")
            self.assertFalse(cfg["disconnected"])

            # Verify status endpoint returns sanitized profile without exposing token
            status_resp = self.client.get("/api/github/status")
            self.assertEqual(status_resp.status_code, 200)
            status_data = status_resp.json()
            self.assertTrue(status_data["connected"])
            self.assertEqual(status_data["auth_type"], "oauth")
            self.assertEqual(status_data["user"]["login"], "dev_coder")
            self.assertEqual(status_data["user"]["avatar_url"], "https://avatars.githubusercontent.com/u/12345")
            self.assertNotIn("token", status_data)
            self.assertNotIn("gho_test_user_token_456", json.dumps(status_data))

    def test_successful_callback_flow_api_client(self):
        state = generate_oauth_state()

        mock_token_result = {
            "success": True,
            "access_token": "gho_api_token_789",
            "token_type": "bearer",
            "scope": "repo",
        }
        mock_user_profile = {
            "valid": True,
            "login": "api_user",
            "name": "API User",
            "avatar_url": "https://avatars.githubusercontent.com/u/67890",
            "scopes": ["repo"],
        }

        with patch("app.main.exchange_code_for_token", return_value=mock_token_result), \
             patch("app.main.verify_token", return_value=mock_user_profile):

            resp = self.client.get(
                f"/api/github/oauth/callback?code=good_code&state={state}",
                headers={"Accept": "application/json"},
            )
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertEqual(data["status"], "connected")
            self.assertEqual(data["auth_type"], "oauth")
            self.assertEqual(data["user"]["login"], "api_user")
            self.assertNotIn("token", data)

    def test_disconnect_flow_clears_credentials_and_provides_guidance(self):
        save_github_config({
            "token": "gho_token_to_clear",
            "auth_type": "oauth",
            "user_login": "will_disconnect",
        })
        self.assertTrue(get_current_github_status()["connected"])

        resp = self.client.post("/api/github/disconnect")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "disconnected")
        self.assertIn("revocation_guidance", data)
        self.assertIn("https://github.com/settings/applications", data["revocation_guidance"])

        status = get_current_github_status()
        self.assertFalse(status["connected"])
        self.assertIsNone(status["auth_type"])

    def test_token_encryption_at_rest(self):
        # Verify that save_github_config encrypts the token at rest
        save_github_config({
            "token": "gho_plaintext_token_to_encrypt",
            "auth_type": "oauth",
            "user_login": "enc_tester",
        })

        # Inspect raw in-memory config in store
        from app.store import _memory_github_config
        raw_stored_token = _memory_github_config.get("token", "")
        self.assertTrue(
            raw_stored_token.startswith("enc:v1:"),
            f"Stored token must be encrypted with prefix 'enc:v1:', got: {raw_stored_token}",
        )
        self.assertNotIn("gho_plaintext_token_to_encrypt", raw_stored_token)

        # Transparent retrieval decrypts properly
        cfg = get_github_config()
        self.assertEqual(cfg["token"], "gho_plaintext_token_to_encrypt")

    def test_pat_fallback_compatibility(self):
        # Connect via legacy PAT endpoint
        mock_user = {
            "valid": True,
            "login": "pat_user",
            "name": "PAT User",
            "avatar_url": "https://avatar.url",
            "scopes": ["repo"],
        }
        with patch("app.main.verify_token", return_value=mock_user):
            conn_resp = self.client.post(
                "/api/github/connect",
                json={"token": "ghp_legacy_pat_123", "repository": "", "branch": "main"},
            )
            self.assertEqual(conn_resp.status_code, 200)
            data = conn_resp.json()
            self.assertTrue(data["connected"])
            self.assertEqual(data["auth_type"], "pat")
            self.assertEqual(data["user"]["login"], "pat_user")


class TestGitHubOAuthSyncIntegration(unittest.IsolatedAsyncioTestCase):
    """Test that solutions synchronize seamlessly using OAuth credentials."""

    def setUp(self):
        clear_github_config()

    def tearDown(self):
        clear_github_config()

    async def test_oauth_token_used_for_solution_sync(self):
        # Prepare run that passed Docker sandbox validation
        run = {
            "id": "oauth-sync-test-run-001",
            "status": "validated",
            "validation_status": "passed",
            "problem": {
                "id": "two-sum",
                "title": "Two Sum",
                "difficulty": "Easy",
                "topics": ["Array"],
            },
            "validation_result": {
                "status": "passed",
                "languages": {
                    "python": {"status": "passed", "tests_passed": 3, "tests_total": 3, "duration_ms": 100},
                },
            },
            "solutions": {
                "python": {
                    "code": "class Solution:\n    def twoSum(self, nums, target):\n        return [0, 1]",
                    "approach": "Hash Table",
                },
            },
        }
        save_run(run)

        # Save OAuth credentials
        save_github_config({
            "token": "gho_oauth_access_token_xyz999",
            "auth_type": "oauth",
            "repo": "octocat/my-leetcode-repo",
            "branch": "main",
            "user_login": "octocat",
        })

        recorded_auth_headers = []

        def handler(request: httpx.Request) -> httpx.Response:
            recorded_auth_headers.append(request.headers.get("authorization", ""))
            if request.method == "GET" and "/contents/" in request.url.path:
                return httpx.Response(404, json={"message": "Not Found"})
            elif request.method == "PUT" and "/contents/" in request.url.path:
                return httpx.Response(
                    201,
                    json={
                        "content": {"path": request.url.path, "sha": "file_sha_123"},
                        "commit": {"sha": "commit_sha_oauth_123"},
                    },
                )
            return httpx.Response(404)

        with patch("httpx.AsyncClient", return_value=httpx.AsyncClient(transport=httpx.MockTransport(handler))):
            sync_res = await sync_run_to_github("oauth-sync-test-run-001")
            self.assertEqual(sync_res["status"], "synced")
            self.assertEqual(sync_res["commit_sha"], "commit_sha_oauth_123")
            self.assertEqual(len(sync_res["files"]), 2)  # Python solution + README.md

            # Verify that the OAuth Bearer token was used in the Authorization header
            for header in recorded_auth_headers:
                self.assertIn("Bearer gho_oauth_access_token_xyz999", header)

            # Verify sync history recorded
            status = get_current_github_status()
            self.assertIsNotNone(status.get("last_sync"))
            self.assertEqual(status["last_sync"]["status"], "synced")
            self.assertEqual(status["last_sync"]["commit_sha"], "commit_sha_oauth_123")

    async def test_unvalidated_solutions_remain_blocked_from_sync(self):
        run = {
            "id": "oauth-unvalidated-run",
            "status": "failed",
            "validation_status": "failed",
            "problem": {"id": "two-sum", "title": "Two Sum"},
            "validation_result": {"status": "failed", "languages": {}},
            "solutions": {"python": {"code": "bad code"}},
        }
        save_run(run)
        save_github_config({
            "token": "gho_valid_oauth_token",
            "auth_type": "oauth",
            "repo": "octocat/repo",
        })

        res = await sync_run_to_github("oauth-unvalidated-run")
        self.assertEqual(res["status"], "skipped")
        self.assertIn("Only passed solutions are eligible", res["reason"])


class TestGitHubOAuthPersistenceAndLifecycle(unittest.TestCase):
    """Regression tests for GitHub OAuth persistence, lifecycle stability, and credential survival."""

    def setUp(self):
        self.client = TestClient(app)
        clear_github_config()
        _oauth_states.clear()

    def tearDown(self):
        clear_github_config()
        _oauth_states.clear()

    def test_1_oauth_callback_successfully_saves_credentials(self):
        state = generate_oauth_state()
        mock_token_res = {"success": True, "access_token": "gho_callback_token_123", "token_type": "bearer"}
        mock_user = {
            "valid": True,
            "login": "octocat_tester",
            "name": "Octo Cat",
            "avatar_url": "https://avatar.url/octo",
            "scopes": ["repo"],
        }
        with patch("app.main.exchange_code_for_token", return_value=mock_token_res), \
             patch("app.main.verify_token", return_value=mock_user):
            resp = self.client.get(f"/api/github/oauth/callback?code=valid_code_123&state={state}", follow_redirects=False)
            self.assertEqual(resp.status_code, 302)
            self.assertIn("github_connected=true", resp.headers["location"])

        cfg = get_github_config()
        self.assertEqual(cfg["token"], "gho_callback_token_123")
        self.assertEqual(cfg["auth_type"], "oauth")
        self.assertEqual(cfg["user_login"], "octocat_tester")
        self.assertFalse(cfg["disconnected"])

    def test_2_saved_oauth_credentials_survive_fresh_backend_request(self):
        # Save credentials
        save_github_config({
            "token": "gho_persistent_token_456",
            "auth_type": "oauth",
            "user_login": "persist_user",
            "user_name": "Persist User",
        })
        # Fresh status call via HTTP TestClient
        resp = self.client.get("/api/github/status")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["connected"])
        self.assertEqual(data["auth_type"], "oauth")
        self.assertEqual(data["user"]["login"], "persist_user")

    def test_3_status_endpoint_returns_connected_after_callback(self):
        state = generate_oauth_state()
        mock_token_res = {"success": True, "access_token": "gho_status_check_789"}
        mock_user = {"valid": True, "login": "active_user", "name": "Active", "avatar_url": "", "scopes": ["repo"]}
        with patch("app.main.exchange_code_for_token", return_value=mock_token_res), \
             patch("app.main.verify_token", return_value=mock_user):
            self.client.get(f"/api/github/oauth/callback?code=active_code&state={state}", follow_redirects=False)

        resp = self.client.get("/api/github/status")
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()["connected"])
        self.assertEqual(resp.json()["user"]["login"], "active_user")

    def test_4_encrypted_token_can_be_decrypted_using_configured_key(self):
        raw = "gho_secret_token_to_verify_encryption_and_decryption"
        enc = encrypt_secret(raw)
        self.assertTrue(enc.startswith("enc:v1:"))
        dec = decrypt_secret(enc)
        self.assertEqual(dec, raw)

    def test_5_repository_configuration_updates_do_not_erase_oauth_credentials(self):
        save_github_config({
            "token": "gho_oauth_keep_alive",
            "auth_type": "oauth",
            "user_login": "repo_manager",
            "user_name": "Repo Manager",
        })

        # Update repo and branch settings
        save_github_config({
            "repo": "owner/new-repository",
            "branch": "develop",
            "auto_sync": True,
        })

        cfg = get_github_config()
        self.assertEqual(cfg["token"], "gho_oauth_keep_alive")
        self.assertEqual(cfg["auth_type"], "oauth")
        self.assertEqual(cfg["user_login"], "repo_manager")
        self.assertEqual(cfg["repo"], "owner/new-repository")
        self.assertEqual(cfg["branch"], "develop")
        self.assertTrue(cfg["auto_sync"])

    def test_6_repeated_status_requests_do_not_change_valid_connection_to_disconnected(self):
        save_github_config({
            "token": "gho_stable_connection_token",
            "auth_type": "oauth",
            "user_login": "stable_user",
        })

        for _ in range(10):
            resp = self.client.get("/api/github/status")
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertTrue(data["connected"])
            self.assertEqual(data["auth_type"], "oauth")
            self.assertEqual(data["user"]["login"], "stable_user")

    def test_7_disconnect_clears_credentials_only_when_explicitly_requested(self):
        save_github_config({
            "token": "gho_to_be_disconnected",
            "auth_type": "oauth",
            "user_login": "disconnect_user",
        })
        status_before = self.client.get("/api/github/status").json()
        self.assertTrue(status_before["connected"])

        # Explicit disconnect
        disc_resp = self.client.post("/api/github/disconnect")
        self.assertEqual(disc_resp.status_code, 200)

        status_after = self.client.get("/api/github/status").json()
        self.assertFalse(status_after["connected"])
        self.assertIsNone(status_after["auth_type"])
        self.assertIsNone(status_after["user"])

    def test_8_invalid_encryption_keys_produce_clear_safe_error(self):
        enc = encrypt_secret("some_secret_text")
        # Attempt decryption with a completely mismatched custom key
        dec = decrypt_secret(enc, custom_key="completely-wrong-key-source-value")
        self.assertEqual(dec, "", "Mismatched encryption key must return empty string and not crash")

    def test_9_pat_fallback_continues_to_work(self):
        mock_user = {"valid": True, "login": "pat_fallback_dev", "name": "PAT Dev", "avatar_url": "", "scopes": ["repo"]}
        with patch("app.main.verify_token", return_value=mock_user):
            resp = self.client.post(
                "/api/github/connect",
                json={"token": "ghp_pat_fallback_token_999", "repository": "", "branch": "main"},
            )
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertTrue(data["connected"])
            self.assertEqual(data["auth_type"], "pat")
            self.assertEqual(data["user"]["login"], "pat_fallback_dev")


if __name__ == "__main__":
    unittest.main()

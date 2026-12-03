"""Tests for Stage 7B: Improved LeetCode Account Connection and Session Management."""
import unittest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient

from app.main import app
from app.config import settings
from app.store import (
    save_run,
    save_leetcode_config,
    get_leetcode_config,
    clear_leetcode_config,
    record_submission,
)
from app.leetcode_service import (
    parse_leetcode_cookies,
    has_cookie_header,
    clean_cookie_value,
    verify_session,
    verify_current_stored_session,
    get_current_leetcode_status,
)


class TestLeetCodeCookieParser(unittest.TestCase):
    """Unit tests for parse_leetcode_cookies helper and diverse real-world cURL formats."""

    def test_parse_cookie_header(self):
        """Extract tokens from standard Cookie header string."""
        raw = "Cookie: session_id=123; LEETCODE_SESSION=sess_abc_123; csrftoken=csrf_xyz_789; theme=dark"
        sess, csrf = parse_leetcode_cookies(raw)
        self.assertEqual(sess, "sess_abc_123")
        self.assertEqual(csrf, "csrf_xyz_789")

    def test_parse_semicolon_separated(self):
        """Extract tokens from key=value; key=value string without Cookie: prefix."""
        raw = "LEETCODE_SESSION=sess_hello; csrftoken=csrf_world"
        sess, csrf = parse_leetcode_cookies(raw)
        self.assertEqual(sess, "sess_hello")
        self.assertEqual(csrf, "csrf_world")

    def test_parse_curl_command_single_quotes(self):
        """Extract tokens from DevTools cURL command with -H and single quotes."""
        curl_cmd = (
            "curl 'https://leetcode.com/graphql' "
            "-H 'authority: leetcode.com' "
            "-H 'accept: */*' "
            "-H 'cookie: _ga=GA1.2.3; csrftoken=csrf_token_999; LEETCODE_SESSION=my_sess_token_456; grp=1' "
            "--compressed"
        )
        sess, csrf = parse_leetcode_cookies(curl_cmd)
        self.assertEqual(sess, "my_sess_token_456")
        self.assertEqual(csrf, "csrf_token_999")

    def test_parse_curl_double_quotes(self):
        """Extract tokens from cURL command with double-quoted -H header."""
        curl_cmd = 'curl "https://leetcode.com/graphql" -H "Cookie: LEETCODE_SESSION=sess_dq_1; csrftoken=csrf_dq_2"'
        sess, csrf = parse_leetcode_cookies(curl_cmd)
        self.assertEqual(sess, "sess_dq_1")
        self.assertEqual(csrf, "csrf_dq_2")

    def test_parse_curl_b_flag(self):
        """Extract tokens from cURL command with -b flag."""
        curl_cmd = "curl 'https://leetcode.com/graphql' -b 'LEETCODE_SESSION=sess_b_val; csrftoken=csrf_b_val'"
        sess, csrf = parse_leetcode_cookies(curl_cmd)
        self.assertEqual(sess, "sess_b_val")
        self.assertEqual(csrf, "csrf_b_val")

    def test_parse_curl_cookie_flag(self):
        """Extract tokens from cURL command with --cookie flag."""
        curl_cmd = 'curl "https://leetcode.com/graphql" --cookie "LEETCODE_SESSION=sess_cookie_flag; csrftoken=csrf_cookie_flag"'
        sess, csrf = parse_leetcode_cookies(curl_cmd)
        self.assertEqual(sess, "sess_cookie_flag")
        self.assertEqual(csrf, "csrf_cookie_flag")

    def test_parse_curl_windows_cmd_carets(self):
        """Extract tokens from Windows CMD cURL using caret line continuations and carets."""
        cmd = (
            'curl ^"https://leetcode.com/graphql^" ^\r\n'
            '  -H ^"Cookie: LEETCODE_SESSION=sess_caret_cmd; csrftoken=csrf_caret_cmd^"'
        )
        sess, csrf = parse_leetcode_cookies(cmd)
        self.assertEqual(sess, "sess_caret_cmd")
        self.assertEqual(csrf, "csrf_caret_cmd")

    def test_parse_curl_bash_multiline_backslashes(self):
        """Extract tokens from bash multiline cURL with backslash line continuations."""
        cmd = (
            "curl 'https://leetcode.com/graphql' \\\r\n"
            "  -H 'Cookie: LEETCODE_SESSION=sess_bash_multi; csrftoken=csrf_bash_multi' \\\r\n"
            "  --compressed"
        )
        sess, csrf = parse_leetcode_cookies(cmd)
        self.assertEqual(sess, "sess_bash_multi")
        self.assertEqual(csrf, "csrf_bash_multi")

    def test_parse_curl_powershell_backticks(self):
        """Extract tokens from PowerShell cURL using backticks for line continuation and escaping."""
        cmd = (
            "curl.exe 'https://leetcode.com/graphql' `\r\n"
            "  -H `\"Cookie: LEETCODE_SESSION=sess_ps_tick; csrftoken=csrf_ps_tick`\""
        )
        sess, csrf = parse_leetcode_cookies(cmd)
        self.assertEqual(sess, "sess_ps_tick")
        self.assertEqual(csrf, "csrf_ps_tick")

    def test_parse_curl_windows_cmd_escaped_quotes(self):
        """Extract tokens from CMD cURL with internal backslash-escaped quotes."""
        cmd = 'curl "https://leetcode.com/graphql" -H "Cookie: LEETCODE_SESSION=\\"sess_cmd_esc\\"; csrftoken=\\"csrf_cmd_esc\\""'
        sess, csrf = parse_leetcode_cookies(cmd)
        self.assertEqual(sess, "sess_cmd_esc")
        self.assertEqual(csrf, "csrf_cmd_esc")

    def test_parse_curl_windows_cmd_doubled_quotes(self):
        """Extract tokens from CMD cURL with doubled quotes."""
        cmd = 'curl "https://leetcode.com/graphql" -H "Cookie: LEETCODE_SESSION=""sess_doubled""; csrftoken=""csrf_doubled"""'
        sess, csrf = parse_leetcode_cookies(cmd)
        self.assertEqual(sess, "sess_doubled")
        self.assertEqual(csrf, "csrf_doubled")

    def test_parse_case_insensitive_matching(self):
        """Cookie headers match case-insensitively (cookie:, Cookie:, COOKIE:)."""
        raw1 = "cookie: LEETCODE_SESSION=sess_lower; csrftoken=csrf_lower"
        raw2 = "COOKIE: LEETCODE_SESSION=sess_upper; csrftoken=csrf_upper"
        self.assertEqual(parse_leetcode_cookies(raw1), ("sess_lower", "csrf_lower"))
        self.assertEqual(parse_leetcode_cookies(raw2), ("sess_upper", "csrf_upper"))

    def test_parse_quoted_cookie_values(self):
        """RFC 6265 quoted cookie values are unquoted safely."""
        raw = 'Cookie: LEETCODE_SESSION="sess_quoted_val"; csrftoken="csrf_quoted_val"'
        sess, csrf = parse_leetcode_cookies(raw)
        self.assertEqual(sess, "sess_quoted_val")
        self.assertEqual(csrf, "csrf_quoted_val")

    def test_parse_whitespace_around_equals(self):
        """Handles spaces around equals signs in cookie definitions."""
        raw = "Cookie: LEETCODE_SESSION = sess_spaces ; csrftoken = csrf_spaces"
        sess, csrf = parse_leetcode_cookies(raw)
        self.assertEqual(sess, "sess_spaces")
        self.assertEqual(csrf, "csrf_spaces")

    def test_parse_base64_padding_preserved(self):
        """JWT base64 padding '=' characters inside the token are preserved."""
        raw = "Cookie: LEETCODE_SESSION=eyJhbGciOiJIUzI1NiJ9==; csrftoken=csrf_val"
        sess, csrf = parse_leetcode_cookies(raw)
        self.assertEqual(sess, "eyJhbGciOiJIUzI1NiJ9==")
        self.assertEqual(csrf, "csrf_val")

    def test_parse_x_csrftoken_header_fallback(self):
        """Extracts csrf token from -H 'x-csrftoken: ...' if not in cookies."""
        raw = "curl 'https://leetcode.com/graphql' -H 'Cookie: LEETCODE_SESSION=sess_fallback' -H 'x-csrftoken: csrf_fallback_token'"
        sess, csrf = parse_leetcode_cookies(raw)
        self.assertEqual(sess, "sess_fallback")
        self.assertEqual(csrf, "csrf_fallback_token")

    def test_no_leakage_of_adjacent_headers_or_arguments(self):
        """Does not leak subsequent headers or arguments into the cookie values."""
        curl_cmd = (
            "curl 'https://leetcode.com/graphql' "
            "-H 'cookie: LEETCODE_SESSION=clean_sess; csrftoken=clean_csrf' "
            "-H 'origin: https://leetcode.com' "
            "--data-raw '{\"query\":\"query { userStatus }\"}' "
            "--compressed"
        )
        sess, csrf = parse_leetcode_cookies(curl_cmd)
        self.assertEqual(sess, "clean_sess")
        self.assertEqual(csrf, "clean_csrf")
        self.assertNotIn("origin", sess)
        self.assertNotIn("origin", csrf)
        self.assertNotIn("query", sess)

    def test_has_cookie_header_detection(self):
        """Helper correctly identifies inputs containing cookie headers or cURL cookie flags."""
        self.assertTrue(has_cookie_header("Cookie: csrftoken=abc"))
        self.assertTrue(has_cookie_header("cookie: LEETCODE_SESSION=xyz"))
        self.assertTrue(has_cookie_header("curl 'url' -H 'Cookie: foo=bar'"))
        self.assertTrue(has_cookie_header("curl 'url' -H 'cookie: foo=bar'"))
        self.assertTrue(has_cookie_header('curl "url" -H "Cookie: foo=bar"'))
        self.assertTrue(has_cookie_header("curl 'url' -b 'foo=bar'"))
        self.assertTrue(has_cookie_header("curl 'url' --cookie 'foo=bar'"))
        self.assertTrue(has_cookie_header("csrftoken=abc; other=def"))
        self.assertFalse(has_cookie_header("curl 'https://leetcode.com' -H 'accept: */*'"))
        self.assertFalse(has_cookie_header("eyJhbGciOiJIUzI1NiJ9.raw_token_only"))
        self.assertFalse(has_cookie_header(""))

    def test_malformed_inputs_handled_safely(self):
        """Malformed cURL and input strings do not raise unhandled exceptions."""
        malformed_samples = [
            "curl --unrecognized-flag-only",
            "curl",
            "curl -H 'cookie:'",
            "curl 'https://leetcode.com' -H 'Cookie: broken'",
            "Cookie:",
            'curl -H "Cookie: LEETCODE_SESSION=sess_unclosed',
            "Cookie: csrftoken=",
            "Cookie: LEETCODE_SESSION=; csrftoken=",
            "    ",
            None,
        ]
        for s in malformed_samples:
            sess, csrf = parse_leetcode_cookies(s or "")
            self.assertIsInstance(sess, str)
            self.assertIsInstance(csrf, str)

    def test_parse_raw_session_token_only(self):
        """Accept raw LEETCODE_SESSION string directly if no format matched."""
        raw = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.session_payload"
        sess, csrf = parse_leetcode_cookies(raw)
        self.assertEqual(sess, raw)
        self.assertEqual(csrf, "")

    def test_parse_empty_input(self):
        """Returns empty strings if input is empty."""
        sess, csrf = parse_leetcode_cookies("")
        self.assertEqual(sess, "")
        self.assertEqual(csrf, "")

    def test_parse_missing_session_in_cookies(self):
        """Returns empty session if cookie string lacks LEETCODE_SESSION."""
        raw = "Cookie: csrftoken=abc; other=def"
        sess, csrf = parse_leetcode_cookies(raw)
        self.assertEqual(sess, "")
        self.assertEqual(csrf, "abc")


class TestLeetCodeSessionVerification(unittest.IsolatedAsyncioTestCase):
    """Unit tests for verify_current_stored_session."""

    def setUp(self):
        clear_leetcode_config()

    def tearDown(self):
        clear_leetcode_config()

    async def test_verify_current_stored_session_when_not_connected(self):
        """When no session stored, verify_current_stored_session returns valid=False."""
        res = await verify_current_stored_session()
        self.assertFalse(res["valid"])
        self.assertIn("No LeetCode session", res["error"])

    @patch("app.leetcode_service.verify_session")
    async def test_verify_current_stored_session_success(self, mock_verify):
        """Valid stored session updates metadata and returns success."""
        save_leetcode_config({
            "session": "valid_stored_sess",
            "csrftoken": "valid_csrf",
            "username": "coder_jane",
        })
        mock_verify.return_value = {
            "valid": True,
            "username": "coder_jane",
            "user_slug": "coder-jane",
            "is_premium": True,
        }

        res = await verify_current_stored_session()
        self.assertTrue(res["valid"])
        self.assertEqual(res["username"], "coder_jane")
        self.assertEqual(res["user_slug"], "coder-jane")
        self.assertTrue(res["is_premium"])
        self.assertIn("last_verified_at", res)

        cfg = get_leetcode_config()
        self.assertTrue(cfg.get("session_valid"))
        self.assertTrue(cfg.get("is_premium"))

    @patch("app.leetcode_service.verify_session")
    async def test_verify_current_stored_session_expired(self, mock_verify):
        """Expired stored session marks session_valid=False and preserves info."""
        save_leetcode_config({
            "session": "expired_sess",
            "csrftoken": "some_csrf",
            "username": "coder_jane",
        })
        mock_verify.return_value = {
            "valid": False,
            "error": "LeetCode authentication rejected (HTTP 401/403).",
        }

        res = await verify_current_stored_session()
        self.assertFalse(res["valid"])
        self.assertIn("rejected", res["error"])

        cfg = get_leetcode_config()
        self.assertFalse(cfg.get("session_valid"))


class TestLeetCodeConnectApi(unittest.TestCase):
    """Integration tests for Stage 7B LeetCode connect/verify/status/disconnect routes."""

    def setUp(self):
        self.client = TestClient(app)
        self.headers = {"x-agent-key": settings.agent_api_key}
        clear_leetcode_config()

    def tearDown(self):
        clear_leetcode_config()

    @patch("app.main.verify_session")
    def test_connect_with_raw_cookie_header(self, mock_verify):
        """POST /api/leetcode/connect succeeds with raw DevTools Cookie header."""
        mock_verify.return_value = {
            "valid": True,
            "username": "fast_coder",
            "user_slug": "fast-coder",
            "is_premium": False,
        }

        payload = {
            "raw_cookie": "Cookie: csrftoken=mycsrf123; LEETCODE_SESSION=mysess456",
            "auto_submit": False,
            "preferred_language": "python",
        }
        resp = self.client.post("/api/leetcode/connect", json=payload, headers=self.headers)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["connected"])
        self.assertEqual(data["username"], "fast_coder")
        self.assertEqual(data["user_slug"], "fast-coder")
        self.assertFalse(data["is_premium"])

        # Check stored config
        raw_cfg = get_leetcode_config()
        self.assertEqual(raw_cfg.get("username"), "fast_coder")
        self.assertEqual(raw_cfg.get("user_slug"), "fast-coder")
        self.assertEqual(raw_cfg.get("session"), "mysess456")
        self.assertEqual(raw_cfg.get("csrftoken"), "mycsrf123")

    @patch("app.main.verify_session")
    def test_connect_with_cmd_escaped_curl(self, mock_verify):
        """POST /api/leetcode/connect succeeds with Windows CMD cURL and escaped quotes."""
        mock_verify.return_value = {
            "valid": True,
            "username": "cmd_coder",
            "user_slug": "cmd-coder",
            "is_premium": True,
        }

        cmd_payload = {
            "raw_cookie": 'curl "https://leetcode.com/graphql" -H "Cookie: LEETCODE_SESSION=\\"cmd_sess_999\\"; csrftoken=\\"cmd_csrf_888\\""',
            "auto_submit": False,
            "preferred_language": "cpp",
        }
        resp = self.client.post("/api/leetcode/connect", json=cmd_payload, headers=self.headers)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["connected"])
        self.assertEqual(data["username"], "cmd_coder")

        raw_cfg = get_leetcode_config()
        self.assertEqual(raw_cfg.get("session"), "cmd_sess_999")
        self.assertEqual(raw_cfg.get("csrftoken"), "cmd_csrf_888")

    def test_connect_cookie_header_missing_session_returns_specific_400(self):
        """POST /api/leetcode/connect returns specific 400 when Cookie header exists but lacks session."""
        payload = {
            "raw_cookie": "Cookie: csrftoken=only_csrf_token; theme=dark",
        }
        resp = self.client.post("/api/leetcode/connect", json=payload, headers=self.headers)
        self.assertEqual(resp.status_code, 400)
        self.assertIn("Cookie header detected, but required 'LEETCODE_SESSION' cookie is missing", resp.json()["detail"])

    def test_connect_curl_missing_session_returns_specific_400(self):
        """POST /api/leetcode/connect returns specific 400 when cURL Cookie header lacks session."""
        payload = {
            "raw_cookie": "curl 'https://leetcode.com' -H 'cookie: csrftoken=abc; other=def'",
        }
        resp = self.client.post("/api/leetcode/connect", json=payload, headers=self.headers)
        self.assertEqual(resp.status_code, 400)
        self.assertIn("Cookie header detected, but required 'LEETCODE_SESSION' cookie is missing", resp.json()["detail"])

    @patch("app.main.verify_session")
    def test_connect_with_separate_tokens(self, mock_verify):
        """POST /api/leetcode/connect backwards compatibility with separate fields."""
        mock_verify.return_value = {
            "valid": True,
            "username": "sep_coder",
            "user_slug": "sep-coder",
            "is_premium": True,
        }

        payload = {
            "leetcode_session": "sess_separate_789",
            "csrf_token": "csrf_separate_101",
            "auto_submit": False,
        }
        resp = self.client.post("/api/leetcode/connect", json=payload, headers=self.headers)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["connected"])
        self.assertEqual(data["username"], "sep_coder")
        self.assertTrue(data["is_premium"])

    def test_connect_missing_all_inputs(self):
        """POST /api/leetcode/connect with neither raw_cookie nor leetcode_session returns 400."""
        resp = self.client.post("/api/leetcode/connect", json={}, headers=self.headers)
        self.assertEqual(resp.status_code, 400)
        self.assertIn("LEETCODE_SESSION cookie is required", resp.json()["detail"])

    @patch("app.main.verify_session")
    def test_connect_invalid_session_returns_400(self, mock_verify):
        """POST /api/leetcode/connect returns 400 when session is invalid."""
        mock_verify.return_value = {
            "valid": False,
            "error": "Session cookie is invalid or expired.",
        }
        resp = self.client.post("/api/leetcode/connect", json={"leetcode_session": "bad_token"}, headers=self.headers)
        self.assertEqual(resp.status_code, 400)
        self.assertIn("invalid or expired", resp.json()["detail"])

    @patch("app.main.verify_current_stored_session")
    def test_verify_endpoint(self, mock_verify_current):
        """POST /api/leetcode/verify returns verification status."""
        mock_verify_current.return_value = {
            "valid": True,
            "username": "active_user",
            "user_slug": "active-user",
            "is_premium": False,
            "last_verified_at": "2026-10-29T00:00:00Z",
            "status": {
                "connected": True,
                "username": "active_user",
                "user_slug": "active-user",
                "is_premium": False,
                "auto_submit": False,
                "preferred_language": "python",
                "session_valid": True,
            },
        }

        resp = self.client.post("/api/leetcode/verify", headers=self.headers)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["valid"])
        self.assertEqual(data["username"], "active_user")

    def test_status_endpoint_never_leaks_tokens(self):
        """GET /api/leetcode/status provides rich user status but never exposes session or csrf."""
        save_leetcode_config({
            "session": "secret_session_token_123",
            "csrftoken": "secret_csrf_token_456",
            "username": "secure_coder",
            "user_slug": "secure-coder",
            "is_premium": True,
            "last_verified_at": "2026-10-29T01:00:00Z",
            "session_valid": True,
        })

        resp = self.client.get("/api/leetcode/status")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["connected"])
        self.assertEqual(data["username"], "secure_coder")
        self.assertEqual(data["user_slug"], "secure-coder")
        self.assertTrue(data["is_premium"])
        self.assertEqual(data["last_verified_at"], "2026-10-29T01:00:00Z")
        self.assertTrue(data["session_valid"])

        # Check absence of secret keys
        self.assertNotIn("session", data)
        self.assertNotIn("csrftoken", data)
        self.assertNotIn("csrf_token", data)
        self.assertNotIn("leetcode_session", data)

        raw_json_str = resp.text
        self.assertNotIn("secret_session_token_123", raw_json_str)
        self.assertNotIn("secret_csrf_token_456", raw_json_str)

    def test_disconnect_clears_all_metadata(self):
        """POST /api/leetcode/disconnect clears session, username, and user_slug."""
        save_leetcode_config({
            "session": "sess_to_clear",
            "csrftoken": "csrf_to_clear",
            "username": "coder_temp",
            "user_slug": "coder-temp",
            "is_premium": True,
        })

        resp = self.client.post("/api/leetcode/disconnect", headers=self.headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "disconnected")

        # Status check
        status_resp = self.client.get("/api/leetcode/status")
        status_data = status_resp.json()
        self.assertFalse(status_data["connected"])
        self.assertEqual(status_data["username"], "")
        self.assertEqual(status_data["user_slug"], "")
        self.assertFalse(status_data["is_premium"])


if __name__ == "__main__":
    unittest.main()

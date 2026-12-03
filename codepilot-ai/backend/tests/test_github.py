"""Comprehensive test suite for CodePilot AI Stage 3: Secure GitHub Integration & Solution Sync."""
import base64
import json
import unittest
from unittest.mock import patch
import httpx
from starlette.testclient import TestClient

from app.main import app
from app.store import (
    save_run,
    get_run,
    update_run,
    save_github_config,
    clear_github_config,
    get_github_config,
    list_sync_history,
)
from app.github_service import (
    verify_token,
    verify_repo_access,
    list_user_repos,
    sync_run_to_github,
    validate_repo_identifier,
    validate_branch_name,
    get_current_github_status,
)


class TestGitHubSecurityAndFormat(unittest.TestCase):
    """Test validation of repositories, branches, and secret isolation."""

    def test_repo_identifier_validation(self):
        self.assertTrue(validate_repo_identifier("octocat/algorithms"))
        self.assertTrue(validate_repo_identifier("my-org/code_pilot-2026.repo"))
        self.assertFalse(validate_repo_identifier("invalid_repo_without_owner"))
        self.assertFalse(validate_repo_identifier("../escape/path"))
        self.assertFalse(validate_repo_identifier("owner/repo; rm -rf /"))
        self.assertFalse(validate_repo_identifier(""))

    def test_branch_name_validation(self):
        self.assertTrue(validate_branch_name("main"))
        self.assertTrue(validate_branch_name("feature/stage-3"))
        self.assertTrue(validate_branch_name("v1.0.0"))
        self.assertFalse(validate_branch_name("bad branch name"))
        self.assertFalse(validate_branch_name("branch;echo 1"))
        self.assertFalse(validate_branch_name(""))

    def test_token_never_exposed_in_status(self):
        save_github_config({
            "token": "ghp_super_secret_token_12345",
            "repo": "octocat/algo-repo",
            "branch": "main",
            "user_login": "octocat",
            "user_avatar": "https://github.com/images/error/octocat_happy.gif",
            "user_name": "The Octocat",
        })
        status = get_current_github_status()
        self.assertTrue(status["configured"])
        self.assertTrue(status["connected"])
        self.assertEqual(status["repository"], "octocat/algo-repo")
        self.assertEqual(status["user"]["login"], "octocat")
        self.assertNotIn("token", status)
        self.assertNotIn("ghp_super_secret_token_12345", json.dumps(status))


class TestGitHubServiceMocked(unittest.IsolatedAsyncioTestCase):
    """Test GitHub API interactions using mocked HTTP responses."""

    def setUp(self):
        clear_github_config()

    def tearDown(self):
        clear_github_config()

    async def test_verify_token_valid(self):
        def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.url.path, "/user")
            self.assertIn("Bearer valid_token_123", request.headers.get("authorization", ""))
            return httpx.Response(
                200,
                json={"login": "testdev", "name": "Test Developer", "avatar_url": "https://avatar.url"},
                headers={"x-oauth-scopes": "repo, read:user"},
            )

        with patch("httpx.AsyncClient", return_value=httpx.AsyncClient(transport=httpx.MockTransport(handler))):
            res = await verify_token("valid_token_123")
            self.assertTrue(res["valid"])
            self.assertEqual(res["login"], "testdev")
            self.assertIn("repo", res["scopes"])

    async def test_verify_token_invalid_401(self):
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(401, json={"message": "Bad credentials"})

        with patch("httpx.AsyncClient", return_value=httpx.AsyncClient(transport=httpx.MockTransport(handler))):
            res = await verify_token("invalid_token")
            self.assertFalse(res["valid"])
            self.assertIn("Invalid or expired", res["error"])

    async def test_verify_repo_access(self):
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/repos/octocat/algorithms":
                return httpx.Response(
                    200,
                    json={
                        "full_name": "octocat/algorithms",
                        "default_branch": "main",
                        "private": True,
                        "permissions": {"push": True, "admin": True},
                    },
                )
            elif request.url.path == "/repos/octocat/algorithms/branches/main":
                return httpx.Response(200, json={"name": "main"})
            return httpx.Response(404)

        with patch("httpx.AsyncClient", return_value=httpx.AsyncClient(transport=httpx.MockTransport(handler))):
            res = await verify_repo_access("token", "octocat/algorithms", "main")
            self.assertTrue(res["valid"])
            self.assertEqual(res["repo"], "octocat/algorithms")
            self.assertTrue(res["branch_exists"])

    async def test_verify_repo_access_404(self):
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(404, json={"message": "Not Found"})

        with patch("httpx.AsyncClient", return_value=httpx.AsyncClient(transport=httpx.MockTransport(handler))):
            res = await verify_repo_access("token", "nonexistent/repo", "main")
            self.assertFalse(res["valid"])
            self.assertIn("not found", res["error"].lower())

    async def test_sync_validated_run_creates_files(self):
        # Setup validated run in store
        run = {
            "id": "test-sync-run-001",
            "status": "validated",
            "validation_status": "passed",
            "problem": {
                "id": "two-sum",
                "title": "Two Sum",
                "difficulty": "Easy",
                "topics": ["Array", "Hash Table"],
            },
            "validation_result": {
                "status": "passed",
                "languages": {
                    "python": {"status": "passed", "tests_passed": 3, "tests_total": 3, "duration_ms": 120},
                    "java": {"status": "passed", "tests_passed": 3, "tests_total": 3, "duration_ms": 800},
                },
            },
            "solutions": {
                "python": {
                    "code": "class Solution:\n    def twoSum(self, nums, target):\n        return [0, 1]",
                    "approach": "Hash Table",
                    "time_complexity": "O(n)",
                    "space_complexity": "O(n)",
                },
                "java": {
                    "code": "class Solution {\n    public int[] twoSum(int[] nums, int target) {\n        return new int[]{0, 1};\n    }\n}",
                    "approach": "Hash Table",
                    "time_complexity": "O(n)",
                    "space_complexity": "O(n)",
                },
            },
        }
        save_run(run)
        save_github_config({
            "token": "valid_token",
            "repo": "octocat/practice",
            "branch": "main",
        })

        recorded_puts = []

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET" and "/contents/" in request.url.path:
                # File not found initially -> 404
                return httpx.Response(404, json={"message": "Not Found"})
            elif request.method == "PUT" and "/contents/" in request.url.path:
                body = json.loads(request.content)
                recorded_puts.append({"path": request.url.path, "body": body})
                return httpx.Response(
                    201,
                    json={
                        "content": {"path": request.url.path, "sha": "file_sha_123"},
                        "commit": {"sha": "commit_sha_abc789"},
                    },
                )
            return httpx.Response(404)

        with patch("httpx.AsyncClient", return_value=httpx.AsyncClient(transport=httpx.MockTransport(handler))):
            res = await sync_run_to_github("test-sync-run-001")
            self.assertEqual(res["status"], "synced")
            self.assertEqual(res["commit_sha"], "commit_sha_abc789")
            self.assertEqual(len(res["files"]), 3)  # Python, Java, and README.md

            # Verify files were created with correct path structure
            paths = [p["path"] for p in recorded_puts]
            self.assertTrue(any("solutions/two-sum/python/solution.py" in p for p in paths))
            self.assertTrue(any("solutions/two-sum/java/Solution.java" in p for p in paths))
            self.assertTrue(any("solutions/two-sum/README.md" in p for p in paths))

            # Verify run in store was updated with synced status
            updated_run = get_run("test-sync-run-001")
            self.assertEqual(updated_run["github_status"], "synced")
            self.assertEqual(updated_run["github_result"]["commit_sha"], "commit_sha_abc789")

    async def test_unchanged_content_skips_commit(self):
        run = {
            "id": "test-sync-run-unchanged",
            "status": "validated",
            "validation_status": "passed",
            "problem": {"id": "binary-search", "title": "Binary Search", "difficulty": "Easy", "topics": ["Array"]},
            "validation_result": {
                "status": "passed",
                "languages": {"python": {"status": "passed", "tests_passed": 3, "tests_total": 3}},
            },
            "solutions": {
                "python": {"code": "class Solution:\n    def search(self, nums, target): return 0"},
            },
        }
        save_run(run)
        save_github_config({"token": "valid_token", "repo": "octocat/algo", "branch": "main"})

        put_called = []

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET" and "/contents/" in request.url.path:
                # Return remote content matching what the service will format
                from app.github_service import _format_solution_text, _format_readme_text
                if "solution.py" in request.url.path:
                    text = _format_solution_text(run["problem"], "python", run["solutions"]["python"])
                else:
                    text = _format_readme_text(run)
                b64 = base64.b64encode(text.encode("utf-8")).decode("ascii")
                return httpx.Response(200, json={"sha": "existing_sha", "content": b64})
            elif request.method == "PUT":
                put_called.append(request.url.path)
                return httpx.Response(200, json={"commit": {"sha": "new_sha"}, "content": {"sha": "new_sha"}})
            return httpx.Response(404)

        with patch("httpx.AsyncClient", return_value=httpx.AsyncClient(transport=httpx.MockTransport(handler))):
            res = await sync_run_to_github("test-sync-run-unchanged")
            self.assertEqual(res["status"], "synced")
            self.assertEqual(len(put_called), 0, "Redundant PUT commit was called for unchanged content!")
            for f in res["files"]:
                self.assertEqual(f["status"], "unchanged")

    async def test_unvalidated_run_is_rejected_from_sync(self):
        run = {
            "id": "test-unvalidated-run",
            "status": "failed",
            "validation_status": "failed",
            "problem": {"id": "two-sum", "title": "Two Sum", "difficulty": "Easy"},
            "validation_result": {"status": "failed", "languages": {}},
            "solutions": {"python": {"code": "broken"}},
        }
        save_run(run)
        save_github_config({"token": "valid_token", "repo": "octocat/algo"})

        res = await sync_run_to_github("test-unvalidated-run")
        self.assertEqual(res["status"], "skipped")
        self.assertIn("Only passed solutions are eligible", res["reason"])

    async def test_sync_handles_expired_oauth_token_gracefully(self):
        run = {
            "id": "test-sync-expired-token",
            "status": "validated",
            "validation_status": "passed",
            "problem": {"id": "two-sum", "title": "Two Sum", "difficulty": "Easy", "topics": ["Array"]},
            "validation_result": {
                "status": "passed",
                "languages": {"python": {"status": "passed", "tests_passed": 3, "tests_total": 3}},
            },
            "solutions": {"python": {"code": "class Solution: pass"}},
        }
        save_run(run)
        save_github_config({"token": "expired_oauth_token", "repo": "octocat/algo", "branch": "main"})

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(404)
            return httpx.Response(401, json={"message": "Bad credentials"})

        with patch("httpx.AsyncClient", return_value=httpx.AsyncClient(transport=httpx.MockTransport(handler))):
            res = await sync_run_to_github("test-sync-expired-token")
            self.assertEqual(res["status"], "failed")
            self.assertTrue(any("expired or revoked" in f.get("detail", "").lower() for f in res["files"]))

    async def test_sync_handles_permission_denied_gracefully(self):
        run = {
            "id": "test-sync-forbidden-repo",
            "status": "validated",
            "validation_status": "passed",
            "problem": {"id": "two-sum", "title": "Two Sum", "difficulty": "Easy", "topics": ["Array"]},
            "validation_result": {
                "status": "passed",
                "languages": {"python": {"status": "passed", "tests_passed": 3, "tests_total": 3}},
            },
            "solutions": {"python": {"code": "class Solution: pass"}},
        }
        save_run(run)
        save_github_config({"token": "read_only_token", "repo": "octocat/algo", "branch": "main"})

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(404)
            return httpx.Response(403, json={"message": "Resource not accessible by integration"})

        with patch("httpx.AsyncClient", return_value=httpx.AsyncClient(transport=httpx.MockTransport(handler))):
            res = await sync_run_to_github("test-sync-forbidden-repo")
            self.assertEqual(res["status"], "failed")
            self.assertTrue(any("permission denied" in f.get("detail", "").lower() for f in res["files"]))


class TestGitHubApiEndpoints(unittest.TestCase):
    """Test FastAPI endpoints for GitHub integration."""

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def setUp(self):
        clear_github_config()

    def tearDown(self):
        clear_github_config()

    def test_status_disconnected_by_default(self):
        resp = self.client.get("/api/github/status")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("configured", data)
        self.assertIn("connected", data)
        self.assertIn("repository", data)

    def test_connect_and_disconnect_flow(self):
        mock_user = {
            "valid": True,
            "login": "testuser",
            "name": "Test User",
            "avatar_url": "https://img.url",
            "scopes": ["repo"],
        }
        mock_repo = {
            "valid": True,
            "repo": "testuser/leetcode",
            "default_branch": "main",
            "target_branch": "main",
            "branch_exists": True,
            "can_push": True,
        }

        with patch("app.main.verify_token", return_value=mock_user), patch("app.main.verify_repo_access", return_value=mock_repo):
            connect_payload = {
                "token": "ghp_valid_test_token_999",
                "repository": "testuser/leetcode",
                "branch": "main",
                "auto_sync": True,
            }
            conn_resp = self.client.post("/api/github/connect", json=connect_payload)
            self.assertEqual(conn_resp.status_code, 200, f"Connect failed: {conn_resp.text}")
            conn_data = conn_resp.json()
            self.assertTrue(conn_data["connected"])
            self.assertEqual(conn_data["user"]["login"], "testuser")
            self.assertEqual(conn_data["repository"], "testuser/leetcode")
            self.assertNotIn("ghp_valid_test_token_999", conn_resp.text)

            # Test disconnect
            disc_resp = self.client.post("/api/github/disconnect")
            self.assertEqual(disc_resp.status_code, 200)

            # Verify status is now disconnected
            status_resp = self.client.get("/api/github/status")
            self.assertFalse(status_resp.json()["connected"])

    def test_sync_endpoint_rejects_unknown_run(self):
        resp = self.client.post("/api/runs/nonexistent-run-999/sync")
        self.assertEqual(resp.status_code, 404)

    def test_sync_history_endpoint(self):
        resp = self.client.get("/api/github/sync-history")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("items", resp.json())


if __name__ == "__main__":
    unittest.main()

"""Stage 12.1 Audit Suite: Approval Workflow Security and Idempotency.

Verifies:
1. "Approve Only" (submit=False, sync=False) marks run approved without submitting or syncing.
2. "Approve & Submit" requires explicit submit=True confirmation.
3. "Reject" marks run rejected and blocks future submissions.
4. Unvalidated, partially generated, failed, and unsupported runs cannot be approved (HTTP 400).
5. Repeated approval requests are strictly idempotent (no duplicate commits or submissions).
6. Failed LeetCode submission can be retried without regenerating code.
7. Failed GitHub sync can be retried independently without regenerating code.
8. Rejected run cannot be approved unless explicitly forced.
"""
import unittest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.main import app
from app.store import get_run, save_run, update_run


class TestStage121ApprovalSecurity(unittest.TestCase):
    """Test approval workflow authorization, security gates, and idempotency."""

    def setUp(self):
        self.client = TestClient(app)
        self.now_iso = datetime.now(timezone.utc).isoformat()

    def test_01_approve_only_does_not_submit_or_sync(self):
        """'Approve Only' (submit=False, sync=False) updates status but executes zero external actions."""
        run = {
            "id": "audit-approve-only-001",
            "trigger": "scheduled",
            "problem": {"id": "two-sum", "title": "Two Sum"},
            "status": "pending_review",
            "step": "awaiting_approval",
            "validation_status": "passed",
            "validation_result": {"status": "passed", "languages": {"python": {"status": "passed", "tests_passed": 3, "tests_total": 3}}},
            "solutions": {"python": {"code": "class Solution:\n    def twoSum(self, nums, target):\n        return [0, 1]"}},
            "review_status": "pending",
            "submission_status": "not_submitted",
            "github_status": "not_attempted",
            "created_at": self.now_iso,
        }
        save_run(run)

        with patch("app.main.submit_run_to_leetcode", new_callable=AsyncMock) as mock_sub, \
             patch("app.main.sync_run_to_github", new_callable=AsyncMock) as mock_sync:
            resp = self.client.post("/api/runs/audit-approve-only-001/approve", json={"submit": False, "sync": False})
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertEqual(data["status"], "approved")
            self.assertIsNone(data["submission"])
            self.assertIsNone(data["sync"])

            mock_sub.assert_not_called()
            mock_sync.assert_not_called()

        updated = get_run("audit-approve-only-001")
        self.assertEqual(updated["status"], "approved")
        self.assertEqual(updated["review_status"], "approved")
        self.assertEqual(updated["submission_status"], "not_submitted")
        self.assertEqual(updated["github_status"], "not_attempted")

    def test_02_approve_and_submit_requires_explicit_confirmation(self):
        """'Approve & Submit' requires explicit submit=True in the payload."""
        run = {
            "id": "audit-approve-submit-002",
            "trigger": "manual",
            "problem": {"id": "two-sum", "title": "Two Sum"},
            "status": "pending_review",
            "step": "awaiting_approval",
            "validation_status": "passed",
            "validation_result": {"status": "passed", "languages": {"python": {"status": "passed", "tests_passed": 3, "tests_total": 3}}},
            "solutions": {"python": {"code": "class Solution:\n    def twoSum(self, nums, target):\n        return [0, 1]"}},
            "review_status": "pending",
            "created_at": self.now_iso,
        }
        save_run(run)

        with patch("app.main.submit_run_to_leetcode", new_callable=AsyncMock) as mock_sub:
            mock_sub.return_value = {"status": "submitted", "verdict": "accepted", "id": "sub-123"}
            resp = self.client.post("/api/runs/audit-approve-submit-002/approve", json={"submit": True, "sync": False, "wait": True})
            self.assertEqual(resp.status_code, 200)
            mock_sub.assert_called_once()
            self.assertEqual(resp.json()["submission"]["verdict"], "accepted")

    def test_03_reject_blocks_future_submissions(self):
        """Rejecting a run sets review_status='rejected' and rejects subsequent submission attempts."""
        run = {
            "id": "audit-reject-block-003",
            "trigger": "manual",
            "problem": {"id": "two-sum", "title": "Two Sum"},
            "status": "pending_review",
            "step": "awaiting_approval",
            "validation_status": "passed",
            "solutions": {"python": {"code": "def twoSum(): pass"}},
            "review_status": "pending",
            "created_at": self.now_iso,
        }
        save_run(run)

        # Reject the run
        reject_resp = self.client.post("/api/runs/audit-reject-block-003/reject", json={"reason": "Incorrect complexity"})
        self.assertEqual(reject_resp.status_code, 200)
        self.assertEqual(reject_resp.json()["status"], "rejected")

        # Now attempt to submit via /submit endpoint
        sub_resp = self.client.post("/api/runs/audit-reject-block-003/submit")
        self.assertEqual(sub_resp.status_code, 400)
        self.assertIn("rejected", sub_resp.json()["detail"].lower())

    def test_04_unvalidated_or_failed_runs_cannot_be_approved(self):
        """Runs in status failed, partial, unsupported, or unvalidated return HTTP 400 upon approval."""
        invalid_runs = [
            {"id": "inv-val-failed", "validation_status": "failed", "status": "failed"},
            {"id": "inv-val-partial", "validation_status": "partial", "status": "partial"},
            {"id": "inv-val-notrun", "validation_status": "not_run", "status": "running"},
            {"id": "inv-val-unsupported", "validation_status": "unsupported", "status": "unsupported"},
        ]

        for r in invalid_runs:
            r.update({
                "problem": {"id": "two-sum"},
                "review_status": "pending",
                "created_at": self.now_iso,
            })
            save_run(r)

            resp = self.client.post(f"/api/runs/{r['id']}/approve", json={"submit": False, "sync": False})
            self.assertEqual(resp.status_code, 400, f"Expected 400 for run {r['id']}")
            self.assertIn("only docker-validated solutions can be approved", resp.json()["detail"].lower())

    def test_05_approval_idempotency_no_duplicate_actions(self):
        """Repeated approval requests do not duplicate GitHub commits or LeetCode submissions."""
        run = {
            "id": "audit-idempotent-005",
            "trigger": "scheduled",
            "problem": {"id": "two-sum", "title": "Two Sum"},
            "status": "pending_review",
            "step": "awaiting_approval",
            "validation_status": "passed",
            "validation_result": {"status": "passed", "languages": {"python": {"status": "passed"}}},
            "solutions": {"python": {"code": "class Solution: pass"}},
            "review_status": "pending",
            "submission_status": "accepted",
            "submission_result": {"verdict": "accepted", "id": "existing-sub-999"},
            "github_status": "synced",
            "github_result": {"status": "synced", "commit_sha": "abc123sha"},
            "created_at": self.now_iso,
        }
        save_run(run)

        # Call approve with submit=True and sync=True
        with patch("app.main.submit_run_to_leetcode", new_callable=AsyncMock) as mock_sub, \
             patch("app.main.sync_run_to_github", new_callable=AsyncMock) as mock_sync:
            resp = self.client.post("/api/runs/audit-idempotent-005/approve", json={"submit": True, "sync": True})
            self.assertEqual(resp.status_code, 200)

            # Neither external service should have been called because run was already submitted & synced!
            mock_sub.assert_not_called()
            mock_sync.assert_not_called()

            # Returns existing results
            self.assertEqual(resp.json()["submission"]["verdict"], "accepted")
            self.assertEqual(resp.json()["sync"]["status"], "synced")

    def test_06_failed_submission_can_be_retried_without_regeneration(self):
        """A run with submission_status='failed' can be retried directly via /submit without regenerating solutions."""
        run = {
            "id": "audit-retry-sub-006",
            "trigger": "manual",
            "problem": {"id": "two-sum", "title": "Two Sum"},
            "status": "approved",
            "review_status": "approved",
            "validation_status": "passed",
            "validation_result": {"status": "passed", "languages": {"python": {"status": "passed"}}},
            "solutions": {"python": {"code": "class Solution: def twoSum(self, nums, target): return [0, 1]"}},
            "submission_status": "failed",
            "submission_error": "Connection reset by peer",
            "created_at": self.now_iso,
        }
        save_run(run)

        # Retrying via /submit should invoke submit_run_to_leetcode
        with patch("app.main.submit_run_to_leetcode", new_callable=AsyncMock) as mock_sub:
            mock_sub.return_value = {"status": "submitted", "verdict": "accepted", "id": "sub-new-456"}
            resp = self.client.post("/api/runs/audit-retry-sub-006/submit")
            self.assertEqual(resp.status_code, 200)
            mock_sub.assert_called_once()
            self.assertEqual(resp.json()["verdict"], "accepted")

    def test_07_failed_github_sync_can_be_retried_independently(self):
        """A run with github_status='failed' can be retried directly via /sync."""
        run = {
            "id": "audit-retry-sync-007",
            "trigger": "manual",
            "problem": {"id": "two-sum", "title": "Two Sum"},
            "status": "approved",
            "review_status": "approved",
            "validation_status": "passed",
            "validation_result": {"status": "passed", "languages": {"python": {"status": "passed"}}},
            "solutions": {"python": {"code": "class Solution: def twoSum(self, nums, target): return [0, 1]"}},
            "github_status": "failed",
            "github_error": "GitHub timeout",
            "created_at": self.now_iso,
        }
        save_run(run)

        with patch("app.main.sync_run_to_github", new_callable=AsyncMock) as mock_sync:
            mock_sync.return_value = {"status": "synced", "commit_sha": "retry-sha-789"}
            resp = self.client.post("/api/runs/audit-retry-sync-007/sync")
            self.assertEqual(resp.status_code, 200)
            mock_sync.assert_called_once()
            self.assertEqual(resp.json()["commit_sha"], "retry-sha-789")

    def test_08_rejected_run_cannot_be_approved_without_force(self):
        """A rejected run cannot be approved unless explicit force=True is provided."""
        run = {
            "id": "audit-reject-force-008",
            "trigger": "manual",
            "problem": {"id": "two-sum", "title": "Two Sum"},
            "status": "rejected",
            "review_status": "rejected",
            "validation_status": "passed",
            "solutions": {"python": {"code": "class Solution: pass"}},
            "created_at": self.now_iso,
        }
        save_run(run)

        # Standard approve fails
        resp = self.client.post("/api/runs/audit-reject-force-008/approve")
        self.assertEqual(resp.status_code, 400)
        self.assertIn("rejected", resp.json()["detail"].lower())


if __name__ == "__main__":
    unittest.main()

import unittest
from datetime import datetime, timezone
from fastapi.testclient import TestClient

from app.main import app
from app.compatibility import (
    get_problem_compatibility_matrix,
    get_empirical_compatibility,
    is_empirically_verified,
    VERIFIED_COMPATIBILITY_AUDIT,
)
from app.store import save_run, get_run
from app.adaptive_selector import score_problem, select_adaptive_problem


class TestStage12AgentReview(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_01_pending_review_status_on_passed_run(self):
        """Verify that a newly created validated run defaults to review_status: pending and status: pending_review."""
        test_run_id = "test-run-pending-review"
        run_data = {
            "id": test_run_id,
            "status": "pending_review",
            "review_status": "pending",
            "validation_status": "passed",
            "generation_status": "generated",
            "problem": {"id": "two-sum", "title": "Two Sum", "difficulty": "Easy"},
            "solutions": {
                "python": {"code": "def twoSum(nums, target): return [0, 1]"}
            },
            "validation_result": {
                "status": "passed",
                "languages": {
                    "python": {"status": "passed", "tests_passed": 3, "tests_total": 3}
                }
            },
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        save_run(run_data)

        retrieved = get_run(test_run_id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.get("status"), "pending_review")
        self.assertEqual(retrieved.get("review_status"), "pending")

    def test_02_approve_run_endpoint(self):
        """Verify POST /api/runs/{run_id}/approve transitions run to approved status."""
        test_run_id = "test-run-to-approve"
        save_run({
            "id": test_run_id,
            "status": "pending_review",
            "review_status": "pending",
            "validation_status": "passed",
            "problem": {"id": "two-sum"},
            "created_at": datetime.now(timezone.utc).isoformat(),
        })

        resp = self.client.post(f"/api/runs/{test_run_id}/approve", json={"submit": False, "sync": False})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "approved")

        updated = get_run(test_run_id)
        self.assertEqual(updated.get("status"), "approved")
        self.assertEqual(updated.get("review_status"), "approved")
        self.assertIsNotNone(updated.get("reviewed_at"))

    def test_03_approve_failed_run_rejected(self):
        """Verify that attempting to approve an unvalidated or failed run returns 400 Bad Request."""
        test_run_id = "test-run-failed-not-approvable"
        save_run({
            "id": test_run_id,
            "status": "failed",
            "review_status": "pending",
            "validation_status": "failed",
            "problem": {"id": "two-sum"},
            "created_at": datetime.now(timezone.utc).isoformat(),
        })

        resp = self.client.post(f"/api/runs/{test_run_id}/approve", json={})
        self.assertEqual(resp.status_code, 400)
        self.assertIn("Only Docker-validated solutions can be approved", resp.json()["detail"])

    def test_04_reject_run_endpoint(self):
        """Verify POST /api/runs/{run_id}/reject transitions run to rejected status with reason."""
        test_run_id = "test-run-to-reject"
        save_run({
            "id": test_run_id,
            "status": "pending_review",
            "review_status": "pending",
            "validation_status": "passed",
            "problem": {"id": "two-sum"},
            "created_at": datetime.now(timezone.utc).isoformat(),
        })

        resp = self.client.post(f"/api/runs/{test_run_id}/reject", json={"reason": "Inefficient algorithm O(N^2)"})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "rejected")
        self.assertEqual(data["reason"], "Inefficient algorithm O(N^2)")

        updated = get_run(test_run_id)
        self.assertEqual(updated.get("status"), "rejected")
        self.assertEqual(updated.get("review_status"), "rejected")
        self.assertEqual(updated.get("rejection_reason"), "Inefficient algorithm O(N^2)")

    def test_05_submission_gating_unapproved_run(self):
        """Verify that attempting to submit an unapproved (pending) run to LeetCode fails with 400."""
        test_run_id = "test-run-unapproved-submit"
        save_run({
            "id": test_run_id,
            "status": "pending_review",
            "review_status": "pending",
            "validation_status": "passed",
            "problem": {"id": "two-sum"},
            "solutions": {"python": {"code": "def twoSum(): pass"}},
            "validation_result": {"status": "passed", "languages": {"python": {"status": "passed"}}},
            "created_at": datetime.now(timezone.utc).isoformat(),
        })

        # Submit without approve=True
        resp = self.client.post(f"/api/runs/{test_run_id}/submit", json={"approve": False, "force": False})
        self.assertEqual(resp.status_code, 400)
        self.assertIn("Explicit user approval required", resp.json()["detail"])

    def test_06_submission_gating_rejected_run(self):
        """Verify that attempting to submit a rejected run to LeetCode returns 400."""
        test_run_id = "test-run-rejected-submit"
        save_run({
            "id": test_run_id,
            "status": "rejected",
            "review_status": "rejected",
            "validation_status": "passed",
            "problem": {"id": "two-sum"},
            "created_at": datetime.now(timezone.utc).isoformat(),
        })

        resp = self.client.post(f"/api/runs/{test_run_id}/submit", json={"approve": True})
        self.assertEqual(resp.status_code, 400)
        self.assertIn("Cannot submit a rejected run", resp.json()["detail"])

    def test_07_empirical_compatibility_endpoints(self):
        """Verify GET /api/compatibility and GET /api/compatibility/{problem_id}."""
        # Problem specific compatibility
        resp = self.client.get("/api/compatibility/two-sum")
        self.assertEqual(resp.status_code, 200)
        matrix = resp.json()
        self.assertEqual(matrix["problem_id"], "two-sum")
        self.assertIn("languages", matrix)
        self.assertTrue(matrix["languages"]["python"]["verified"])
        self.assertEqual(matrix["languages"]["python"]["status"], "verified")

        # Global audit compatibility
        resp_all = self.client.get("/api/compatibility")
        self.assertEqual(resp_all.status_code, 200)
        audit_data = resp_all.json()
        self.assertEqual(audit_data["verified_counts"]["python"], 42)
        self.assertEqual(audit_data["verified_counts"]["java"], 24)
        self.assertEqual(audit_data["verified_counts"]["cpp"], 25)
        self.assertEqual(audit_data["verified_counts"]["typescript"], 26)

    def test_08_adaptive_selector_empirical_awareness(self):
        """Verify that adaptive selection penalizes unverified problem/language pairs and attaches warnings."""
        # In Python, two-sum is verified
        self.assertTrue(is_empirically_verified("two-sum", "python"))
        compat = get_empirical_compatibility("two-sum", "python")
        self.assertEqual(compat["status"], "verified")
        self.assertIsNone(compat["warning"])

        # In Java, 'n-queens' (or other complex problem not in Java 24) is unverified in Stage 11.1 audit
        # e.g., 'number-of-provinces' is not in _EMPIRICAL_VERIFIED_JAVA
        self.assertFalse(is_empirically_verified("number-of-provinces", "java"))
        compat_unverified = get_empirical_compatibility("number-of-provinces", "java")
        self.assertEqual(compat_unverified["status"], "unverified_adapter_only")
        self.assertIsNotNone(compat_unverified["warning"])
        self.assertIn("NOT empirically verified", compat_unverified["warning"])

        # Verify scoring bonus vs penalty
        problem_provinces = {"id": "number-of-provinces", "difficulty": "Medium", "topics": ["Graph"]}
        problem_two_sum = {"id": "two-sum", "difficulty": "Easy", "topics": ["Array"]}

        # For Java, two_sum gets +15 bonus (verified), number-of-provinces gets -40 penalty (unverified)
        now = datetime.now(timezone.utc)
        scored_verified = score_problem(problem_two_sum, [], {}, {}, {"selection_mode": "balanced"}, now, language="java")
        scored_unverified = score_problem(problem_provinces, [], {}, {}, {"selection_mode": "balanced"}, now, language="java")
        self.assertEqual(scored_verified["factors"]["compatibility"], 15.0)
        self.assertEqual(scored_unverified["factors"]["compatibility"], -40.0)
        self.assertTrue(scored_verified["is_empirically_verified"])
        self.assertFalse(scored_unverified["is_empirically_verified"])
        self.assertGreater(scored_verified["final_score"], scored_unverified["final_score"])


if __name__ == "__main__":
    unittest.main()

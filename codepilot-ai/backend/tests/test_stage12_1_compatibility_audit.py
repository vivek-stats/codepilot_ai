"""Stage 12.1 Audit Suite: Empirical Compatibility Enforcement.

Verifies:
1. Exact verified catalog counts: Python: 42/42, Java: 24/42, C++: 25/42, TypeScript: 26/42.
2. Adapter code existence NEVER implies empirical verification: unverified pairs generate warnings.
3. Adaptive selector applies +15 bonus for verified combinations and -40 penalty for unverified combinations.
4. Dynamic registration of newly verified combinations via register_empirical_verification.
5. REST API endpoints /api/compatibility and /api/compatibility/{problem_id}.
"""
import unittest
from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.main import app
from app.catalog import get_catalog, get_problem
from app.compatibility import (
    VERIFIED_COMPATIBILITY_AUDIT,
    get_compatibility_warning,
    get_problem_compatibility_matrix,
    is_empirically_verified,
    register_empirical_verification,
)
from app.adaptive_selector import score_problem


class TestStage121CompatibilityAudit(unittest.TestCase):
    """Test empirical cross-language compatibility guarantees and scoring logic."""

    def setUp(self):
        self.client = TestClient(app)

    def test_01_verified_catalog_counts(self):
        """Verify baseline empirical benchmark numbers across all 4 languages."""
        catalog = get_catalog()
        self.assertEqual(len(catalog), 42)

        py_count = len(VERIFIED_COMPATIBILITY_AUDIT["python"])
        java_count = len(VERIFIED_COMPATIBILITY_AUDIT["java"])
        cpp_count = len(VERIFIED_COMPATIBILITY_AUDIT["cpp"])
        ts_count = len(VERIFIED_COMPATIBILITY_AUDIT["typescript"])

        self.assertEqual(py_count, 42, f"Expected 42 Python verified, got {py_count}")
        self.assertEqual(java_count, 24, f"Expected 24 Java verified, got {java_count}")
        self.assertEqual(cpp_count, 25, f"Expected 25 C++ verified, got {cpp_count}")
        self.assertEqual(ts_count, 26, f"Expected 26 TypeScript verified, got {ts_count}")

    def test_02_adapter_presence_does_not_imply_verification(self):
        """Adapter presence alone must not mark an unverified problem/language combination as verified."""
        # 'course-schedule' is verified in Python, but unverified for Java and TypeScript
        self.assertFalse(is_empirically_verified("course-schedule", "java"))
        self.assertFalse(is_empirically_verified("course-schedule", "typescript"))

        # Verify warning is generated
        warning_java = get_compatibility_warning("course-schedule", "java")
        self.assertIsNotNone(warning_java)
        self.assertIn("not empirically verified", warning_java.lower())

        warning_ts = get_compatibility_warning("course-schedule", "typescript")
        self.assertIsNotNone(warning_ts)
        self.assertIn("not empirically verified", warning_ts.lower())

        # Verify matrix lookup explicitly flags it
        matrix = get_problem_compatibility_matrix("course-schedule")
        self.assertEqual(matrix["python"]["status"], "verified")
        self.assertEqual(matrix["java"]["status"], "unverified_adapter_only")
        self.assertEqual(matrix["typescript"]["status"], "unverified_adapter_only")

    def test_03_adaptive_selector_weights_verified_bonus_and_unverified_penalty(self):
        """Adaptive selector awards +15 bonus to verified pairs and penalizes unverified pairs with -40."""
        now = datetime.now(timezone.utc)
        prob = get_problem("two-sum")  # Verified in all 4 languages
        prefs = {"target_difficulty": "adaptive", "selection_mode": "balanced"}

        # Python (verified baseline)
        py_score = score_problem(prob, [], {}, {}, prefs, now, language="python")
        # Java (two-sum is verified in Java: should have +15 bonus)
        java_score = score_problem(prob, [], {}, {}, prefs, now, language="java")

        self.assertTrue(any("empirically verified" in r.lower() for r in java_score["reasons"]))
        self.assertEqual(java_score["factors"]["compatibility"], 15.0)

        # 'course-schedule' with TypeScript (unverified: should receive -40 penalty)
        cs_prob = get_problem("course-schedule")
        cs_ts_score = score_problem(cs_prob, [], {}, {}, prefs, now, language="typescript")

        self.assertTrue(any("compatibility warning" in r.lower() for r in cs_ts_score["reasons"]))
        self.assertEqual(cs_ts_score["factors"]["compatibility"], -40.0)

    def test_04_dynamic_registration_of_verified_combination(self):
        """New Docker empirical verification can be dynamically registered."""
        test_pid = "test-custom-struct-problem"
        self.assertFalse(is_empirically_verified(test_pid, "java"))

        register_empirical_verification(test_pid, "java")
        self.assertTrue(is_empirically_verified(test_pid, "java"))

        # Clean up
        VERIFIED_COMPATIBILITY_AUDIT["java"].discard(test_pid)

    def test_05_compatibility_api_endpoints(self):
        """REST endpoints /api/compatibility and /api/compatibility/{problem_id} return accurate data."""
        # 1. Summary endpoint
        resp_all = self.client.get("/api/compatibility")
        self.assertEqual(resp_all.status_code, 200)
        data = resp_all.json()
        self.assertEqual(data["catalog_size"], 42)
        self.assertEqual(data["verified_counts"]["python"], 42)
        self.assertEqual(data["verified_counts"]["java"], 24)
        self.assertEqual(data["verified_counts"]["cpp"], 25)
        self.assertEqual(data["verified_counts"]["typescript"], 26)

        # 2. Problem matrix endpoint
        resp_prob = self.client.get("/api/compatibility/two-sum")
        self.assertEqual(resp_prob.status_code, 200)
        prob_data = resp_prob.json()
        self.assertEqual(prob_data["problem_id"], "two-sum")
        self.assertTrue(prob_data["languages"]["python"]["verified"])
        self.assertTrue(prob_data["languages"]["java"]["verified"])
        self.assertTrue(prob_data["languages"]["cpp"]["verified"])
        self.assertTrue(prob_data["languages"]["typescript"]["verified"])


if __name__ == "__main__":
    unittest.main()

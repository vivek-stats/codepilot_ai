"""Unit tests for Stage 11 Failure Classification and Self-Repair."""
import unittest
from app.repair import (
    FailureClassification,
    classify_failure,
    can_attempt_repair,
    extract_diagnostic_details,
    build_repair_prompt,
)


class TestStage11Repair(unittest.TestCase):
    def test_classify_passed(self):
        val_res = {"status": "passed", "tests_passed": 5, "tests_total": 5, "output": "PASS"}
        self.assertEqual(classify_failure(val_res), FailureClassification.PASSED)
        self.assertFalse(can_attempt_repair(FailureClassification.PASSED))

    def test_classify_timeout(self):
        val_res = {"status": "timeout", "timed_out": True, "output": "Execution timed out"}
        self.assertEqual(classify_failure(val_res), FailureClassification.TIMEOUT)
        self.assertTrue(can_attempt_repair(FailureClassification.TIMEOUT))

    def test_classify_compile_error(self):
        val_res = {"status": "compile_error", "compile_output": "Main.java:5: error: ';' expected", "output": ""}
        self.assertEqual(classify_failure(val_res), FailureClassification.COMPILATION_ERROR)
        self.assertTrue(can_attempt_repair(FailureClassification.COMPILATION_ERROR))

    def test_classify_runtime_error(self):
        val_res = {"status": "failed", "tests_passed": 0, "tests_total": 2, "output": "Traceback (most recent call last):\nNameError: name 'heapq' is not defined"}
        self.assertEqual(classify_failure(val_res), FailureClassification.RUNTIME_ERROR)
        self.assertTrue(can_attempt_repair(FailureClassification.RUNTIME_ERROR))

    def test_classify_wrong_answer(self):
        val_res = {"status": "failed", "tests_passed": 1, "tests_total": 3, "output": "TEST 1: PASS\nTEST 2: FAIL - expected [0, 1], got [1, 2]"}
        self.assertEqual(classify_failure(val_res), FailureClassification.WRONG_ANSWER)
        self.assertTrue(can_attempt_repair(FailureClassification.WRONG_ANSWER))

    def test_classify_extraction_failure(self):
        ext_res = {"success": False, "error": "Invalid JSON response"}
        self.assertEqual(classify_failure(None, ext_res), FailureClassification.MALFORMED_MODEL_OUTPUT)

    def test_diagnostic_extraction(self):
        prob = {
            "title": "Two Sum",
            "test_cases": [
                {"inputs": {"nums": [2, 7, 11, 15], "target": 9}, "expected": [0, 1]},
                {"inputs": {"nums": [3, 2, 4], "target": 6}, "expected": [1, 2]},
            ],
        }
        val_res = {
            "status": "failed",
            "output": "TEST 1: PASS\nTEST 2: FAIL - expected [1, 2], got [0, 1]\nAssertionError: Test 2 failed",
        }
        diag = extract_diagnostic_details(prob, val_res)
        self.assertEqual(diag["failed_test_index"], 2)
        self.assertEqual(diag["failing_input"], {"nums": [3, 2, 4], "target": 6})
        self.assertEqual(diag["expected_output"], [1, 2])
        self.assertIn("AssertionError", diag["error_summary"])

    def test_build_repair_prompt(self):
        prob = {"title": "Two Sum"}
        diag = {
            "error_summary": "AssertionError: expected [1, 2], got [0, 1]",
            "failed_test_index": 2,
            "failing_input": {"nums": [3, 2, 4], "target": 6},
            "expected_output": [1, 2],
        }
        prompt = build_repair_prompt(
            prob,
            "python",
            "class Solution:\n    pass",
            FailureClassification.WRONG_ANSWER,
            diag,
            "def twoSum(self, nums: List[int], target: int) -> List[int]:",
        )
        self.assertIn("wrong_answer", prompt)
        self.assertIn("Two Sum", prompt)
        self.assertIn("[3, 2, 4]", prompt)
        self.assertIn("twoSum", prompt)


if __name__ == "__main__":
    unittest.main()

"""Stage 11.1: Self-Repair and Failure Classification Audit Test Suite.

Verifies:
1. Deliberate controlled failure classification:
   - Wrong answer (algorithmic errors)
   - Compilation errors (syntax / compiler failures)
   - Runtime errors (exceptions, tracebacks)
   - Malformed model outputs (JSON decode errors, missing code)
2. Diagnostic feedback integrity and test case / oracle immutability.
3. Strict enforcement of max 2 repair attempts bound.
4. Preservation of original code, iteration history, and diagnostic logs.
5. Successful vs. unsuccessful repair demonstrations.
6. Enforcement of Docker sandbox security restrictions on repaired runs.
"""
from __future__ import annotations

import copy
import json
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from app.catalog import get_problem
from app.code_extractor import extract_solution_payload
from app.config import settings
from app.repair import (
    FailureClassification,
    build_repair_prompt,
    can_attempt_repair,
    classify_failure,
    execute_bounded_self_repair,
    extract_diagnostic_details,
)
from app.runner import _execute, validate_solutions


class TestStage11_1RepairAudit(unittest.IsolatedAsyncioTestCase):
    """Audit suite for CodePilot AI Stage 11.1 self-repair and diagnostics."""

    def setUp(self):
        self.problem = copy.deepcopy(get_problem("two-sum"))
        self.sig_hint = "def twoSum(self, nums: List[int], target: int) -> List[int]:"

    # =========================================================================
    # 1. CONTROLLED FAILURE CLASSIFICATION TESTS
    # =========================================================================

    def test_classify_wrong_answer(self):
        """Controlled test: Deliberate algorithmic error returns WRONG_ANSWER."""
        wrong_val_res = {
            "status": "failed",
            "tests_passed": 1,
            "tests_total": 3,
            "output": "TEST 1: PASS\nTEST 2: FAIL - expected [1, 2], got [0, 0]\nTEST 3: PASS",
            "stderr": "",
        }
        classification = classify_failure(wrong_val_res)
        self.assertEqual(classification, FailureClassification.WRONG_ANSWER)
        self.assertTrue(can_attempt_repair(classification))

    def test_classify_compilation_error_syntax(self):
        """Controlled test: Deliberate syntax error returns COMPILATION_ERROR."""
        syntax_err_res = {
            "status": "failed",
            "tests_passed": 0,
            "tests_total": 3,
            "output": "  File \"/work/solution.py\", line 4\n    def twoSum(self, nums target):\n                          ^\nSyntaxError: invalid syntax",
            "stderr": "",
        }
        classification = classify_failure(syntax_err_res)
        self.assertEqual(classification, FailureClassification.COMPILATION_ERROR)
        self.assertTrue(can_attempt_repair(classification))

    def test_classify_compilation_error_java_cpp(self):
        """Controlled test: Compiler error returns COMPILATION_ERROR."""
        compile_err_res = {
            "status": "compile_error",
            "compile_output": "Solution.java:7: error: cannot find symbol\n  symbol:   variable list\n  location: class Solution",
            "output": "",
            "stderr": "",
        }
        classification = classify_failure(compile_err_res)
        self.assertEqual(classification, FailureClassification.COMPILATION_ERROR)
        self.assertTrue(can_attempt_repair(classification))

    def test_classify_runtime_error_division_and_index(self):
        """Controlled test: Deliberate runtime exceptions return RUNTIME_ERROR."""
        zero_div_res = {
            "status": "failed",
            "tests_passed": 0,
            "tests_total": 3,
            "output": "Traceback (most recent call last):\n  File \"/work/solution.py\", line 5, in twoSum\nZeroDivisionError: division by zero",
            "stderr": "",
        }
        self.assertEqual(classify_failure(zero_div_res), FailureClassification.RUNTIME_ERROR)

        index_err_res = {
            "status": "runtime_error",
            "tests_passed": 0,
            "tests_total": 3,
            "output": "IndexError: list index out of range\nException in thread 'main'",
            "stderr": "",
        }
        self.assertEqual(classify_failure(index_err_res), FailureClassification.RUNTIME_ERROR)

    def test_classify_malformed_model_output(self):
        """Controlled test: Deliberate non-JSON / empty output returns MALFORMED_MODEL_OUTPUT."""
        ext_failed = {"success": False, "error": "Invalid JSON response: Expecting value: line 1 column 1 (char 0)"}
        classification = classify_failure(None, ext_failed)
        self.assertEqual(classification, FailureClassification.MALFORMED_MODEL_OUTPUT)
        self.assertTrue(can_attempt_repair(classification))

        ext_empty = {"success": False, "error": "Empty response from LLM"}
        self.assertEqual(classify_failure(None, ext_empty), FailureClassification.MALFORMED_MODEL_OUTPUT)

    # =========================================================================
    # 2. DIAGNOSTIC FEEDBACK & ORACLE IMMUTABILITY
    # =========================================================================

    def test_oracle_immutability_and_diagnostic_integrity(self):
        """Verify that diagnostics extract failing inputs without modifying test cases or expected values."""
        original_test_cases = copy.deepcopy(self.problem["test_cases"])
        val_res = {
            "status": "failed",
            "output": "TEST 1: PASS\nTEST 2: FAIL - expected [1, 2], got [0, 0]\nAssertionError: Output mismatch",
            "stderr": "",
        }

        diagnostics = extract_diagnostic_details(self.problem, val_res)

        # 1. Immutability check: problem test_cases must remain identical
        self.assertEqual(self.problem["test_cases"], original_test_cases)
        for original, current in zip(original_test_cases, self.problem["test_cases"]):
            self.assertEqual(original["expected"], current["expected"])
            self.assertEqual(original["inputs"], current["inputs"])

        # 2. Diagnostics contents check
        self.assertEqual(diagnostics["failed_test_index"], 2)
        self.assertEqual(diagnostics["expected_output"], [1, 2])
        self.assertEqual(diagnostics["failing_input"], {"nums": [3, 2, 4], "target": 6})
        self.assertIn("AssertionError", diagnostics["error_summary"])

        # 3. Prompt delivery check
        prompt = build_repair_prompt(
            self.problem,
            "python",
            "class Solution:\n    def twoSum(self, nums, target):\n        return [0, 0]",
            FailureClassification.WRONG_ANSWER,
            diagnostics,
            self.sig_hint,
        )
        self.assertIn("Failing Test Input: {'nums': [3, 2, 4], 'target': 6}", prompt)
        self.assertIn("Expected Output: [1, 2]", prompt)
        self.assertIn("Diagnostic Failure Type: wrong_answer", prompt)
        self.assertIn("return [0, 0]", prompt)

    # =========================================================================
    # 3. BOUNDED SELF-REPAIR: MAX 2 ATTEMPTS & HISTORY PRESERVATION
    # =========================================================================

    async def test_bounded_repair_enforces_max_two_attempts(self):
        """Controlled test: Persistent bug strictly terminates after exactly 2 attempts."""
        initial_bad_code = """
class Solution:
    def twoSum(self, nums: List[int], target: int) -> List[int]:
        return [0, 0]  # persistent bug
"""
        initial_val_res = {
            "languages": {
                "python": {
                    "status": "failed",
                    "tests_passed": 1,
                    "tests_total": 3,
                    "output": "TEST 1: FAIL - expected [0, 1], got [0, 0]\nAssertionError: failed",
                }
            }
        }

        # Mock LLM client that persistently returns buggy code
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "choices": [{
                "message": {
                    "content": json.dumps({
                        "approach": "Still returning [0, 0]",
                        "time_complexity": "O(1)",
                        "space_complexity": "O(1)",
                        "code": initial_bad_code,
                    })
                }
            }]
        }
        mock_response.raise_for_status = MagicMock()

        mock_client = AsyncMock()
        mock_client.post.return_value = mock_response

        # Mock validate_solutions to always report failure
        failing_val = {
            "languages": {
                "python": {
                    "status": "failed",
                    "tests_passed": 1,
                    "tests_total": 3,
                    "output": "TEST 1: FAIL - expected [0, 1], got [0, 0]",
                }
            }
        }

        with patch("app.repair.validate_solutions", return_value=failing_val) as mock_val:
            repair_res = await execute_bounded_self_repair(
                client=mock_client,
                url="http://localhost:11434/v1/chat/completions",
                headers={"Content-Type": "application/json"},
                problem=self.problem,
                language="python",
                initial_code=initial_bad_code,
                initial_val_res=initial_val_res,
                signature_hint=self.sig_hint,
                max_repair_attempts=2,
            )

        # Strictly enforce bounds:
        self.assertEqual(repair_res["repair_attempts"], 2)
        self.assertEqual(len(repair_res["repair_history"]), 2)
        self.assertFalse(repair_res["repaired"])
        self.assertEqual(repair_res["final_status"], "failed")

        # Verify history preservation:
        history = repair_res["repair_history"]
        self.assertEqual(history[0]["attempt"], 1)
        self.assertEqual(history[0]["initial_classification"], FailureClassification.WRONG_ANSWER.value)
        self.assertEqual(history[1]["attempt"], 2)
        self.assertEqual(history[1]["initial_classification"], FailureClassification.WRONG_ANSWER.value)

        # Verify validate_solutions was called exactly twice (once per attempt)
        self.assertEqual(mock_val.call_count, 2)
        self.assertEqual(mock_client.post.call_count, 2)

    # =========================================================================
    # 4. SUCCESSFUL REPAIR DEMONSTRATION
    # =========================================================================

    async def test_successful_repair_demonstration(self):
        """Demonstrate successful repair on attempt 1 when LLM fixes the algorithmic flaw."""
        initial_flawed_code = """
class Solution:
    def twoSum(self, nums: List[int], target: int) -> List[int]:
        # Flawed: misses complements
        return [0, 1]
"""
        initial_val_res = {
            "languages": {
                "python": {
                    "status": "failed",
                    "tests_passed": 1,
                    "tests_total": 3,
                    "output": "TEST 1: PASS\nTEST 2: FAIL - expected [1, 2], got [0, 1]\nAssertionError: failed",
                }
            }
        }

        correct_repaired_code = """
class Solution:
    def twoSum(self, nums: List[int], target: int) -> List[int]:
        seen = {}
        for i, n in enumerate(nums):
            diff = target - n
            if diff in seen:
                return [seen[diff], i]
            seen[n] = i
        return []
"""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "choices": [{
                "message": {
                    "content": json.dumps({
                        "approach": "Hash map single pass",
                        "time_complexity": "O(n)",
                        "space_complexity": "O(n)",
                        "code": correct_repaired_code,
                    })
                }
            }]
        }
        mock_response.raise_for_status = MagicMock()

        mock_client = AsyncMock()
        mock_client.post.return_value = mock_response

        passed_val = {
            "languages": {
                "python": {
                    "status": "passed",
                    "tests_passed": 3,
                    "tests_total": 3,
                    "output": "TEST 1: PASS\nTEST 2: PASS\nTEST 3: PASS",
                }
            }
        }

        with patch("app.repair.validate_solutions", return_value=passed_val) as mock_val:
            repair_res = await execute_bounded_self_repair(
                client=mock_client,
                url="http://localhost:11434/v1/chat/completions",
                headers={"Content-Type": "application/json"},
                problem=self.problem,
                language="python",
                initial_code=initial_flawed_code,
                initial_val_res=initial_val_res,
                signature_hint=self.sig_hint,
                max_repair_attempts=2,
            )

        self.assertTrue(repair_res["repaired"])
        self.assertEqual(repair_res["final_status"], "passed")
        self.assertEqual(repair_res["repair_attempts"], 1)
        self.assertEqual(len(repair_res["repair_history"]), 1)
        self.assertIn("seen[diff]", repair_res["final_code"])
        self.assertEqual(mock_val.call_count, 1)

    # =========================================================================
    # 5. DOCKER SANDBOX SECURITY RESTRICTIONS ON REPAIRED SOLUTIONS
    # =========================================================================

    def test_docker_security_sandbox_enforcement(self):
        """Verify that Docker sandbox flags are strictly configured for solution validation."""
        # Check settings
        self.assertEqual(settings.sandbox_memory_limit, "256m")
        self.assertEqual(settings.sandbox_timeout_seconds, 10.0)
        self.assertEqual(settings.sandbox_pids_limit, 64)
        self.assertEqual(settings.sandbox_cpus_limit, "0.75")

        # Verify that _execute constructs the exact security flags
        import inspect
        source = inspect.getsource(_execute)
        self.assertIn('"--network", "none"', source)
        self.assertIn('"--security-opt=no-new-privileges"', source)
        self.assertIn('"--cap-drop=ALL"', source)
        self.assertIn('"--read-only"', source)
        self.assertIn('"--user", user', source)
        self.assertIn('"--memory", settings.sandbox_memory_limit', source)


if __name__ == "__main__":
    unittest.main()

"""Tests for Universal Dynamic Test Harness and Genuine AI Code Generation (Stage 8).

Validates:
1. Dynamic harness generation and Docker sandbox execution for Coin Change across all 4 languages.
2. Dynamic harness execution on previously unseen catalog problems (Climbing Stairs, Maximum Subarray, Longest Substring, etc.).
3. Honest reporting of validation statuses (compilation_error, failed, harness_generation_failed, unsupported).
4. Provenance tracking: generation source, model name, prompt version, attempts, and timestamp.
5. Strict validation gating: unvalidated code cannot be synced to GitHub or submitted to LeetCode.
"""
from __future__ import annotations

import unittest
from unittest.mock import patch, MagicMock
from app.runner import _harness, _execute, validate_solutions
from app.catalog import get_problem
from app.provenance import create_provenance_record, ProvenanceRecord
from app.dynamic_harness import (
    extract_problem_metadata,
    generate_dynamic_harness,
    TestCase,
)


class TestCoinChangeDynamicHarnessDocker(unittest.TestCase):
    """Verifies that Coin Change is dynamically validated in Docker across Python, Java, C++, and TypeScript."""

    python_solution = """
class Solution:
    def coinChange(self, coins: List[int], amount: int) -> int:
        dp = [float('inf')] * (amount + 1)
        dp[0] = 0
        for c in coins:
            for x in range(c, amount + 1):
                dp[x] = min(dp[x], dp[x - c] + 1)
        return dp[amount] if dp[amount] != float('inf') else -1
"""

    java_solution = """
public class Solution {
    public int coinChange(int[] coins, int amount) {
        int[] dp = new int[amount + 1];
        Arrays.fill(dp, amount + 1);
        dp[0] = 0;
        for (int c : coins) {
            for (int x = c; x <= amount; x++) {
                dp[x] = Math.min(dp[x], dp[x - c] + 1);
            }
        }
        return dp[amount] > amount ? -1 : dp[amount];
    }
}
"""

    cpp_solution = """
class Solution {
public:
    int coinChange(vector<int>& coins, int amount) {
        vector<int> dp(amount + 1, amount + 1);
        dp[0] = 0;
        for (int c : coins) {
            for (int x = c; x <= amount; x++) {
                dp[x] = min(dp[x], dp[x - c] + 1);
            }
        }
        return dp[amount] > amount ? -1 : dp[amount];
    }
};
"""

    typescript_solution = """
class Solution {
    coinChange(coins: number[], amount: number): number {
        const dp = new Array(amount + 1).fill(amount + 1);
        dp[0] = 0;
        for (const c of coins) {
            for (let x = c; x <= amount; x++) {
                dp[x] = Math.min(dp[x], dp[x - c] + 1);
            }
        }
        return dp[amount] > amount ? -1 : dp[amount];
    }
}
"""

    def test_coin_change_metadata(self):
        problem = get_problem("coin-change")
        self.assertIsNotNone(problem)
        meta = extract_problem_metadata(problem)
        self.assertIsNotNone(meta)
        self.assertEqual(meta.function_name, "coinChange")
        self.assertEqual(len(meta.test_cases), 5)

    def test_coin_change_python_docker(self):
        harness = _harness("coin-change", "python", self.python_solution)
        self.assertIsNotNone(harness)
        result = _execute(harness[0], harness[1], "python")
        self.assertEqual(result["status"], "passed", f"Output: {result.get('output')}")
        self.assertEqual(result["tests_passed"], 5)
        self.assertEqual(result["tests_total"], 5)
        self.assertIn("PASS: 5 Coin Change tests", result["output"])

    def test_coin_change_java_docker(self):
        harness = _harness("coin-change", "java", self.java_solution)
        self.assertIsNotNone(harness)
        result = _execute(harness[0], harness[1], "java")
        self.assertEqual(result["status"], "passed", f"Output: {result.get('output')}")
        self.assertEqual(result["tests_passed"], 5)
        self.assertEqual(result["tests_total"], 5)
        self.assertIn("PASS: 5 Coin Change tests", result["output"])

    def test_coin_change_cpp_docker(self):
        harness = _harness("coin-change", "cpp", self.cpp_solution)
        self.assertIsNotNone(harness)
        result = _execute(harness[0], harness[1], "cpp")
        self.assertEqual(result["status"], "passed", f"Output: {result.get('output')}")
        self.assertEqual(result["tests_passed"], 5)
        self.assertEqual(result["tests_total"], 5)
        self.assertIn("PASS: 5 Coin Change tests", result["output"])

    def test_coin_change_typescript_docker(self):
        harness = _harness("coin-change", "typescript", self.typescript_solution)
        self.assertIsNotNone(harness)
        result = _execute(harness[0], harness[1], "typescript")
        self.assertEqual(result["status"], "passed", f"Output: {result.get('output')}")
        self.assertEqual(result["tests_passed"], 5)
        self.assertEqual(result["tests_total"], 5)
        self.assertIn("PASS: 5 Coin Change tests", result["output"])

    def test_coin_change_all_languages_validate_solutions(self):
        problem = get_problem("coin-change")
        solutions = {
            "python": {"code": self.python_solution},
            "java": {"code": self.java_solution},
            "cpp": {"code": self.cpp_solution},
            "typescript": {"code": self.typescript_solution},
        }
        res = validate_solutions(problem, solutions)
        self.assertEqual(res["status"], "passed")
        for lang in ["python", "java", "cpp", "typescript"]:
            self.assertEqual(res["languages"][lang]["status"], "passed")
            self.assertEqual(res["languages"][lang]["tests_passed"], 5)
            self.assertEqual(res["languages"][lang]["tests_total"], 5)


class TestUnseenProblemsDynamicValidationDocker(unittest.TestCase):
    """Verifies dynamic validation for multiple previously unseen problems without manual harnesses."""

    def test_climbing_stairs_python_docker(self):
        problem = get_problem("climbing-stairs")
        self.assertIsNotNone(problem)
        code = """
class Solution:
    def climbStairs(self, n: int) -> int:
        if n <= 2: return n
        a, b = 1, 2
        for _ in range(3, n + 1):
            a, b = b, a + b
        return b
"""
        harness = _harness("climbing-stairs", "python", code)
        self.assertIsNotNone(harness)
        res = _execute(harness[0], harness[1], "python")
        self.assertEqual(res["status"], "passed")
        self.assertEqual(res["tests_passed"], 5)

    def test_climbing_stairs_typescript_docker(self):
        code = """
class Solution {
    climbStairs(n: number): number {
        if (n <= 2) return n;
        let a = 1, b = 2;
        for (let i = 3; i <= n; i++) {
            const next = a + b;
            a = b;
            b = next;
        }
        return b;
    }
}
"""
        harness = _harness("climbing-stairs", "typescript", code)
        self.assertIsNotNone(harness)
        res = _execute(harness[0], harness[1], "typescript")
        self.assertEqual(res["status"], "passed")
        self.assertEqual(res["tests_passed"], 5)

    def test_maximum_subarray_cpp_docker(self):
        problem = get_problem("maximum-subarray")
        self.assertIsNotNone(problem)
        code = """
class Solution {
public:
    int maxSubArray(vector<int>& nums) {
        int max_sum = nums[0], current = nums[0];
        for (size_t i = 1; i < nums.size(); i++) {
            current = max(nums[i], current + nums[i]);
            max_sum = max(max_sum, current);
        }
        return max_sum;
    }
};
"""
        harness = _harness("maximum-subarray", "cpp", code)
        self.assertIsNotNone(harness)
        res = _execute(harness[0], harness[1], "cpp")
        self.assertEqual(res["status"], "passed")
        self.assertEqual(res["tests_passed"], 4)

    def test_longest_substring_without_repeating_python_docker(self):
        problem = get_problem("longest-substring-without-repeating")
        self.assertIsNotNone(problem)
        code = """
class Solution:
    def lengthOfLongestSubstring(self, s: str) -> int:
        seen = {}
        left = 0
        max_len = 0
        for right, ch in enumerate(s):
            if ch in seen and seen[ch] >= left:
                left = seen[ch] + 1
            seen[ch] = right
            max_len = max(max_len, right - left + 1)
        return max_len
"""
        harness = _harness("longest-substring-without-repeating", "python", code)
        self.assertIsNotNone(harness)
        res = _execute(harness[0], harness[1], "python")
        self.assertEqual(res["status"], "passed")
        self.assertEqual(res["tests_passed"], 5)


class TestErrorClassificationAndHonestReporting(unittest.TestCase):
    """Verifies that compile errors, test failures, and missing harnesses are honestly reported."""

    def test_dynamic_harness_compile_error(self):
        problem = get_problem("coin-change")
        solutions = {"cpp": {"code": "class Solution { int invalid syntax };"}}
        res = validate_solutions(problem, solutions)
        cpp_res = res["languages"]["cpp"]
        self.assertEqual(cpp_res["status"], "compile_error")
        self.assertNotEqual(cpp_res["status"], "unsupported")
        self.assertNotEqual(cpp_res["status"], "passed")
        self.assertEqual(cpp_res["tests_passed"], 0)

    def test_dynamic_harness_wrong_answer(self):
        problem = get_problem("coin-change")
        solutions = {"python": {"code": "class Solution:\n    def coinChange(self, coins: List[int], amount: int) -> int:\n        return 99999"}}
        res = validate_solutions(problem, solutions)
        py_res = res["languages"]["python"]
        self.assertEqual(py_res["status"], "failed")
        self.assertNotEqual(py_res["status"], "unsupported")
        self.assertNotEqual(py_res["status"], "passed")
        self.assertIn("AssertionError", py_res["output"])

    def test_unknown_problem_without_harness(self):
        problem = {"id": "completely-unknown-algorithm", "title": "Unknown"}
        solutions = {"python": {"code": "class Solution: pass"}}
        res = validate_solutions(problem, solutions)
        py_res = res["languages"]["python"]
        self.assertEqual(py_res["status"], "harness_generation_failed")
        self.assertEqual(py_res["tests_passed"], 0)
        self.assertEqual(py_res["tests_total"], 0)
        self.assertIn("Dynamic test harness could not be generated. This solution has NOT been validated.", py_res["output"])

    def test_unsupported_language_returns_unsupported(self):
        problem = get_problem("coin-change")
        solutions = {"rust": {"code": "fn main() {}"}}
        res = validate_solutions(problem, solutions)
        self.assertEqual(res["languages"]["rust"]["status"], "unsupported")
        self.assertEqual(res["languages"]["rust"]["tests_passed"], 0)
        self.assertEqual(res["languages"]["rust"]["tests_total"], 0)


class TestProvenanceTracking(unittest.TestCase):
    """Verifies provenance record creation, structure, and integrity."""

    def test_provenance_record_creation(self):
        prov = create_provenance_record(
            model_name="qwen2.5-coder:3b",
            problem_slug="coin-change",
            language="python",
            generation_source="ollama",
            prompt_version="v2.0",
            generation_attempts=1,
            validation_status="generated",
        )
        self.assertEqual(prov["model_name"], "qwen2.5-coder:3b")
        self.assertEqual(prov["generation_source"], "ollama")
        self.assertEqual(prov["problem_slug"], "coin-change")
        self.assertEqual(prov["language"], "python")
        self.assertEqual(prov["prompt_version"], "v2.0")
        self.assertEqual(prov["generation_attempts"], 1)
        self.assertEqual(prov["validation_status"], "generated")
        self.assertTrue(prov["generation_timestamp"].endswith("Z") or "+00:00" in prov["generation_timestamp"])

    def test_provenance_dict_serialization(self):
        rec = ProvenanceRecord(
            generation_source="ollama",
            model_name="qwen2.5-coder:3b",
            problem_slug="two-sum",
            language="typescript",
            generation_timestamp="2026-10-31T05:00:00Z",
            prompt_version="v2.0",
            generation_attempts=2,
            validation_status="passed",
        )
        d = rec.to_dict()
        self.assertEqual(d["model_name"], "qwen2.5-coder:3b")
        self.assertEqual(d["validation_status"], "passed")
        self.assertEqual(d["generation_attempts"], 2)


class TestValidationGating(unittest.IsolatedAsyncioTestCase):
    """Ensures that only fully validated solutions can sync to GitHub or submit to LeetCode."""

    @patch("app.agent.sync_run_to_github")
    @patch("app.agent.generate_solutions")
    @patch("app.agent.validate_solutions")
    async def test_unvalidated_run_skips_github_sync(self, mock_validate, mock_gen, mock_sync):
        from app.agent import run_daily_agent

        mock_gen.return_value = {
            "status": "generated",
            "solutions": {"python": {"code": "print(1)"}},
        }
        mock_validate.return_value = {
            "status": "harness_generation_failed",
            "languages": {
                "python": {
                    "status": "harness_generation_failed",
                    "output": "Dynamic test harness could not be generated. This solution has NOT been validated.",
                    "tests_passed": 0,
                    "tests_total": 0,
                }
            },
        }

        run = await run_daily_agent(trigger="manual", problem_id="coin-change")
        self.assertEqual(run["validation_status"], "harness_generation_failed")
        self.assertEqual(run["github_status"], "skipped")
        self.assertIn("unvalidated solutions are not synced", run["github_result"]["reason"])
        mock_sync.assert_not_called()


if __name__ == "__main__":
    unittest.main()

from app.selector import get_problem
import re
import unittest
from app.runner import (
    _harness,
    _execute,
    validate_solutions,
    normalize_language,
    normalize_problem_id,
    PYTHON_IMPORTS,
    JAVA_IMPORTS,
)


class TestNormalization(unittest.TestCase):
    def test_language_normalization(self):
        cases = {
            "python": "python",
            "py": "python",
            "python3": "python",
            "py3": "python",
            "java": "java",
            "java17": "java",
            "jdk": "java",
            "JAVA": "java",
            "cpp": "cpp",
            "c++": "cpp",
            "C++": "cpp",
            "cplusplus": "cpp",
            "g++": "cpp",
            "typescript": "typescript",
            "ts": "typescript",
            "TypeScript": "typescript",
            "TS": "typescript",
            "node": "typescript",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(normalize_language(raw), expected)

    def test_problem_id_normalization(self):
        cases = {
            "best-time-buy-sell-stock": "best-time-buy-sell-stock",
            "best-time-to-buy-and-sell-stock": "best-time-buy-sell-stock",
            "best_time_to_buy_and_sell_stock": "best-time-buy-sell-stock",
            "best_time_buy_sell_stock": "best-time-buy-sell-stock",
            "Best-Time-To-Buy-And-Sell-Stock": "best-time-buy-sell-stock",
            "two-sum": "two-sum",
            "two_sum": "two-sum",
            "twosum": "two-sum",
            "valid-parentheses": "valid-parentheses",
            "valid_parentheses": "valid-parentheses",
            "binary-search": "binary-search",
            "binary_search": "binary-search",
            "number-of-islands": "number-of-islands",
            "number_of_islands": "number-of-islands",
            "numberofislands": "number-of-islands",
            "num-islands": "number-of-islands",
            "num_islands": "number-of-islands",
            "numislands": "number-of-islands",
            "islands": "number-of-islands",
            "Number of Islands": "number-of-islands",
            "number of islands": "number-of-islands",
            "Number_Of_Islands": "number-of-islands",
            "Two Sum": "two-sum",
            "Best Time to Buy and Sell Stock": "best-time-buy-sell-stock",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(normalize_problem_id(raw), expected)


class TestHarnessLookup(unittest.TestCase):
    def test_supported_languages_matrix(self):
        # Two Sum: Python, Java, C++, TypeScript
        for lang in ["python", "java", "cpp", "typescript", "c++", "ts", "py"]:
            self.assertIsNotNone(_harness("two-sum", lang, "class Solution {}"))

        # Valid Parentheses: Python, Java, C++ (TypeScript intentionally unsupported)
        for lang in ["python", "java", "cpp", "c++", "py"]:
            self.assertIsNotNone(_harness("valid-parentheses", lang, "class Solution {}"))
        self.assertIsNone(_harness("valid-parentheses", "typescript", "class Solution {}"))
        self.assertIsNone(_harness("valid-parentheses", "ts", "class Solution {}"))

        # Binary Search: Python, Java, C++, TypeScript
        for lang in ["python", "java", "cpp", "typescript"]:
            self.assertIsNotNone(_harness("binary-search", lang, "class Solution {}"))

        # Best Time to Buy and Sell Stock: Python, Java, C++, TypeScript (and aliases)
        for lang in ["python", "java", "cpp", "typescript", "c++", "ts", "py"]:
            self.assertIsNotNone(_harness("best-time-buy-sell-stock", lang, "class Solution {}"))
            self.assertIsNotNone(_harness("best-time-to-buy-and-sell-stock", lang, "class Solution {}"))
            self.assertIsNotNone(_harness("best_time_buy_sell_stock", lang, "class Solution {}"))

        # Number of Islands: Python, Java, C++, TypeScript (and aliases)
        for lang in ["python", "java", "cpp", "typescript", "c++", "ts", "py"]:
            self.assertIsNotNone(_harness("number-of-islands", lang, "class Solution {}"))
            self.assertIsNotNone(_harness("number_of_islands", lang, "class Solution {}"))
            self.assertIsNotNone(_harness("num-islands", lang, "class Solution {}"))
            self.assertIsNotNone(_harness("num_islands", lang, "class Solution {}"))

    def test_unsupported_problems_and_languages(self):
        self.assertIsNone(_harness("unknown-problem", "python", "class Solution {}"))
        self.assertIsNone(_harness("two-sum", "ruby", "class Solution {}"))
        self.assertIsNone(_harness("number-of-islands", "ruby", "class Solution {}"))
        self.assertIsNone(_harness("number-of-islands", "go", "class Solution {}"))

    def test_typing_import_handling(self):
        code_without = "class Solution:\n    def maxProfit(self, prices: List[int]) -> int: return 0"
        h1 = _harness("best-time-buy-sell-stock", "python", code_without)
        self.assertTrue(h1[1].startswith(PYTHON_IMPORTS))

        code_with = "from typing import List\nclass Solution:\n    def maxProfit(self, prices: List[int]) -> int: return 0"
        h2 = _harness("best-time-buy-sell-stock", "python", code_with)
        self.assertEqual(h2[1].count("from typing import"), 1)


class TestStockHarnessDocker(unittest.TestCase):
    """Verifies all four language harnesses for Best Time to Buy and Sell Stock inside Docker."""

    python_solution = """
class Solution:
    def maxProfit(self, prices: List[int]) -> int:
        min_price = float('inf')
        max_profit = 0
        for price in prices:
            if price < min_price:
                min_price = price
            elif price - min_price > max_profit:
                max_profit = price - min_price
        return max_profit
"""

    java_solution = """
public class Solution {
    public int maxProfit(int[] prices) {
        int minPrice = Integer.MAX_VALUE;
        int maxProfit = 0;
        for (int price : prices) {
            if (price < minPrice) {
                minPrice = price;
            } else if (price - minPrice > maxProfit) {
                maxProfit = price - minPrice;
            }
        }
        return maxProfit;
    }
}
"""

    cpp_solution = """
class Solution {
public:
    int maxProfit(vector<int>& prices) {
        int minPrice = INT_MAX;
        int maxProfit = 0;
        for (int price : prices) {
            if (price < minPrice) {
                minPrice = price;
            } else if (price - minPrice > maxProfit) {
                maxProfit = price - minPrice;
            }
        }
        return maxProfit;
    }
};
"""

    typescript_solution = """
class Solution {
    maxProfit(prices: number[]): number {
        let minPrice = Infinity;
        let maxProfit = 0;
        for (const price of prices) {
            if (price < minPrice) {
                minPrice = price;
            } else if (price - minPrice > maxProfit) {
                maxProfit = price - minPrice;
            }
        }
        return maxProfit;
    }
}
"""

    def test_stock_python_execution(self):
        harness = _harness("best-time-buy-sell-stock", "python", self.python_solution)
        self.assertIsNotNone(harness)
        result = _execute(harness[0], harness[1], "python")
        self.assertEqual(result["status"], "passed", f"Python failed: {result}")
        self.assertIn("PASS: 5 Stock tests", result["output"])

    def test_stock_java_execution(self):
        harness = _harness("best-time-buy-sell-stock", "java", self.java_solution)
        self.assertIsNotNone(harness)
        result = _execute(harness[0], harness[1], "java")
        self.assertEqual(result["status"], "passed", f"Java failed: {result}")
        self.assertIn("PASS: 5 Stock tests", result["output"])

    def test_stock_cpp_execution(self):
        harness = _harness("best-time-buy-sell-stock", "cpp", self.cpp_solution)
        self.assertIsNotNone(harness)
        result = _execute(harness[0], harness[1], "cpp")
        self.assertEqual(result["status"], "passed", f"C++ failed: {result}")
        self.assertIn("PASS: 5 Stock tests", result["output"])

    def test_stock_typescript_execution(self):
        harness = _harness("best-time-buy-sell-stock", "typescript", self.typescript_solution)
        self.assertIsNotNone(harness)
        result = _execute(harness[0], harness[1], "typescript")
        self.assertEqual(result["status"], "passed", f"TypeScript failed: {result}")
        self.assertIn("PASS: 5 Stock tests", result["output"])

    def test_stock_all_via_validate_solutions(self):
        problem = {"id": "best-time-buy-sell-stock", "title": "Best Time to Buy and Sell Stock"}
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
            self.assertIn("PASS: 5 Stock tests", res["languages"][lang]["output"])

    def test_genuine_compilation_failure_is_not_unsupported(self):
        # A syntax error in C++ should report "compile_error", never "unsupported"
        problem = {"id": "best-time-buy-sell-stock"}
        solutions = {"cpp": {"code": "this is syntax error;"}}
        res = validate_solutions(problem, solutions)
        self.assertEqual(res["languages"]["cpp"]["status"], "compile_error")
        self.assertNotEqual(res["languages"]["cpp"]["status"], "unsupported")

    def test_wrong_answer_is_not_unsupported(self):
        # A logic bug should report "failed", never "unsupported"
        problem = {"id": "best-time-buy-sell-stock"}
        solutions = {"python": {"code": "class Solution:\n    def maxProfit(self, prices): return -999"}}
        res = validate_solutions(problem, solutions)
        self.assertEqual(res["languages"]["python"]["status"], "failed")
        self.assertNotEqual(res["languages"]["python"]["status"], "unsupported")


class TestNumberOfIslandsHarnessDocker(unittest.TestCase):
    """Verifies all four language harnesses for Number of Islands inside Docker."""

    python_solution = """
class Solution:
    def numIslands(self, grid: List[List[str]]) -> int:
        if not grid or not grid[0]:
            return 0
        m, n = len(grid), len(grid[0])
        count = 0
        def dfs(r, c):
            if r < 0 or r >= m or c < 0 or c >= n or grid[r][c] != '1':
                return
            grid[r][c] = '0'
            dfs(r + 1, c)
            dfs(r - 1, c)
            dfs(r, c + 1)
            dfs(r, c - 1)
        for r in range(m):
            for c in range(n):
                if grid[r][c] == '1':
                    count += 1
                    dfs(r, c)
        return count
"""

    java_solution = """
public class Solution {
    public int numIslands(char[][] grid) {
        if (grid == null || grid.length == 0 || grid[0].length == 0) return 0;
        int count = 0;
        for (int r = 0; r < grid.length; r++) {
            for (int c = 0; c < grid[0].length; c++) {
                if (grid[r][c] == '1') {
                    count++;
                    dfs(grid, r, c);
                }
            }
        }
        return count;
    }
    private void dfs(char[][] grid, int r, int c) {
        if (r < 0 || r >= grid.length || c < 0 || c >= grid[0].length || grid[r][c] != '1') return;
        grid[r][c] = '0';
        dfs(grid, r + 1, c);
        dfs(grid, r - 1, c);
        dfs(grid, r, c + 1);
        dfs(grid, r, c - 1);
    }
}
"""

    cpp_solution = """
class Solution {
public:
    void dfs(vector<vector<char>>& grid, int r, int c) {
        if (r < 0 || r >= (int)grid.size() || c < 0 || c >= (int)grid[0].size() || grid[r][c] != '1') return;
        grid[r][c] = '0';
        dfs(grid, r + 1, c);
        dfs(grid, r - 1, c);
        dfs(grid, r, c + 1);
        dfs(grid, r, c - 1);
    }
    int numIslands(vector<vector<char>>& grid) {
        if (grid.empty() || grid[0].empty()) return 0;
        int count = 0;
        for (int r = 0; r < (int)grid.size(); r++) {
            for (int c = 0; c < (int)grid[0].size(); c++) {
                if (grid[r][c] == '1') {
                    count++;
                    dfs(grid, r, c);
                }
            }
        }
        return count;
    }
};
"""

    typescript_solution = """
class Solution {
    numIslands(grid: string[][]): number {
        if (!grid || grid.length === 0 || grid[0].length === 0) return 0;
        let count = 0;
        const dfs = (r: number, c: number) => {
            if (r < 0 || r >= grid.length || c < 0 || c >= grid[0].length || grid[r][c] !== '1') return;
            grid[r][c] = '0';
            dfs(r + 1, c);
            dfs(r - 1, c);
            dfs(r, c + 1);
            dfs(r, c - 1);
        };
        for (let r = 0; r < grid.length; r++) {
            for (let c = 0; c < grid[0].length; c++) {
                if (grid[r][c] === '1') {
                    count++;
                    dfs(r, c);
                }
            }
        }
        return count;
    }
}
"""

    def test_islands_python_execution(self):
        harness = _harness("number-of-islands", "python", self.python_solution)
        self.assertIsNotNone(harness)
        result = _execute(harness[0], harness[1], "python")
        self.assertEqual(result["status"], "passed", f"Python failed: {result}")
        self.assertIn("PASS: 6 Islands tests", result["output"])

    def test_islands_java_execution(self):
        harness = _harness("number-of-islands", "java", self.java_solution)
        self.assertIsNotNone(harness)
        result = _execute(harness[0], harness[1], "java")
        self.assertEqual(result["status"], "passed", f"Java failed: {result}")
        self.assertIn("PASS: 6 Islands tests", result["output"])

    def test_islands_cpp_execution(self):
        harness = _harness("number-of-islands", "cpp", self.cpp_solution)
        self.assertIsNotNone(harness)
        result = _execute(harness[0], harness[1], "cpp")
        self.assertEqual(result["status"], "passed", f"C++ failed: {result}")
        self.assertIn("PASS: 6 Islands tests", result["output"])

    def test_islands_typescript_execution(self):
        harness = _harness("number-of-islands", "typescript", self.typescript_solution)
        self.assertIsNotNone(harness)
        result = _execute(harness[0], harness[1], "typescript")
        self.assertEqual(result["status"], "passed", f"TypeScript failed: {result}")
        self.assertIn("PASS: 6 Islands tests", result["output"])

    def test_islands_all_via_validate_solutions(self):
        problem = {"id": "number-of-islands", "title": "Number of Islands"}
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
            self.assertEqual(res["languages"][lang]["tests_passed"], 6)
            self.assertEqual(res["languages"][lang]["tests_total"], 6)
            self.assertIn("PASS: 6 Islands tests", res["languages"][lang]["output"])

    def test_islands_in_place_mutation_safety(self):
        # Verify that all 4 solutions, which sink visited cells in-place ('1' -> '0'),
        # pass all 6 test cases without corrupting subsequent tests due to deep-copying in harness.
        problem = {"id": "number-of-islands"}
        solutions = {
            "python": {"code": self.python_solution},
            "java": {"code": self.java_solution},
            "cpp": {"code": self.cpp_solution},
            "typescript": {"code": self.typescript_solution},
        }
        res = validate_solutions(problem, solutions)
        for lang in ["python", "java", "cpp", "typescript"]:
            self.assertEqual(res["languages"][lang]["status"], "passed")
            self.assertEqual(res["languages"][lang]["tests_passed"], 6)

    def test_islands_method_name_variants(self):
        # Check snake_case num_islands method variant
        problem = {"id": "number-of-islands"}
        py_snake = self.python_solution.replace("def numIslands", "def num_islands")
        ts_snake = self.typescript_solution.replace("numIslands(grid", "num_islands(grid")
        java_snake = self.java_solution.replace("public int numIslands", "public int num_islands")
        cpp_snake = self.cpp_solution.replace("int numIslands", "int num_islands")
        solutions = {
            "python": {"code": py_snake},
            "typescript": {"code": ts_snake},
            "java": {"code": java_snake},
            "cpp": {"code": cpp_snake},
        }
        res = validate_solutions(problem, solutions)
        self.assertEqual(res["status"], "passed")
        for lang in ["python", "typescript", "java", "cpp"]:
            self.assertEqual(res["languages"][lang]["status"], "passed")

    def test_islands_genuine_compilation_failure_is_not_unsupported(self):
        problem = {"id": "number-of-islands"}
        solutions = {"cpp": {"code": "class Solution { not valid cpp };"}}
        res = validate_solutions(problem, solutions)
        self.assertEqual(res["languages"]["cpp"]["status"], "compile_error")
        self.assertNotEqual(res["languages"]["cpp"]["status"], "unsupported")

    def test_regression_number_of_islands_python(self):
        """Exact regression test: verifies that 'number-of-islands' in 'python' finds the harness and passes."""
        harness = _harness("number-of-islands", "python", self.python_solution)
        self.assertIsNotNone(harness, "Harness for 'number-of-islands' in python must not be None")
        problem = {"id": "number-of-islands", "title": "Number of Islands"}
        solutions = {"python": {"code": self.python_solution}}
        res = validate_solutions(problem, solutions)
        py_res = res["languages"]["python"]
        self.assertEqual(py_res["status"], "passed")
        self.assertNotEqual(py_res["status"], "unsupported")
        self.assertIsNone(py_res.get("error_detail"))
        self.assertNotIn("No test harness exists", str(res))

    def test_islands_alias_lookups_and_selector(self):
        """Verifies that all aliases of Number of Islands resolve properly in selector and harness."""
        aliases = [
            "number-of-islands",
            "number_of_islands",
            "numberofislands",
            "num-islands",
            "num_islands",
            "numislands",
            "islands",
            "Number of Islands",
        ]
        for alias in aliases:
            with self.subTest(alias=alias):
                prob = get_problem(alias)
                self.assertIsNotNone(prob, f"get_problem('{alias}') must return problem dict")
                self.assertEqual(prob["id"], "number-of-islands")
                h = _harness(alias, "python", self.python_solution)
                self.assertIsNotNone(h, f"_harness('{alias}', 'python') must return harness")

    def test_islands_wrong_answer_is_not_unsupported(self):
        problem = {"id": "number-of-islands"}
        solutions = {"python": {"code": "class Solution:\n    def numIslands(self, grid: List[List[str]]) -> int:\n        return -1"}}
        res = validate_solutions(problem, solutions)
        self.assertEqual(res["languages"]["python"]["status"], "failed")
        self.assertNotEqual(res["languages"]["python"]["status"], "unsupported")


class TestRegressionOtherProblems(unittest.TestCase):
    """Verifies Two Sum, Valid Parentheses, and Binary Search remain fully functional."""

    def test_two_sum_all_languages(self):
        problem = {"id": "two-sum"}
        solutions = {
            "python": {
                "code": """
class Solution:
    def twoSum(self, nums: List[int], target: int) -> List[int]:
        lookup = {}
        for i, n in enumerate(nums):
            if target - n in lookup:
                return [lookup[target - n], i]
            lookup[n] = i
        return []
"""
            },
            "java": {
                "code": """
public class Solution {
    public int[] twoSum(int[] nums, int target) {
        Map<Integer, Integer> map = new HashMap<>();
        for (int i = 0; i < nums.length; i++) {
            if (map.containsKey(target - nums[i])) {
                return new int[]{map.get(target - nums[i]), i};
            }
            map.put(nums[i], i);
        }
        return new int[]{};
    }
}
"""
            },
            "cpp": {
                "code": """
class Solution {
public:
    vector<int> twoSum(vector<int>& nums, int target) {
        unordered_map<int, int> mp;
        for (int i = 0; i < (int)nums.size(); i++) {
            if (mp.count(target - nums[i])) return {mp[target - nums[i]], i};
            mp[nums[i]] = i;
        }
        return {};
    }
};
"""
            },
            "typescript": {
                "code": """
class Solution {
    twoSum(nums: number[], target: number): number[] {
        const mp = new Map<number, number>();
        for (let i = 0; i < nums.length; i++) {
            const diff = target - nums[i];
            if (mp.has(diff)) return [mp.get(diff)!, i];
            mp.set(nums[i], i);
        }
        return [];
    }
}
"""
            },
        }
        res = validate_solutions(problem, solutions)
        self.assertEqual(res["status"], "passed")
        for lang in ["python", "java", "cpp", "typescript"]:
            self.assertEqual(res["languages"][lang]["status"], "passed")

    def test_valid_parentheses(self):
        problem = {"id": "valid-parentheses"}
        solutions = {
            "python": {
                "code": """
class Solution:
    def isValid(self, s: str) -> bool:
        stack = []
        mapping = {")": "(", "}": "{", "]": "["}
        for ch in s:
            if ch in mapping:
                top = stack.pop() if stack else '#'
                if mapping[ch] != top:
                    return False
            else:
                stack.append(ch)
        return not stack
"""
            },
            "java": {
                "code": """
class Solution {
    public boolean isValid(String s) {
        Stack<Character> stack = new Stack<>();
        for (char c : s.toCharArray()) {
            if (c == '(') stack.push(')');
            else if (c == '{') stack.push('}');
            else if (c == '[') stack.push(']');
            else if (stack.isEmpty() || stack.pop() != c) return false;
        }
        return stack.isEmpty();
    }
}
"""
            },
            "cpp": {
                "code": """
class Solution {
public:
    bool isValid(string s) {
        stack<char> st;
        for (char c : s) {
            if (c == '(') st.push(')');
            else if (c == '{') st.push('}');
            else if (c == '[') st.push(']');
            else {
                if (st.empty() || st.top() != c) return false;
                st.pop();
            }
        }
        return st.empty();
    }
};
"""
            },
            "typescript": {
                "code": "class Solution { isValid(s: string): boolean { return true; } }"
            },
        }
        res = validate_solutions(problem, solutions)
        self.assertEqual(res["languages"]["python"]["status"], "passed")
        self.assertEqual(res["languages"]["java"]["status"], "passed")
        self.assertEqual(res["languages"]["cpp"]["status"], "passed")
        # TypeScript is intentionally unsupported for Valid Parentheses
        self.assertEqual(res["languages"]["typescript"]["status"], "unsupported")

    def test_binary_search(self):
        problem = {"id": "binary-search"}
        solutions = {
            "python": {
                "code": """
class Solution:
    def search(self, nums: List[int], target: int) -> int:
        l, r = 0, len(nums) - 1
        while l <= r:
            mid = (l + r) // 2
            if nums[mid] == target:
                return mid
            elif nums[mid] < target:
                l = mid + 1
            else:
                r = mid - 1
        return -1
"""
            },
            "java": {
                "code": """
public class Solution {
    public int search(int[] nums, int target) {
        int l = 0, r = nums.length - 1;
        while (l <= r) {
            int mid = l + (r - l) / 2;
            if (nums[mid] == target) return mid;
            else if (nums[mid] < target) l = mid + 1;
            else r = mid - 1;
        }
        return -1;
    }
}
"""
            },
            "cpp": {
                "code": """
class Solution {
public:
    int search(vector<int>& nums, int target) {
        int l = 0, r = (int)nums.size() - 1;
        while (l <= r) {
            int mid = l + (r - l) / 2;
            if (nums[mid] == target) return mid;
            else if (nums[mid] < target) l = mid + 1;
            else r = mid - 1;
        }
        return -1;
    }
};
"""
            },
            "typescript": {
                "code": """
class Solution {
    search(nums: number[], target: number): number {
        let l = 0, r = nums.length - 1;
        while (l <= r) {
            const mid = Math.floor((l + r) / 2);
            if (nums[mid] === target) return mid;
            if (nums[mid] < target) l = mid + 1;
            else r = mid - 1;
        }
        return -1;
    }
}
"""
            },
        }
        res = validate_solutions(problem, solutions)
        self.assertEqual(res["status"], "passed")
        for lang in ["python", "java", "cpp", "typescript"]:
            self.assertEqual(res["languages"][lang]["status"], "passed")

    def test_binary_search_method_name_variants(self):
        """Regression test: verifies that binarySearch method name variant is correctly supported across languages."""
        problem = {"id": "binary-search"}
        solutions = {
            "typescript": {
                "code": """
class Solution {
  public binarySearch(nums: number[], target: number): number {
    let left = 0;
    let right = nums.length - 1;
    while (left <= right) {
      const mid = Math.floor((left + right) / 2);
      if (nums[mid] === target) return mid;
      else if (nums[mid] < target) left = mid + 1;
      else right = mid - 1;
    }
    return -1;
  }
}
"""
            },
            "python": {
                "code": """
class Solution:
    def binarySearch(self, nums: List[int], target: int) -> int:
        l, r = 0, len(nums) - 1
        while l <= r:
            mid = (l + r) // 2
            if nums[mid] == target: return mid
            elif nums[mid] < target: l = mid + 1
            else: r = mid - 1
        return -1
"""
            },
            "java": {
                "code": """
class Solution {
    public int binarySearch(int[] nums, int target) {
        int l = 0, r = nums.length - 1;
        while (l <= r) {
            int mid = l + (r - l) / 2;
            if (nums[mid] == target) return mid;
            else if (nums[mid] < target) l = mid + 1;
            else r = mid - 1;
        }
        return -1;
    }
}
"""
            },
            "cpp": {
                "code": """
class Solution {
public:
    int binarySearch(vector<int>& nums, int target) {
        int l = 0, r = (int)nums.size() - 1;
        while (l <= r) {
            int mid = l + (r - l) / 2;
            if (nums[mid] == target) return mid;
            else if (nums[mid] < target) l = mid + 1;
            else r = mid - 1;
        }
        return -1;
    }
};
"""
            },
        }
        res = validate_solutions(problem, solutions)
        self.assertEqual(res["status"], "passed")
        for lang in ["typescript", "python", "java", "cpp"]:
            self.assertEqual(res["languages"][lang]["status"], "passed")


class TestErrorClassification(unittest.TestCase):
    """Verifies detailed error classification (compile_error vs runtime_error vs failed)."""

    def test_cpp_compile_error(self):
        problem = {"id": "best-time-buy-sell-stock"}
        res = validate_solutions(problem, {"cpp": {"code": "int main( { bad syntax"}})
        self.assertEqual(res["languages"]["cpp"]["status"], "compile_error")

    def test_java_compile_error(self):
        problem = {"id": "best-time-buy-sell-stock"}
        res = validate_solutions(problem, {"java": {"code": "class Solution { bad java syntax }"}})
        self.assertEqual(res["languages"]["java"]["status"], "compile_error")

    def test_python_compile_error(self):
        problem = {"id": "best-time-buy-sell-stock"}
        res = validate_solutions(problem, {"python": {"code": "def foo(\n   bad indentation"}})
        self.assertEqual(res["languages"]["python"]["status"], "compile_error")

    def test_typescript_compile_error(self):
        problem = {"id": "best-time-buy-sell-stock"}
        res = validate_solutions(problem, {"typescript": {"code": "class Solution { maxProfit( { return 0; } }"}})
        self.assertEqual(res["languages"]["typescript"]["status"], "compile_error")

    def test_python_runtime_error(self):
        problem = {"id": "best-time-buy-sell-stock"}
        res = validate_solutions(problem, {"python": {"code": "class Solution:\n    def maxProfit(self, prices):\n        return 1 / 0"}})
        self.assertEqual(res["languages"]["python"]["status"], "runtime_error")

    def test_java_runtime_error(self):
        problem = {"id": "best-time-buy-sell-stock"}
        res = validate_solutions(problem, {"java": {"code": "class Solution {\n    public int maxProfit(int[] prices) {\n        String s = null; return s.length();\n    }\n}"}})
        self.assertEqual(res["languages"]["java"]["status"], "runtime_error")

    def test_cpp_runtime_error(self):
        problem = {"id": "best-time-buy-sell-stock"}
        res = validate_solutions(problem, {"cpp": {"code": "class Solution {\npublic:\n    int maxProfit(vector<int>& prices) {\n        throw runtime_error(\"fatal crash\");\n    }\n};"}})
        self.assertEqual(res["languages"]["cpp"]["status"], "runtime_error")

    def test_typescript_runtime_error(self):
        problem = {"id": "best-time-buy-sell-stock"}
        res = validate_solutions(problem, {"typescript": {"code": "class Solution {\n    maxProfit(prices: number[]): number {\n        const x: any = null;\n        return x.fail();\n    }\n}"}})
        self.assertEqual(res["languages"]["typescript"]["status"], "runtime_error")

    def test_structured_test_details(self):
        problem = {"id": "best-time-buy-sell-stock"}
        res = validate_solutions(problem, {"python": {"code": TestStockHarnessDocker.python_solution}})
        py_res = res["languages"]["python"]
        self.assertEqual(py_res["status"], "passed")
        self.assertEqual(py_res["tests_passed"], 5)
        self.assertEqual(py_res["tests_total"], 5)
        self.assertEqual(len(py_res["test_details"]), 5)
        for i, td in enumerate(py_res["test_details"], 1):
            self.assertEqual(td["index"], i)
            self.assertEqual(td["status"], "passed")


if __name__ == "__main__":
    unittest.main()

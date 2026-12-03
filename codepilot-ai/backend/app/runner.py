"""Secure Docker-backed code execution and validation engine for CodePilot AI Stage 2."""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any

from .config import settings

PYTHON_IMPORTS = "from typing import List, Optional, Dict, Tuple, Set, Any\nimport heapq, collections, bisect, math, copy\n"
JAVA_IMPORTS = "import java.util.*;\n"

# Strict server-side image allowlist. Untrusted clients cannot specify arbitrary images.
IMAGE_ALLOWLIST: dict[str, str] = {
    "python": "python:3.12-alpine",
    "java": "eclipse-temurin:17-jdk-alpine",
    "cpp": "gcc:14",
    "typescript": "node:22-alpine",
}

# Non-root user mapped to each runtime container
IMAGE_USER: dict[str, str] = {
    "python": "nobody",
    "java": "nobody",
    "cpp": "nobody",
    "typescript": "node",
}

LANGUAGE_ALIASES: dict[str, str] = {
    "python": "python",
    "py": "python",
    "python3": "python",
    "py3": "python",
    "java": "java",
    "java17": "java",
    "jdk": "java",
    "cpp": "cpp",
    "c++": "cpp",
    "cplusplus": "cpp",
    "g++": "cpp",
    "typescript": "typescript",
    "ts": "typescript",
    "node": "typescript",
}

PROBLEM_ALIASES: dict[str, str] = {
    "two-sum": "two-sum",
    "twosum": "two-sum",
    "two_sum": "two-sum",
    "valid-parentheses": "valid-parentheses",
    "validparentheses": "valid-parentheses",
    "valid_parentheses": "valid-parentheses",
    "best-time-buy-sell-stock": "best-time-buy-sell-stock",
    "best-time-to-buy-and-sell-stock": "best-time-buy-sell-stock",
    "best_time_to_buy_and_sell_stock": "best-time-buy-sell-stock",
    "best_time_buy_sell_stock": "best-time-buy-sell-stock",
    "besttimebuyandsellstock": "best-time-buy-sell-stock",
    "besttimebuysellstock": "best-time-buy-sell-stock",
    "binary-search": "binary-search",
    "binarysearch": "binary-search",
    "binary_search": "binary-search",
    "number-of-islands": "number-of-islands",
    "number_of_islands": "number-of-islands",
    "numberofislands": "number-of-islands",
    "num-islands": "number-of-islands",
    "num_islands": "number-of-islands",
    "numislands": "number-of-islands",
    "islands": "number-of-islands",
}


def normalize_language(language: str) -> str:
    cleaned = (language or "").strip().lower()
    return LANGUAGE_ALIASES.get(cleaned, cleaned)


def normalize_problem_id(problem_id: str) -> str:
    cleaned = (problem_id or "").strip().lower().replace("_", "-").replace(" ", "-")
    if cleaned in PROBLEM_ALIASES:
        return PROBLEM_ALIASES[cleaned]
    compact = cleaned.replace("-", "")
    return PROBLEM_ALIASES.get(compact, PROBLEM_ALIASES.get(cleaned, cleaned))


def _docker_available() -> bool:
    if not shutil.which("docker"):
        return False
    try:
        result = subprocess.run(
            ["docker", "info", "--format", "{{.ServerVersion}}"],
            capture_output=True,
            text=True,
            timeout=4,
        )
        return result.returncode == 0
    except Exception:
        return False


def _harness(
    problem_id: str,
    language: str,
    code: str,
    problem: dict[str, Any] | None = None,
):
    pid = normalize_problem_id(problem_id)
    lang = normalize_language(language)

    # Prepend Python typing imports if not already present
    if lang == "python":
        if "from typing import" not in code and "import typing" not in code:
            code = PYTHON_IMPORTS + code

    # Ensure Java solutions have utility imports and class Solution is package-private in Main.java
    if lang == "java":
        code = re.sub(r"\bpublic\s+class\s+Solution\b", "class Solution", code)
        if "import java.util" not in code:
            code = JAVA_IMPORTS + code

    # ---------------------------------------------------------
    # TWO SUM
    # ---------------------------------------------------------
    if pid == "two-sum":
        if lang == "python":
            tests = """
s = Solution()
cases = [
    (([2, 7, 11, 15], 9), {0, 1}),
    (([3, 2, 4], 6), {1, 2}),
    (([3, 3], 6), {0, 1}),
]
for i, (args, expected) in enumerate(cases, 1):
    got = s.twoSum(*args)
    if len(got) == 2 and set(got) == expected:
        print(f"TEST {i}: PASS")
    else:
        print(f"TEST {i}: FAIL - expected {expected}, got {got}")
        raise AssertionError(f"Test {i} failed: expected {expected}, got {got}")
print("PASS: 3 Two Sum tests")
"""
            return IMAGE_ALLOWLIST["python"], code + "\n" + tests

        if lang == "java":
            tests = """
class Main {
    public static void main(String[] args) {
        Solution s = new Solution();
        int[][] nums = {{2,7,11,15}, {3,2,4}, {3,3}};
        int[] targets = {9, 6, 6};
        int[][] expected = {{0,1}, {1,2}, {0,1}};
        for (int i = 0; i < nums.length; i++) {
            int[] got = s.twoSum(nums[i], targets[i]);
            if (check(got, expected[i])) {
                System.out.println("TEST " + (i + 1) + ": PASS");
            } else {
                System.out.println("TEST " + (i + 1) + ": FAIL");
                throw new AssertionError("Test " + (i + 1) + " failed");
            }
        }
        System.out.println("PASS: 3 Two Sum tests");
    }
    static boolean check(int[] a, int[] b) {
        if (a == null || a.length != 2) return false;
        return (a[0] == b[0] && a[1] == b[1]) || (a[0] == b[1] && a[1] == b[0]);
    }
}
"""
            return IMAGE_ALLOWLIST["java"], code + "\n" + tests

        if lang == "cpp":
            prefix = "#include <bits/stdc++.h>\nusing namespace std;\n"
            tests = """
int main() {
    Solution s;
    auto check = [](vector<int> a, vector<int> b) {
        sort(a.begin(), a.end());
        sort(b.begin(), b.end());
        return a == b;
    };
    vector<vector<int>> nums = {{2,7,11,15}, {3,2,4}, {3,3}};
    vector<int> targets = {9, 6, 6};
    vector<vector<int>> expected = {{0,1}, {1,2}, {0,1}};
    for (int i = 0; i < 3; i++) {
        vector<int> got = s.twoSum(nums[i], targets[i]);
        if (check(got, expected[i])) {
            cout << "TEST " << (i + 1) << ": PASS\\n";
        } else {
            cout << "TEST " << (i + 1) << ": FAIL\\n";
            throw runtime_error("Test " + to_string(i + 1) + " failed");
        }
    }
    cout << "PASS: 3 Two Sum tests\\n";
}
"""
            return IMAGE_ALLOWLIST["cpp"], prefix + code + "\n" + tests

        if lang == "typescript":
            tests = """
const s = new Solution();
const check = (a: number[], b: number[]) => {
    const x = [...a].sort((m,n) => m-n).join(",");
    const y = [...b].sort((m,n) => m-n).join(",");
    return x === y;
};
const cases: Array<[number[], number, number[]]> = [
    [[2,7,11,15], 9, [0,1]],
    [[3,2,4], 6, [1,2]],
    [[3,3], 6, [0,1]],
];
for (let i = 0; i < cases.length; i++) {
    const [nums, target, exp] = cases[i];
    const got = s.twoSum(nums, target);
    if (check(got, exp)) {
        console.log(`TEST ${i + 1}: PASS`);
    } else {
        console.log(`TEST ${i + 1}: FAIL`);
        throw new Error(`Test ${i + 1} failed`);
    }
}
console.log("PASS: 3 Two Sum tests");
"""
            return IMAGE_ALLOWLIST["typescript"], code + "\n" + tests

    # ---------------------------------------------------------
    # VALID PARENTHESES (TypeScript intentionally unsupported)
    # ---------------------------------------------------------
    if pid == "valid-parentheses":
        if lang == "python":
            tests = """
s = Solution()
cases = [
    ("()", True), ("()[]{}", True), ("(]", False),
    ("([)]", False), ("{[]}", True),
]
for i, (value, expected) in enumerate(cases, 1):
    got = s.isValid(value)
    if got == expected:
        print(f"TEST {i}: PASS")
    else:
        print(f"TEST {i}: FAIL - expected {expected}, got {got}")
        raise AssertionError(f"Test {i} failed: expected {expected}, got {got}")
print("PASS: 5 Valid Parentheses tests")
"""
            return IMAGE_ALLOWLIST["python"], code + "\n" + tests

        if lang == "java":
            tests = """
class Main {
    public static void main(String[] args) {
        Solution s = new Solution();
        String[] inputs = {"()", "()[]{}", "(]", "([)]", "{[]}"};
        boolean[] expected = {true, true, false, false, true};
        for (int i = 0; i < inputs.length; i++) {
            boolean got = s.isValid(inputs[i]);
            if (got == expected[i]) {
                System.out.println("TEST " + (i + 1) + ": PASS");
            } else {
                System.out.println("TEST " + (i + 1) + ": FAIL");
                throw new AssertionError("Test " + (i + 1) + " failed");
            }
        }
        System.out.println("PASS: 5 Valid Parentheses tests");
    }
}
"""
            return IMAGE_ALLOWLIST["java"], code + "\n" + tests

        if lang == "cpp":
            prefix = "#include <bits/stdc++.h>\nusing namespace std;\n"
            tests = """
int main() {
    Solution s;
    vector<string> inputs = {"()", "()[]{}", "(]", "([)]", "{[]}"};
    vector<bool> expected = {true, true, false, false, true};
    for (int i = 0; i < 5; i++) {
        if (s.isValid(inputs[i]) == expected[i]) {
            cout << "TEST " << (i + 1) << ": PASS\\n";
        } else {
            cout << "TEST " << (i + 1) << ": FAIL\\n";
            throw runtime_error("Test " + to_string(i + 1) + " failed");
        }
    }
    cout << "PASS: 5 Valid Parentheses tests\\n";
}
"""
            return IMAGE_ALLOWLIST["cpp"], prefix + code + "\n" + tests

    # ---------------------------------------------------------
    # BEST TIME TO BUY AND SELL STOCK (All 5 test cases)
    # ---------------------------------------------------------
    if pid == "best-time-buy-sell-stock":
        if lang == "python":
            tests = """
s = Solution()
cases = [
    ([7, 1, 5, 3, 6, 4], 5),
    ([7, 6, 4, 3, 1], 0),
    ([1, 2], 1),
    ([2, 4, 1], 2),
    ([3, 2, 6, 5, 0, 3], 4),
]
for i, (prices, expected) in enumerate(cases, 1):
    got = s.maxProfit(prices)
    if got == expected:
        print(f"TEST {i}: PASS")
    else:
        print(f"TEST {i}: FAIL - expected {expected}, got {got}")
        raise AssertionError(f"Test {i} failed: expected {expected}, got {got}")
print("PASS: 5 Stock tests")
"""
            return IMAGE_ALLOWLIST["python"], code + "\n" + tests

        if lang == "java":
            tests = """
class Main {
    public static void main(String[] args) {
        Solution s = new Solution();
        int[][] inputs = {
            {7,1,5,3,6,4}, {7,6,4,3,1}, {1,2}, {2,4,1}, {3,2,6,5,0,3}
        };
        int[] expected = {5, 0, 1, 2, 4};
        for (int i = 0; i < inputs.length; i++) {
            int got = s.maxProfit(inputs[i]);
            if (got == expected[i]) {
                System.out.println("TEST " + (i + 1) + ": PASS");
            } else {
                System.out.println("TEST " + (i + 1) + ": FAIL - expected " + expected[i] + ", got " + got);
                throw new AssertionError("Test " + (i + 1) + " failed");
            }
        }
        System.out.println("PASS: 5 Stock tests");
    }
}
"""
            return IMAGE_ALLOWLIST["java"], code + "\n" + tests

        if lang == "cpp":
            prefix = "#include <bits/stdc++.h>\nusing namespace std;\n"
            tests = """
int main() {
    Solution s;
    struct TestCase { vector<int> prices; int expected; };
    vector<TestCase> cases = {
        {{7,1,5,3,6,4}, 5},
        {{7,6,4,3,1}, 0},
        {{1,2}, 1},
        {{2,4,1}, 2},
        {{3,2,6,5,0,3}, 4}
    };
    for (int i = 0; i < 5; i++) {
        if (s.maxProfit(cases[i].prices) == cases[i].expected) {
            cout << "TEST " << (i + 1) << ": PASS\\n";
        } else {
            cout << "TEST " << (i + 1) << ": FAIL\\n";
            throw runtime_error("Test " + to_string(i + 1) + " failed");
        }
    }
    cout << "PASS: 5 Stock tests\\n";
}
"""
            return IMAGE_ALLOWLIST["cpp"], prefix + code + "\n" + tests

        if lang == "typescript":
            tests = """
const s = new Solution();
const cases: Array<[number[], number]> = [
    [[7, 1, 5, 3, 6, 4], 5],
    [[7, 6, 4, 3, 1], 0],
    [[1, 2], 1],
    [[2, 4, 1], 2],
    [[3, 2, 6, 5, 0, 3], 4],
];
for (let i = 0; i < cases.length; i++) {
    const [prices, expected] = cases[i];
    const got = s.maxProfit(prices);
    if (got === expected) {
        console.log(`TEST ${i + 1}: PASS`);
    } else {
        console.log(`TEST ${i + 1}: FAIL - expected ${expected}, got ${got}`);
        throw new Error(`Test ${i + 1} failed`);
    }
}
console.log("PASS: 5 Stock tests");
"""
            return IMAGE_ALLOWLIST["typescript"], code + "\n" + tests

    # ---------------------------------------------------------
    # BINARY SEARCH
    # ---------------------------------------------------------
    if pid == "binary-search":
        if lang == "python":
            tests = """
s = Solution()
fn = getattr(s, "search", None) or getattr(s, "binarySearch", None)
if not callable(fn):
    raise AttributeError("Solution must implement method 'search' or 'binarySearch'")
cases = [
    ([-1, 0, 3, 5, 9, 12], 9, 4),
    ([-1, 0, 3, 5, 9, 12], 2, -1),
    ([5], 5, 0),
]
for i, (nums, target, expected) in enumerate(cases, 1):
    got = fn(nums, target)
    if got == expected:
        print(f"TEST {i}: PASS")
    else:
        print(f"TEST {i}: FAIL - expected {expected}, got {got}")
        raise AssertionError(f"Test {i} failed: expected {expected}, got {got}")
print("PASS: 3 Binary Search tests")
"""
            return IMAGE_ALLOWLIST["python"], code + "\n" + tests

        if lang == "java":
            # Normalize binarySearch method name to search if needed
            if "search(" not in code and "binarySearch(" in code:
                code = re.sub(r"\bint\s+binarySearch\s*\(", "int search(", code)
            tests = """
class Main {
    public static void main(String[] args) {
        Solution s = new Solution();
        int[][] nums = {{-1,0,3,5,9,12}, {-1,0,3,5,9,12}, {5}};
        int[] targets = {9, 2, 5};
        int[] expected = {4, -1, 0};
        for (int i = 0; i < nums.length; i++) {
            int got = s.search(nums[i], targets[i]);
            if (got == expected[i]) {
                System.out.println("TEST " + (i + 1) + ": PASS");
            } else {
                System.out.println("TEST " + (i + 1) + ": FAIL");
                throw new AssertionError("Test " + (i + 1) + " failed");
            }
        }
        System.out.println("PASS: 3 Binary Search tests");
    }
}
"""
            return IMAGE_ALLOWLIST["java"], code + "\n" + tests

        if lang == "cpp":
            # Normalize binarySearch method name to search if needed
            if "search(" not in code and "binarySearch(" in code:
                code = re.sub(r"\bint\s+binarySearch\s*\(", "int search(", code)
            prefix = "#include <bits/stdc++.h>\nusing namespace std;\n"
            tests = """
int main() {
    Solution s;
    vector<vector<int>> nums = {{-1,0,3,5,9,12}, {-1,0,3,5,9,12}, {5}};
    vector<int> targets = {9, 2, 5};
    vector<int> expected = {4, -1, 0};
    for (int i = 0; i < 3; i++) {
        if (s.search(nums[i], targets[i]) == expected[i]) {
            cout << "TEST " << (i + 1) << ": PASS\\n";
        } else {
            cout << "TEST " << (i + 1) << ": FAIL\\n";
            throw runtime_error("Test " + to_string(i + 1) + " failed");
        }
    }
    cout << "PASS: 3 Binary Search tests\\n";
}
"""
            return IMAGE_ALLOWLIST["cpp"], prefix + code + "\n" + tests

        if lang == "typescript":
            tests = """
const s = new Solution();
const fn = (s.search || s.binarySearch);
if (typeof fn !== "function") {
    throw new Error("Solution must implement method 'search' or 'binarySearch'");
}
const cases: Array<[number[], number, number]> = [
    [[-1, 0, 3, 5, 9, 12], 9, 4],
    [[-1, 0, 3, 5, 9, 12], 2, -1],
    [[5], 5, 0],
];
for (let i = 0; i < cases.length; i++) {
    const [nums, target, expected] = cases[i];
    const got = fn.call(s, nums, target);
    if (got === expected) {
        console.log(`TEST ${i + 1}: PASS`);
    } else {
        console.log(`TEST ${i + 1}: FAIL`);
        throw new Error(`Test ${i + 1} failed`);
    }
}
console.log("PASS: 3 Binary Search tests");
"""
            return IMAGE_ALLOWLIST["typescript"], code + "\n" + tests

    # ---------------------------------------------------------
    # NUMBER OF ISLANDS (LeetCode #200)
    # ---------------------------------------------------------
    if pid == "number-of-islands":
        if lang == "python":
            tests = """
s = Solution()
fn = getattr(s, "numIslands", None) or getattr(s, "num_islands", None)
if not callable(fn):
    raise AttributeError("Solution must implement method 'numIslands' or 'num_islands'")

cases = [
    ([
        ["1","1","0","0","0"],
        ["1","1","0","0","0"],
        ["0","0","1","0","0"],
        ["0","0","0","1","1"]
    ], 3),
    ([
        ["1","1","1","1","0"],
        ["1","1","0","1","0"],
        ["1","1","0","0","0"],
        ["0","0","0","0","0"]
    ], 1),
    ([
        ["0","0","0"],
        ["0","0","0"],
        ["0","0","0"]
    ], 0),
    ([
        ["1"]
    ], 1),
    ([], 0),
    ([
        ["1","0"],
        ["0","1"]
    ], 2),
]

for i, (grid, expected) in enumerate(cases, 1):
    # Deep copy grid rows to ensure in-place mutations do not corrupt test definitions
    fresh_grid = [row[:] for row in grid]
    got = fn(fresh_grid)
    if got == expected:
        print(f"TEST {i}: PASS")
    else:
        print(f"TEST {i}: FAIL - expected {expected}, got {got}")
        raise AssertionError(f"Test {i} failed: expected {expected}, got {got}")
print("PASS: 6 Islands tests")
"""
            return IMAGE_ALLOWLIST["python"], code + "\n" + tests

        if lang == "java":
            # Normalize method name variant if snake_case was generated
            if "numIslands(" not in code and "num_islands(" in code:
                code = re.sub(r"\bint\s+num_islands\s*\(", "int numIslands(", code)

            tests = """
class Main {
    static char[][] cloneGrid(char[][] g) {
        if (g == null) return null;
        char[][] copy = new char[g.length][];
        for (int i = 0; i < g.length; i++) {
            copy[i] = g[i].clone();
        }
        return copy;
    }

    public static void main(String[] args) {
        Solution s = new Solution();

        char[][][] cases = {
            // Case 1: Multiple islands (3)
            {
                {'1','1','0','0','0'},
                {'1','1','0','0','0'},
                {'0','0','1','0','0'},
                {'0','0','0','1','1'}
            },
            // Case 2: Single connected island (1)
            {
                {'1','1','1','1','0'},
                {'1','1','0','1','0'},
                {'1','1','0','0','0'},
                {'0','0','0','0','0'}
            },
            // Case 3: No land / All water (0)
            {
                {'0','0','0'},
                {'0','0','0'},
                {'0','0','0'}
            },
            // Case 4: Single cell land (1)
            {
                {'1'}
            },
            // Case 5: Empty grid (0)
            {},
            // Case 6: Diagonal separate islands (2)
            {
                {'1','0'},
                {'0','1'}
            }
        };

        int[] expected = {3, 1, 0, 1, 0, 2};

        for (int i = 0; i < cases.length; i++) {
            char[][] freshGrid = cloneGrid(cases[i]);
            int got = s.numIslands(freshGrid);
            if (got == expected[i]) {
                System.out.println("TEST " + (i + 1) + ": PASS");
            } else {
                System.out.println("TEST " + (i + 1) + ": FAIL - expected " + expected[i] + ", got " + got);
                throw new AssertionError("Test " + (i + 1) + " failed: expected " + expected[i] + ", got " + got);
            }
        }
        System.out.println("PASS: 6 Islands tests");
    }
}
"""
            return IMAGE_ALLOWLIST["java"], code + "\n" + tests

        if lang == "cpp":
            # Normalize method name variant if snake_case was generated
            if "numIslands(" not in code and "num_islands(" in code:
                code = re.sub(r"\bint\s+num_islands\s*\(", "int numIslands(", code)
            prefix = "#include <bits/stdc++.h>\nusing namespace std;\n"
            tests = """
int main() {
    Solution s;
    struct TestCase {
        vector<vector<char>> grid;
        int expected;
    };

    vector<TestCase> cases = {
        // Case 1: Multiple islands (3)
        {
            {
                {'1','1','0','0','0'},
                {'1','1','0','0','0'},
                {'0','0','1','0','0'},
                {'0','0','0','1','1'}
            },
            3
        },
        // Case 2: Single connected island (1)
        {
            {
                {'1','1','1','1','0'},
                {'1','1','0','1','0'},
                {'1','1','0','0','0'},
                {'0','0','0','0','0'}
            },
            1
        },
        // Case 3: No land / All water (0)
        {
            {
                {'0','0','0'},
                {'0','0','0'},
                {'0','0','0'}
            },
            0
        },
        // Case 4: Single cell land (1)
        {
            {{'1'}},
            1
        },
        // Case 5: Empty grid (0)
        {
            {},
            0
        },
        // Case 6: Diagonal separate islands (2)
        {
            {
                {'1','0'},
                {'0','1'}
            },
            2
        }
    };

    for (int i = 0; i < (int)cases.size(); i++) {
        // Deep copy grid vector by value so in-place mutations do not corrupt test definition
        vector<vector<char>> gridCopy = cases[i].grid;
        int got = s.numIslands(gridCopy);
        if (got == cases[i].expected) {
            cout << "TEST " << (i + 1) << ": PASS\\n";
        } else {
            cout << "TEST " << (i + 1) << ": FAIL - expected " << cases[i].expected << ", got " << got << "\\n";
            throw runtime_error("Test " + to_string(i + 1) + " failed");
        }
    }
    cout << "PASS: 6 Islands tests\\n";
    return 0;
}
"""
            return IMAGE_ALLOWLIST["cpp"], prefix + code + "\n" + tests

        if lang == "typescript":
            tests = """
const s = new Solution();
const fn = (s.numIslands || (s as any).num_islands);
if (typeof fn !== "function") {
    throw new Error("Solution must implement method 'numIslands' or 'num_islands'");
}

const cases: Array<[string[][], number]> = [
    // Case 1: Multiple islands (3)
    [
        [
            ["1","1","0","0","0"],
            ["1","1","0","0","0"],
            ["0","0","1","0","0"],
            ["0","0","0","1","1"]
        ],
        3
    ],
    // Case 2: Single connected island (1)
    [
        [
            ["1","1","1","1","0"],
            ["1","1","0","1","0"],
            ["1","1","0","0","0"],
            ["0","0","0","0","0"]
        ],
        1
    ],
    // Case 3: No land / All water (0)
    [
        [
            ["0","0","0"],
            ["0","0","0"],
            ["0","0","0"]
        ],
        0
    ],
    // Case 4: Single cell land (1)
    [
        [["1"]],
        1
    ],
    // Case 5: Empty grid (0)
    [
        [],
        0
    ],
    // Case 6: Diagonal separate islands (2)
    [
        [
            ["1","0"],
            ["0","1"]
        ],
        2
    ],
];

for (let i = 0; i < cases.length; i++) {
    const [grid, expected] = cases[i];
    // Deep copy grid so in-place mutations do not corrupt test definition
    const freshGrid = grid.map((row: string[]) => [...row]);
    const got = fn.call(s, freshGrid);
    if (got === expected) {
        console.log(`TEST ${i + 1}: PASS`);
    } else {
        console.log(`TEST ${i + 1}: FAIL - expected ${expected}, got ${got}`);
        throw new Error(`Test ${i + 1} failed: expected ${expected}, got ${got}`);
    }
}
console.log("PASS: 6 Islands tests");
"""
            return IMAGE_ALLOWLIST["typescript"], code + "\n" + tests

    # Intentional legacy test case behavior (Valid Parentheses in TypeScript)
    if pid == "valid-parentheses" and lang == "typescript":
        return None

    # Universal Dynamic Test Harness Engine
    if problem is None:
        try:
            from .catalog import get_problem
            problem = get_problem(pid)
        except Exception:
            problem = None

    if problem:
        try:
            from .dynamic_harness import generate_dynamic_harness
            dynamic_result = generate_dynamic_harness(problem, lang, code)
            if dynamic_result is not None:
                return dynamic_result
        except Exception:
            pass

    return None


def _parse_test_details(output: str) -> tuple[int, int, list[dict[str, Any]]]:
    """Extract individual test case results from harness output."""
    details: list[dict[str, Any]] = []
    for line in output.splitlines():
        m = re.match(r"^TEST\s+(\d+):\s+(PASS|FAIL)(.*)$", line.strip())
        if m:
            idx = int(m.group(1))
            status = "passed" if m.group(2) == "PASS" else "failed"
            extra = m.group(3).strip(" -:")
            details.append({"index": idx, "status": status, "detail": extra})

    # Summary regex fallback
    summary_match = re.search(r"PASS:\s*(\d+)\s+.*tests", output)
    if summary_match and not details:
        total = int(summary_match.group(1))
        for i in range(1, total + 1):
            details.append({"index": i, "status": "passed", "detail": ""})

    passed_count = sum(1 for d in details if d["status"] == "passed")
    total_count = len(details)
    return passed_count, total_count, details


def _execute(image: str, source: str, language: str, timeout_seconds: float | None = None) -> dict[str, Any]:
    norm_lang = normalize_language(language)

    # Validate image against strict server allowlist
    expected_image = IMAGE_ALLOWLIST.get(norm_lang)
    if not expected_image or image != expected_image:
        return {
            "language": norm_lang,
            "status": "error",
            "output": f"Untrusted image '{image}'. Only server-allowlisted images are permitted.",
            "stdout": "",
            "stderr": f"Disallowed image {image}",
            "compile_output": "",
            "duration_ms": 0,
            "timed_out": False,
            "tests_passed": 0,
            "tests_total": 0,
            "test_details": [],
            "error_detail": "Untrusted image rejected by security policy.",
        }

    user = IMAGE_USER.get(norm_lang, "nobody")
    if timeout_seconds is not None:
        timeout_sec = timeout_seconds
    else:
        timeout_sec = (
            settings.sandbox_compile_timeout_seconds
            if norm_lang in ("java", "cpp")
            else settings.sandbox_timeout_seconds
        )

    sandbox_base = settings.sandbox_temp_dir.strip() if settings.sandbox_temp_dir else None
    if sandbox_base:
        Path(sandbox_base).mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(dir=sandbox_base, prefix="codepilot-sandbox-") as tmp:
        work = Path(tmp)

        if norm_lang == "python":
            filename = "main.py"
            command = ["python", "/work/main.py"]
        elif norm_lang == "java":
            filename = "Main.java"
            # Exit code 42 if javac compilation fails
            command = [
                "sh", "-c",
                "cd /work && (javac -d /tmp Main.java || exit 42) && java -cp /tmp Main",
            ]
        elif norm_lang == "cpp":
            filename = "main.cpp"
            # Exit code 42 if g++ compilation fails
            command = [
                "sh", "-c",
                "cd /work && (g++ -std=c++17 -O2 main.cpp -o /tmp/main || exit 42) && /tmp/main",
            ]
        elif norm_lang == "typescript":
            filename = "main.ts"
            command = ["sh", "-c", "node --experimental-strip-types /work/main.ts"]
        else:
            return {
                "language": norm_lang,
                "status": "unsupported",
                "output": "Unsupported language.",
                "stdout": "",
                "stderr": "",
                "compile_output": "",
                "duration_ms": 0,
                "timed_out": False,
                "tests_passed": 0,
                "tests_total": 0,
                "test_details": [],
                "error_detail": f"Language '{norm_lang}' is not supported.",
            }

        (work / filename).write_text(source, encoding="utf-8")

        # Isolated, uniquely named container
        container_name = f"codepilot-sandbox-{uuid.uuid4().hex[:12]}"
        docker_args = [
            "docker", "run",
            "--name", container_name,
            "--rm",
            "--network", "none",
            "--security-opt=no-new-privileges",
            "--cap-drop=ALL",
            "--read-only",
            "--tmpfs", "/tmp:rw,nosuid,exec,size=64m",
            "--user", user,
            "--memory", settings.sandbox_memory_limit,
            "--cpus", settings.sandbox_cpus_limit,
            "--pids-limit", str(settings.sandbox_pids_limit),
            "-v", f"{work.as_posix()}:/work:ro",
            "-w", "/work",
            image,
            *command,
        ]

        start_time = time.perf_counter()
        timed_out = False

        try:
            result = subprocess.run(
                docker_args,
                capture_output=True,
                text=True,
                timeout=timeout_sec,
            )
            raw_stdout = result.stdout or ""
            raw_stderr = result.stderr or ""
            exit_code = result.returncode
        except subprocess.TimeoutExpired:
            timed_out = True
            raw_stdout = ""
            raw_stderr = f"Execution exceeded {timeout_sec}s timeout limit."
            exit_code = -1
            # Ensure container is forcefully terminated immediately
            subprocess.run(["docker", "rm", "-f", container_name], capture_output=True, timeout=5)
        except Exception as exc:
            raw_stdout = ""
            raw_stderr = f"{type(exc).__name__}: {str(exc)}"
            exit_code = -2
        finally:
            duration_ms = int((time.perf_counter() - start_time) * 1000)

        # Enforce strict output length bounding
        combined_raw = (raw_stdout + "\n" + raw_stderr).strip()
        limit = settings.sandbox_output_limit_chars
        if len(combined_raw) > limit:
            output = combined_raw[:limit] + "\n[Output safely truncated at limit]"
        else:
            output = combined_raw

        stdout_trunc = raw_stdout[:limit]
        stderr_trunc = raw_stderr[:limit]

        # Detailed Status Classification
        passed_count, total_count, test_details = _parse_test_details(output)
        error_detail = None
        compile_output = ""

        if timed_out:
            status = "timeout"
            error_detail = f"Execution exceeded {timeout_sec} seconds timeout."
        elif exit_code == 0:
            status = "passed"
        elif exit_code == 42:
            # Compiler exit code 42
            status = "compile_error"
            compile_output = output
            error_detail = "Compilation failed."
        elif norm_lang == "python" and ("SyntaxError" in output or "IndentationError" in output):
            status = "compile_error"
            compile_output = output
            error_detail = "Syntax error in Python code."
        elif norm_lang == "typescript" and ("SyntaxError" in output or "TypeError: Unknown file extension" in output):
            status = "compile_error"
            compile_output = output
            error_detail = "TypeScript syntax or type error."
        elif "AssertionError" in output or "Wrong result" in output or any(d["status"] == "failed" for d in test_details):
            status = "failed"
            error_detail = "One or more test assertions failed."
        elif exit_code < 0:
            status = "error"
            error_detail = stderr_trunc or "Container execution error."
        else:
            status = "runtime_error"
            error_detail = f"Process terminated abnormally with exit code {exit_code}."

        return {
            "language": norm_lang,
            "status": status,
            "output": output,
            "stdout": stdout_trunc,
            "stderr": stderr_trunc,
            "compile_output": compile_output,
            "duration_ms": duration_ms,
            "timed_out": timed_out,
            "tests_passed": passed_count,
            "tests_total": total_count,
            "test_details": test_details,
            "error_detail": error_detail,
        }


def validate_solutions(
    problem: dict[str, Any],
    solutions: dict[str, Any],
) -> dict[str, Any]:
    if not solutions:
        return {
            "status": "not_run",
            "message": "No generated solutions to validate.",
            "languages": {},
        }

    if not _docker_available():
        return {
            "status": "skipped",
            "message": (
                "Docker engine unavailable. Generated code was NOT executed "
                "on the host. Install and start Docker Desktop for isolated validation."
            ),
            "languages": {
                lang: {
                    "language": normalize_language(lang),
                    "status": "skipped",
                    "output": "Docker unavailable",
                    "stdout": "",
                    "stderr": "",
                    "compile_output": "",
                    "duration_ms": 0,
                    "timed_out": False,
                    "tests_passed": 0,
                    "tests_total": 0,
                    "test_details": [],
                    "error_detail": "Docker daemon unavailable on host.",
                }
                for lang in solutions
            },
        }

    results: dict[str, Any] = {}
    problem_id = normalize_problem_id(problem.get("id", ""))

    for language, item in solutions.items():
        code = item.get("code", "") if isinstance(item, dict) else ""
        norm_lang = normalize_language(language)

        if not code.strip():
            results[language] = {
                "language": norm_lang,
                "status": "failed",
                "output": "Empty code response.",
                "stdout": "",
                "stderr": "",
                "compile_output": "",
                "duration_ms": 0,
                "timed_out": False,
                "tests_passed": 0,
                "tests_total": 0,
                "test_details": [],
                "error_detail": "Empty code response.",
            }
            continue

        harness = _harness(problem_id, norm_lang, code, problem=problem)

        if harness is None:
            is_unsupported_lang = norm_lang not in IMAGE_ALLOWLIST or (problem_id == "valid-parentheses" and norm_lang == "typescript")
            status = "unsupported" if is_unsupported_lang else "harness_generation_failed"
            msg = (
                f"No test harness exists for problem '{problem_id}' in '{norm_lang}'."
                if is_unsupported_lang
                else "Dynamic test harness could not be generated. This solution has NOT been validated."
            )
            results[language] = {
                "language": norm_lang,
                "status": status,
                "output": msg,
                "stdout": "",
                "stderr": "",
                "compile_output": "",
                "duration_ms": 0,
                "timed_out": False,
                "tests_passed": 0,
                "tests_total": 0,
                "test_details": [],
                "error_detail": msg,
            }
            continue

        results[language] = _execute(harness[0], harness[1], norm_lang)

    statuses = [result["status"] for result in results.values()]

    if statuses and all(status == "passed" for status in statuses):
        overall = "passed"
    elif any(status == "passed" for status in statuses):
        overall = "partial"
    elif statuses and all(status == "skipped" for status in statuses):
        overall = "skipped"
    else:
        overall = "failed"

    return {"status": overall, "languages": results}

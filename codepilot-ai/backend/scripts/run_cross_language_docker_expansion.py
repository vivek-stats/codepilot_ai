"""Stage 11.1: Empirical Cross-Language Docker Verification Suite.

Executes additional problem/language combinations in isolated Docker containers:
- Java, C++, TypeScript for diverse problem categories (DP, Strings, Arrays, Trees, Backtracking).
- Verifies real Docker execution status, tests passed, duration, and output.
- Generates empirical execution evidence for the Cross-Language Compatibility Matrix.
"""
from __future__ import annotations

import json
import logging
import os
import sys
import time
from typing import Any

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.catalog import get_problem
from app.runner import validate_solutions

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("cross_language_expansion")

EXPANSION_SOLUTIONS: dict[str, dict[str, str]] = {
    "climbing-stairs": {
        "java": """
class Solution {
    public int climbStairs(int n) {
        if (n <= 2) return n;
        int a = 1, b = 2;
        for (int i = 3; i <= n; i++) {
            int c = a + b;
            a = b;
            b = c;
        }
        return b;
    }
}
""",
        "cpp": """
class Solution {
public:
    int climbStairs(int n) {
        if (n <= 2) return n;
        int a = 1, b = 2;
        for (int i = 3; i <= n; i++) {
            int c = a + b;
            a = b;
            b = c;
        }
        return b;
    }
};
""",
        "typescript": """
class Solution {
    climbStairs(n: number): number {
        if (n <= 2) return n;
        let a = 1, b = 2;
        for (let i = 3; i <= n; i++) {
            const c = a + b;
            a = b;
            b = c;
        }
        return b;
    }
}
""",
    },
    "maximum-subarray": {
        "java": """
class Solution {
    public int maxSubArray(int[] nums) {
        int maxSoFar = nums[0];
        int currMax = nums[0];
        for (int i = 1; i < nums.length; i++) {
            currMax = Math.max(nums[i], currMax + nums[i]);
            maxSoFar = Math.max(maxSoFar, currMax);
        }
        return maxSoFar;
    }
}
""",
        "cpp": """
class Solution {
public:
    int maxSubArray(vector<int>& nums) {
        int maxSoFar = nums[0];
        int currMax = nums[0];
        for (size_t i = 1; i < nums.size(); i++) {
            currMax = max(nums[i], currMax + nums[i]);
            maxSoFar = max(maxSoFar, currMax);
        }
        return maxSoFar;
    }
};
""",
        "typescript": """
class Solution {
    maxSubArray(nums: number[]): number {
        let maxSoFar = nums[0];
        let currMax = nums[0];
        for (let i = 1; i < nums.length; i++) {
            currMax = Math.max(nums[i], currMax + nums[i]);
            maxSoFar = Math.max(maxSoFar, currMax);
        }
        return maxSoFar;
    }
}
""",
    },
    "longest-substring-without-repeating": {
        "java": """
import java.util.*;
class Solution {
    public int lengthOfLongestSubstring(String s) {
        int[] last = new int[256];
        Arrays.fill(last, -1);
        int maxLen = 0, start = 0;
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c < 256 && last[c] >= start) {
                start = last[c] + 1;
            }
            if (c < 256) last[c] = i;
            maxLen = Math.max(maxLen, i - start + 1);
        }
        return maxLen;
    }
}
""",
        "cpp": """
#include <vector>
#include <string>
#include <algorithm>
using namespace std;
class Solution {
public:
    int lengthOfLongestSubstring(string s) {
        vector<int> last(256, -1);
        int maxLen = 0, start = 0;
        for (int i = 0; i < (int)s.length(); i++) {
            unsigned char c = (unsigned char)s[i];
            if (last[c] >= start) {
                start = last[c] + 1;
            }
            last[c] = i;
            maxLen = max(maxLen, i - start + 1);
        }
        return maxLen;
    }
};
""",
        "typescript": """
class Solution {
    lengthOfLongestSubstring(s: string): number {
        const seen = new Map<string, number>();
        let maxLen = 0;
        let start = 0;
        for (let i = 0; i < s.length; i++) {
            const c = s[i];
            if (seen.has(c) && (seen.get(c)! >= start)) {
                start = seen.get(c)! + 1;
            }
            seen.set(c, i);
            maxLen = Math.max(maxLen, i - start + 1);
        }
        return maxLen;
    }
}
""",
    },
    "product-except-self": {
        "java": """
class Solution {
    public int[] productExceptSelf(int[] nums) {
        int n = nums.length;
        int[] res = new int[n];
        res[0] = 1;
        for (int i = 1; i < n; i++) {
            res[i] = res[i - 1] * nums[i - 1];
        }
        int right = 1;
        for (int i = n - 1; i >= 0; i--) {
            res[i] = res[i] * right;
            right *= nums[i];
        }
        return res;
    }
}
""",
        "cpp": """
#include <vector>
using namespace std;
class Solution {
public:
    vector<int> productExceptSelf(vector<int>& nums) {
        int n = nums.size();
        vector<int> res(n, 1);
        for (int i = 1; i < n; i++) {
            res[i] = res[i - 1] * nums[i - 1];
        }
        int right = 1;
        for (int i = n - 1; i >= 0; i--) {
            res[i] *= right;
            right *= nums[i];
        }
        return res;
    }
};
""",
        "typescript": """
class Solution {
    productExceptSelf(nums: number[]): number[] {
        const n = nums.length;
        const res: number[] = new Array(n);
        res[0] = 1;
        for (let i = 1; i < n; i++) {
            res[i] = res[i - 1] * nums[i - 1];
        }
        let right = 1;
        for (let i = n - 1; i >= 0; i--) {
            res[i] = res[i] * right;
            right *= nums[i];
        }
        return res;
    }
}
""",
    },
    "invert-binary-tree": {
        "java": """
class Solution {
    public TreeNode invertTree(TreeNode root) {
        if (root == null) return null;
        TreeNode left = invertTree(root.left);
        TreeNode right = invertTree(root.right);
        root.left = right;
        root.right = left;
        return root;
    }
}
""",
        "cpp": """
class Solution {
public:
    TreeNode* invertTree(TreeNode* root) {
        if (!root) return nullptr;
        TreeNode* left = invertTree(root->left);
        TreeNode* right = invertTree(root->right);
        root->left = right;
        root->right = left;
        return root;
    }
};
""",
        "typescript": """
class Solution {
    invertTree(root: TreeNode | null): TreeNode | null {
        if (!root) return null;
        const left = this.invertTree(root.left);
        const right = this.invertTree(root.right);
        root.left = right;
        root.right = left;
        return root;
    }
}
""",
    },
    "search-in-rotated-sorted-array": {
        "java": """
class Solution {
    public int search(int[] nums, int target) {
        int l = 0, r = nums.length - 1;
        while (l <= r) {
            int m = l + (r - l) / 2;
            if (nums[m] == target) return m;
            if (nums[l] <= nums[m]) {
                if (nums[l] <= target && target < nums[m]) r = m - 1;
                else l = m + 1;
            } else {
                if (nums[m] < target && target <= nums[r]) l = m + 1;
                else r = m - 1;
            }
        }
        return -1;
    }
}
""",
        "cpp": """
#include <vector>
using namespace std;
class Solution {
public:
    int search(vector<int>& nums, int target) {
        int l = 0, r = nums.size() - 1;
        while (l <= r) {
            int m = l + (r - l) / 2;
            if (nums[m] == target) return m;
            if (nums[l] <= nums[m]) {
                if (nums[l] <= target && target < nums[m]) r = m - 1;
                else l = m + 1;
            } else {
                if (nums[m] < target && target <= nums[r]) l = m + 1;
                else r = m - 1;
            }
        }
        return -1;
    }
};
""",
        "typescript": """
class Solution {
    search(nums: number[], target: number): number {
        let l = 0, r = nums.length - 1;
        while (l <= r) {
            const m = Math.floor(l + (r - l) / 2);
            if (nums[m] === target) return m;
            if (nums[l] <= nums[m]) {
                if (nums[l] <= target && target < nums[m]) r = m - 1;
                else l = m + 1;
            } else {
                if (nums[m] < target && target <= nums[r]) l = m + 1;
                else r = m - 1;
            }
        }
        return -1;
    }
}
""",
    },
    "house-robber": {
        "java": """
class Solution {
    public int rob(int[] nums) {
        if (nums == null || nums.length == 0) return 0;
        int prev2 = 0, prev1 = 0;
        for (int num : nums) {
            int cur = Math.max(prev1, prev2 + num);
            prev2 = prev1;
            prev1 = cur;
        }
        return prev1;
    }
}
""",
        "cpp": """
#include <vector>
#include <algorithm>
using namespace std;
class Solution {
public:
    int rob(vector<int>& nums) {
        int prev2 = 0, prev1 = 0;
        for (int num : nums) {
            int cur = max(prev1, prev2 + num);
            prev2 = prev1;
            prev1 = cur;
        }
        return prev1;
    }
};
""",
        "typescript": """
class Solution {
    rob(nums: number[]): number {
        let prev2 = 0, prev1 = 0;
        for (const num of nums) {
            const cur = Math.max(prev1, prev2 + num);
            prev2 = prev1;
            prev1 = cur;
        }
        return prev1;
    }
}
""",
    },
    "same-tree": {
        "java": """
class Solution {
    public boolean isSameTree(TreeNode p, TreeNode q) {
        if (p == null && q == null) return true;
        if (p == null || q == null) return false;
        if (p.val != q.val) return false;
        return isSameTree(p.left, q.left) && isSameTree(p.right, q.right);
    }
}
""",
        "cpp": """
class Solution {
public:
    bool isSameTree(TreeNode* p, TreeNode* q) {
        if (!p && !q) return true;
        if (!p || !q) return false;
        if (p->val != q->val) return false;
        return isSameTree(p->left, q->left) && isSameTree(p->right, q->right);
    }
};
""",
        "typescript": """
class Solution {
    isSameTree(p: TreeNode | null, q: TreeNode | null): boolean {
        if (!p && !q) return true;
        if (!p || !q) return false;
        if (p.val !== q.val) return false;
        return this.isSameTree(p.left, q.left) && this.isSameTree(p.right, q.right);
    }
}
""",
    },
}


def run_expansion():
    logger.info("================================================================================")
    logger.info("STAGE 11.1: RUNNING CROSS-LANGUAGE DOCKER EXPANSION")
    logger.info("================================================================================")

    records: list[dict[str, Any]] = []

    for prob_id, lang_map in EXPANSION_SOLUTIONS.items():
        prob = get_problem(prob_id)
        if not prob:
            logger.warning(f"Problem {prob_id} not found in catalog!")
            continue

        for lang, code in lang_map.items():
            t0 = time.perf_counter()
            logger.info(f"Executing '{prob_id}' in {lang} via Docker sandbox...")
            sol_dict = {lang: {"code": code}}
            val_res = validate_solutions(prob, sol_dict)
            duration_ms = int((time.perf_counter() - t0) * 1000)

            lang_res = val_res.get("languages", {}).get(lang, {})
            status = lang_res.get("status", "failed")
            tests_passed = lang_res.get("tests_passed", 0)
            tests_total = lang_res.get("tests_total", 0)

            logger.info(f"  -> Result: {status} ({tests_passed}/{tests_total} passed) in {duration_ms}ms")
            if status != "passed":
                logger.error(f"  -> Output: {lang_res.get('output')} | Compile: {lang_res.get('compile_output')}")

            records.append({
                "problem_id": prob_id,
                "title": prob["title"],
                "language": lang,
                "status": status,
                "tests_passed": tests_passed,
                "tests_total": tests_total,
                "duration_ms": duration_ms,
                "output_snippet": (lang_res.get("output") or lang_res.get("compile_output", ""))[:200],
            })

    out_dir = r"C:\Users\itsvi\.gemini\antigravity\brain\ef6ff561-5e44-4cfe-a083-51b94629ba2e\scratch"
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "cross_language_expansion_runs.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)

    logger.info(f"\nExpansion complete! Total executions: {len(records)}")
    passed_count = sum(1 for r in records if r["status"] == "passed")
    logger.info(f"Passed: {passed_count}/{len(records)} ({passed_count/len(records)*100:.1f}%)")
    logger.info(f"Saved results to: {out_path}")


if __name__ == "__main__":
    run_expansion()

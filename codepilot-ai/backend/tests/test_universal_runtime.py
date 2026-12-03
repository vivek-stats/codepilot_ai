"""Universal LeetCode Runtime & Advanced Validation Engine Tests (Stage 9).

Validates:
1. Linked List Adapter: ListNode construction, serialization, deep comparison (Reverse Linked List, Add Two Numbers).
2. Binary Tree Adapter: TreeNode level-order construction, null children, structural equality (Max Depth, Invert Tree).
3. Graph Adapter: Node adjacency list, deep copy & isomorphism verification (Clone Graph, Course Schedule).
4. Matrix & In-Place Mutation: Modifying matrix in place without return value (Set Matrix Zeroes, Spiral Matrix).
5. In-Place Array Slice: Returning length k while modifying array in place (Remove Duplicates from Sorted Array).
6. Intervals & Custom Objects: Nested interval arrays (Merge Intervals).
7. Unordered Matrix / Collections: Multiset equality regardless of outer/inner permutations (Group Anagrams).
8. Floating-Point Tolerance: Epsilon comparison <= 1e-5 (Median of Two Sorted Arrays).
9. Independent Test Oracles: Mathematical reference algorithms & edge case generation.
"""
from __future__ import annotations

import unittest
from app.runner import _harness, _execute, validate_solutions
from app.catalog import get_problem
from app.problem_schema import ProblemStructure, ComparisonStrategy, TestOrigin
from app.reference_oracles import ReferenceOracles, enrich_test_cases_with_oracles
from app.dynamic_harness import extract_problem_spec


class TestLinkedListAdapter(unittest.TestCase):
    """Verifies that ListNode problems are dynamically constructed, executed, and compared."""

    py_reverse_list = """
class Solution:
    def reverseList(self, head: Optional[ListNode]) -> Optional[ListNode]:
        prev = None
        curr = head
        while curr:
            nxt = curr.next
            curr.next = prev
            prev = curr
            curr = nxt
        return prev
"""

    java_reverse_list = """
class Solution {
    public ListNode reverseList(ListNode head) {
        ListNode prev = null;
        ListNode curr = head;
        while (curr != null) {
            ListNode next = curr.next;
            curr.next = prev;
            prev = curr;
            curr = next;
        }
        return prev;
    }
}
"""

    cpp_reverse_list = """
class Solution {
public:
    ListNode* reverseList(ListNode* head) {
        ListNode* prev = nullptr;
        ListNode* curr = head;
        while (curr) {
            ListNode* next = curr->next;
            curr->next = prev;
            prev = curr;
            curr = next;
        }
        return prev;
    }
};
"""

    ts_reverse_list = """
class Solution {
    reverseList(head: ListNode | null): ListNode | null {
        let prev: ListNode | null = null;
        let curr = head;
        while (curr !== null) {
            const next = curr.next;
            curr.next = prev;
            prev = curr;
            curr = next;
        }
        return prev;
    }
}
"""

    def test_reverse_linked_list_python(self):
        h = _harness("reverse-linked-list", "python", self.py_reverse_list)
        self.assertIsNotNone(h)
        res = _execute(h[0], h[1], "python")
        self.assertEqual(res["status"], "passed", f"Output: {res.get('output')}")
        self.assertGreaterEqual(res["tests_passed"], 3)

    def test_reverse_linked_list_java(self):
        h = _harness("reverse-linked-list", "java", self.java_reverse_list)
        self.assertIsNotNone(h)
        res = _execute(h[0], h[1], "java")
        self.assertEqual(res["status"], "passed", f"Output: {res.get('output')}")
        self.assertGreaterEqual(res["tests_passed"], 3)

    def test_reverse_linked_list_cpp(self):
        h = _harness("reverse-linked-list", "cpp", self.cpp_reverse_list)
        self.assertIsNotNone(h)
        res = _execute(h[0], h[1], "cpp")
        self.assertEqual(res["status"], "passed", f"Output: {res.get('output')}")
        self.assertGreaterEqual(res["tests_passed"], 3)

    def test_reverse_linked_list_typescript(self):
        h = _harness("reverse-linked-list", "typescript", self.ts_reverse_list)
        self.assertIsNotNone(h)
        res = _execute(h[0], h[1], "typescript")
        self.assertEqual(res["status"], "passed", f"Output: {res.get('output')}")
        self.assertGreaterEqual(res["tests_passed"], 3)


class TestBinaryTreeAdapter(unittest.TestCase):
    """Verifies that TreeNode problems (level-order parsing & structural equality) are handled."""

    py_max_depth = """
class Solution:
    def maxDepth(self, root: Optional[TreeNode]) -> int:
        if not root:
            return 0
        return 1 + max(self.maxDepth(root.left), self.maxDepth(root.right))
"""

    ts_invert_tree = """
class Solution {
    invertTree(root: TreeNode | null): TreeNode | null {
        if (!root) return null;
        const tmp = root.left;
        root.left = this.invertTree(root.right);
        root.right = this.invertTree(tmp);
        return root;
    }
}
"""

    def test_max_depth_python(self):
        h = _harness("maximum-depth-of-binary-tree", "python", self.py_max_depth)
        self.assertIsNotNone(h)
        res = _execute(h[0], h[1], "python")
        self.assertEqual(res["status"], "passed", f"Output: {res.get('output')}")
        self.assertGreaterEqual(res["tests_passed"], 3)

    def test_invert_binary_tree_typescript(self):
        h = _harness("invert-binary-tree", "typescript", self.ts_invert_tree)
        self.assertIsNotNone(h)
        res = _execute(h[0], h[1], "typescript")
        self.assertEqual(res["status"], "passed", f"Output: {res.get('output')}")
        self.assertGreaterEqual(res["tests_passed"], 3)


class TestGraphAdapter(unittest.TestCase):
    """Verifies that Graph Node problems and deep cloning contracts are enforced."""

    py_clone_graph = """
class Solution:
    def cloneGraph(self, node: Optional['Node']) -> Optional['Node']:
        if not node:
            return None
        clones = {}
        def dfs(curr):
            if curr in clones:
                return clones[curr]
            copy_node = Node(curr.val)
            clones[curr] = copy_node
            for neighbor in curr.neighbors:
                copy_node.neighbors.append(dfs(neighbor))
            return copy_node
        return dfs(node)
"""

    def test_clone_graph_python(self):
        h = _harness("clone-graph", "python", self.py_clone_graph)
        self.assertIsNotNone(h)
        res = _execute(h[0], h[1], "python")
        self.assertEqual(res["status"], "passed", f"Output: {res.get('output')}")
        self.assertEqual(res["tests_passed"], 3)


class TestMatrixAndInPlaceMutation(unittest.TestCase):
    """Verifies that in-place matrix mutations (return type void) are correctly evaluated."""

    py_set_zeroes = """
class Solution:
    def setZeroes(self, matrix: List[List[int]]) -> None:
        m, n = len(matrix), len(matrix[0])
        rows, cols = set(), set()
        for r in range(m):
            for c in range(n):
                if matrix[r][c] == 0:
                    rows.add(r)
                    cols.add(c)
        for r in rows:
            for c in range(n):
                matrix[r][c] = 0
        for c in cols:
            for r in range(m):
                matrix[r][c] = 0
"""

    ts_set_zeroes = """
class Solution {
    setZeroes(matrix: number[][]): void {
        const m = matrix.length;
        const n = matrix[0].length;
        const rows = new Set<number>();
        const cols = new Set<number>();
        for (let r = 0; r < m; r++) {
            for (let c = 0; c < n; c++) {
                if (matrix[r][c] === 0) {
                    rows.add(r);
                    cols.add(c);
                }
            }
        }
        rows.forEach(r => {
            for (let c = 0; c < n; c++) matrix[r][c] = 0;
        });
        cols.forEach(c => {
            for (let r = 0; r < m; r++) matrix[r][c] = 0;
        });
    }
}
"""

    def test_set_matrix_zeroes_python(self):
        h = _harness("set-matrix-zeroes", "python", self.py_set_zeroes)
        self.assertIsNotNone(h)
        res = _execute(h[0], h[1], "python")
        self.assertEqual(res["status"], "passed", f"Output: {res.get('output')}")
        self.assertGreaterEqual(res["tests_passed"], 2)

    def test_set_matrix_zeroes_typescript(self):
        h = _harness("set-matrix-zeroes", "typescript", self.ts_set_zeroes)
        self.assertIsNotNone(h)
        res = _execute(h[0], h[1], "typescript")
        self.assertEqual(res["status"], "passed", f"Output: {res.get('output')}")
        self.assertGreaterEqual(res["tests_passed"], 2)


class TestInPlaceArraySlice(unittest.TestCase):
    """Verifies that in-place array modification with return length k is evaluated."""

    py_remove_duplicates = """
class Solution:
    def removeDuplicates(self, nums: List[int]) -> int:
        if not nums:
            return 0
        k = 1
        for i in range(1, len(nums)):
            if nums[i] != nums[i - 1]:
                nums[k] = nums[i]
                k += 1
        return k
"""

    def test_remove_duplicates_python(self):
        h = _harness("remove-duplicates-from-sorted-array", "python", self.py_remove_duplicates)
        self.assertIsNotNone(h)
        res = _execute(h[0], h[1], "python")
        self.assertEqual(res["status"], "passed", f"Output: {res.get('output')}")
        self.assertEqual(res["tests_passed"], 2)


class TestIntervalsAdapter(unittest.TestCase):
    """Verifies nested array interval merging."""

    py_merge_intervals = """
class Solution:
    def merge(self, intervals: List[List[int]]) -> List[List[int]]:
        intervals.sort(key=lambda x: x[0])
        merged = []
        for interval in intervals:
            if not merged or merged[-1][1] < interval[0]:
                merged.append(interval)
            else:
                merged[-1][1] = max(merged[-1][1], interval[1])
        return merged
"""

    def test_merge_intervals_python(self):
        h = _harness("merge-intervals", "python", self.py_merge_intervals)
        self.assertIsNotNone(h)
        res = _execute(h[0], h[1], "python")
        self.assertEqual(res["status"], "passed", f"Output: {res.get('output')}")
        self.assertGreaterEqual(res["tests_passed"], 2)


class TestUnorderedMatrixComparator(unittest.TestCase):
    """Verifies Group Anagrams where outer and inner lists can appear in any order."""

    py_group_anagrams = """
class Solution:
    def groupAnagrams(self, strs: List[str]) -> List[List[str]]:
        mp = {}
        for s in strs:
            k = "".join(sorted(s))
            mp.setdefault(k, []).append(s)
        return list(mp.values())
"""

    def test_group_anagrams_python(self):
        h = _harness("group-anagrams", "python", self.py_group_anagrams)
        self.assertIsNotNone(h)
        res = _execute(h[0], h[1], "python")
        self.assertEqual(res["status"], "passed", f"Output: {res.get('output')}")
        self.assertGreaterEqual(res["tests_passed"], 3)


class TestFloatToleranceComparator(unittest.TestCase):
    """Verifies floating-point epsilon comparison."""

    py_median = """
class Solution:
    def findMedianSortedArrays(self, nums1: List[int], nums2: List[int]) -> float:
        merged = sorted(nums1 + nums2)
        n = len(merged)
        if n % 2 == 1:
            return float(merged[n // 2])
        return (merged[n // 2 - 1] + merged[n // 2]) / 2.0
"""

    def test_median_two_sorted_arrays_python(self):
        h = _harness("median-of-two-sorted-arrays", "python", self.py_median)
        self.assertIsNotNone(h)
        res = _execute(h[0], h[1], "python")
        self.assertEqual(res["status"], "passed", f"Output: {res.get('output')}")
        self.assertEqual(res["tests_passed"], 2)


class TestReferenceOracleEnrichment(unittest.TestCase):
    """Verifies that reference oracles produce edge cases with proper origin tagging."""

    def test_oracle_enrichment_reverse_list(self):
        spec = extract_problem_spec({"id": "reverse-linked-list", "function_name": "reverseList", "test_cases": [{"inputs": [1, 2], "expected": [2, 1]}]})
        self.assertIsNotNone(spec)
        origins = [tc.origin for tc in spec.test_cases]
        self.assertIn(TestOrigin.EDGE_CASE, origins)
        self.assertIn(TestOrigin.REFERENCE_ORACLE, origins)


if __name__ == "__main__":
    unittest.main()

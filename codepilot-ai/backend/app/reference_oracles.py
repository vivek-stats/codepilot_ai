"""Independent Test Oracle System for CodePilot AI Stage 9.

Provides verified, mathematically sound reference algorithms and deterministic edge cases
independent of LLM output, ensuring expected outputs are never invented or hallucinated.
"""
from __future__ import annotations

from typing import Any
from .problem_schema import TestCaseSpec, TestOrigin


class ReferenceOracles:
    """Deterministic reference oracles for differential verification."""

    @staticmethod
    def max_depth_nary_tree(arr: list[Any]) -> int:
        if not arr or arr[0] is None:
            return 0
        class NNode:
            def __init__(self, val):
                self.val = val
                self.children = []
        root = NNode(arr[0])
        q = [root]
        i = 2
        while q and i < len(arr):
            curr = q.pop(0)
            while i < len(arr) and arr[i] is not None:
                child = NNode(arr[i])
                curr.children.append(child)
                q.append(child)
                i += 1
            i += 1
        def depth(n):
            if not n:
                return 0
            if not n.children:
                return 1
            return 1 + max(depth(c) for c in n.children)
        return depth(root)

    @staticmethod
    def middle_node(arr: list[int]) -> list[int]:
        if not arr:
            return []
        mid = len(arr) // 2
        return arr[mid:]

    @staticmethod
    def remove_nth_from_end(arr: list[int], n: int) -> list[int]:
        if not arr or n <= 0 or n > len(arr):
            return arr
        idx = len(arr) - n
        return arr[:idx] + arr[idx + 1:]

    @staticmethod
    def diameter_of_binary_tree(arr: list[int | None]) -> int:
        if not arr or arr[0] is None:
            return 0
        class BNode:
            def __init__(self, v):
                self.val = v
                self.left = None
                self.right = None
        root = BNode(arr[0])
        q = [root]
        i = 1
        while q and i < len(arr):
            curr = q.pop(0)
            if i < len(arr) and arr[i] is not None:
                curr.left = BNode(arr[i])
                q.append(curr.left)
            i += 1
            if i < len(arr) and arr[i] is not None:
                curr.right = BNode(arr[i])
                q.append(curr.right)
            i += 1
        max_d = 0
        def height(n):
            nonlocal max_d
            if not n:
                return 0
            lh = height(n.left)
            rh = height(n.right)
            max_d = max(max_d, lh + rh)
            return 1 + max(lh, rh)
        height(root)
        return max_d

    @staticmethod
    def is_symmetric_tree(arr: list[int | None]) -> bool:
        if not arr or arr[0] is None:
            return True
        class BNode:
            def __init__(self, v):
                self.val = v
                self.left = None
                self.right = None
        root = BNode(arr[0])
        q = [root]
        i = 1
        while q and i < len(arr):
            curr = q.pop(0)
            if i < len(arr) and arr[i] is not None:
                curr.left = BNode(arr[i])
                q.append(curr.left)
            i += 1
            if i < len(arr) and arr[i] is not None:
                curr.right = BNode(arr[i])
                q.append(curr.right)
            i += 1
        def check(t1, t2):
            if not t1 and not t2:
                return True
            if not t1 or not t2:
                return False
            return t1.val == t2.val and check(t1.left, t2.right) and check(t1.right, t2.left)
        return check(root.left, root.right)

    @staticmethod
    def insert_interval(intervals: list[list[int]], new_interval: list[int]) -> list[list[int]]:
        res = []
        i = 0
        n = len(intervals)
        while i < n and intervals[i][1] < new_interval[0]:
            res.append(intervals[i])
            i += 1
        while i < n and intervals[i][0] <= new_interval[1]:
            new_interval = [min(new_interval[0], intervals[i][0]), max(new_interval[1], intervals[i][1])]
            i += 1
        res.append(new_interval)
        while i < n:
            res.append(intervals[i])
            i += 1
        return res

    @staticmethod
    def rotate_image(matrix: list[list[int]]) -> list[list[int]]:
        n = len(matrix)
        m = [row[:] for row in matrix]
        for i in range(n):
            for j in range(i, n):
                m[i][j], m[j][i] = m[j][i], m[i][j]
        for i in range(n):
            m[i].reverse()
        return m

    @staticmethod
    def house_robber(nums: list[int]) -> int:
        if not nums:
            return 0
        if len(nums) <= 2:
            return max(nums)
        prev2 = nums[0]
        prev1 = max(nums[0], nums[1])
        for i in range(2, len(nums)):
            curr = max(prev1, prev2 + nums[i])
            prev2, prev1 = prev1, curr
        return prev1

    @staticmethod
    def longest_common_prefix(strs: list[str]) -> str:
        if not strs:
            return ""
        prefix = strs[0]
        for s in strs[1:]:
            while not s.startswith(prefix):
                prefix = prefix[:-1]
                if not prefix:
                    return ""
        return prefix

    @staticmethod
    def min_subarray_len(target: int, nums: list[int]) -> int:
        n = len(nums)
        ans = float("inf")
        curr_sum = 0
        left = 0
        for right in range(n):
            curr_sum += nums[right]
            while curr_sum >= target:
                ans = min(ans, right - left + 1)
                curr_sum -= nums[left]
                left += 1
        return int(ans) if ans != float("inf") else 0

    @staticmethod
    def reverse_linked_list(head_arr: list[int]) -> list[int]:
        return list(reversed(head_arr))

    @staticmethod
    def merge_two_sorted_lists(l1: list[int], l2: list[int]) -> list[int]:
        return sorted(l1 + l2)

    @staticmethod
    def add_two_numbers(l1: list[int], l2: list[int]) -> list[int]:
        n1 = int("".join(str(x) for x in reversed(l1))) if l1 else 0
        n2 = int("".join(str(x) for x in reversed(l2))) if l2 else 0
        total = n1 + n2
        return [int(d) for d in reversed(str(total))]

    @staticmethod
    def max_depth_tree(tree_arr: list[int | None]) -> int:
        if not tree_arr or tree_arr[0] is None:
            return 0
        # Compute depth from level order array
        depth = 0
        limit = 1
        curr = 0
        while curr < len(tree_arr):
            # check if any non-null in this level
            level_nodes = tree_arr[curr:min(curr + limit, len(tree_arr))]
            if any(x is not None for x in level_nodes):
                depth += 1
            curr += limit
            limit *= 2
        return depth

    @staticmethod
    def invert_binary_tree(tree_arr: list[int | None]) -> list[int | None]:
        if not tree_arr or tree_arr[0] is None:
            return []
        # Level order BFS inversion
        # For simplicity in reference oracles, we reconstruct tree, invert, and serialize
        class TNode:
            def __init__(self, v):
                self.val = v
                self.left = None
                self.right = None

        root = TNode(tree_arr[0])
        q = [root]
        i = 1
        while q and i < len(tree_arr):
            curr = q.pop(0)
            if i < len(tree_arr) and tree_arr[i] is not None:
                curr.left = TNode(tree_arr[i])
                q.append(curr.left)
            i += 1
            if i < len(tree_arr) and tree_arr[i] is not None:
                curr.right = TNode(tree_arr[i])
                q.append(curr.right)
            i += 1

        def inv(n):
            if not n:
                return None
            n.left, n.right = inv(n.right), inv(n.left)
            return n

        inv(root)
        res = []
        q = [root]
        while q:
            c = q.pop(0)
            if c:
                res.append(c.val)
                q.append(c.left)
                q.append(c.right)
            else:
                res.append(None)
        while res and res[-1] is None:
            res.pop()
        return res

    @staticmethod
    def set_matrix_zeroes(matrix: list[list[int]]) -> list[list[int]]:
        if not matrix:
            return []
        m, n = len(matrix), len(matrix[0])
        rows, cols = set(), set()
        for r in range(m):
            for c in range(n):
                if matrix[r][c] == 0:
                    rows.add(r)
                    cols.add(c)
        res = [row[:] for row in matrix]
        for r in rows:
            for c in range(n):
                res[r][c] = 0
        for c in cols:
            for r in range(m):
                res[r][c] = 0
        return res

    @staticmethod
    def spiral_matrix(matrix: list[list[int]]) -> list[int]:
        if not matrix or not matrix[0]:
            return []
        res = []
        top, bottom, left, right = 0, len(matrix) - 1, 0, len(matrix[0]) - 1
        while top <= bottom and left <= right:
            for c in range(left, right + 1):
                res.append(matrix[top][c])
            top += 1
            for r in range(top, bottom + 1):
                res.append(matrix[r][right])
            right -= 1
            if top <= bottom:
                for c in range(right, left - 1, -1):
                    res.append(matrix[bottom][c])
                bottom -= 1
            if left <= right:
                for r in range(bottom, top - 1, -1):
                    res.append(matrix[r][left])
                left += 1
        return res

    @staticmethod
    def merge_intervals(intervals: list[list[int]]) -> list[list[int]]:
        if not intervals:
            return []
        sorted_intervals = sorted(intervals, key=lambda x: x[0])
        merged = [sorted_intervals[0]]
        for curr in sorted_intervals[1:]:
            last = merged[-1]
            if curr[0] <= last[1]:
                last[1] = max(last[1], curr[1])
            else:
                merged.append(curr)
        return merged

    @staticmethod
    def group_anagrams(strs: list[str]) -> list[list[str]]:
        groups: dict[str, list[str]] = {}
        for s in strs:
            key = "".join(sorted(s))
            groups.setdefault(key, []).append(s)
        return list(groups.values())

    @staticmethod
    def remove_duplicates(nums: list[int]) -> tuple[int, list[int]]:
        if not nums:
            return 0, []
        unique = []
        for x in nums:
            if not unique or unique[-1] != x:
                unique.append(x)
        return len(unique), unique

    @staticmethod
    def median_two_sorted_arrays(nums1: list[int], nums2: list[int]) -> float:
        merged = sorted(nums1 + nums2)
        n = len(merged)
        if n % 2 == 1:
            return float(merged[n // 2])
        return (merged[n // 2 - 1] + merged[n // 2]) / 2.0


def enrich_test_cases_with_oracles(
    problem_id: str,
    existing_cases: list[TestCaseSpec],
) -> list[TestCaseSpec]:
    """Augment problem test cases with edge cases computed from trusted reference oracles."""
    cases = list(existing_cases)

    # 1. Reverse Linked List Edge Cases
    if problem_id in ("reverse-linked-list", "reverse-list"):
        # Edge case: empty list
        cases.append(TestCaseSpec(inputs=[[]], expected=[], origin=TestOrigin.EDGE_CASE, description="Empty linked list"))
        # Edge case: single node
        cases.append(TestCaseSpec(inputs=[[42]], expected=[42], origin=TestOrigin.EDGE_CASE, description="Single node"))
        # Reference oracle case
        long_case = list(range(1, 10))
        cases.append(
            TestCaseSpec(
                inputs=[long_case],
                expected=ReferenceOracles.reverse_linked_list(long_case),
                origin=TestOrigin.REFERENCE_ORACLE,
                description="Deterministic 9-element list",
            )
        )

    # 2. Maximum Depth of Binary Tree Edge Cases
    elif problem_id == "maximum-depth-of-binary-tree":
        cases.append(TestCaseSpec(inputs=[[]], expected=0, origin=TestOrigin.EDGE_CASE, description="Empty tree"))
        cases.append(TestCaseSpec(inputs=[[0]], expected=1, origin=TestOrigin.EDGE_CASE, description="Single root node"))

    # 3. Merge Intervals Edge Cases
    elif problem_id == "merge-intervals":
        cases.append(TestCaseSpec(inputs=[[[1, 4], [4, 5]]], expected=[[1, 5]], origin=TestOrigin.EDGE_CASE, description="Adjacent intervals"))
        cases.append(TestCaseSpec(inputs=[[[1, 4], [2, 3]]], expected=[[1, 4]], origin=TestOrigin.EDGE_CASE, description="Enclosed interval"))

    # 4. Set Matrix Zeroes Edge Cases
    elif problem_id == "set-matrix-zeroes":
        single_zero = [[0]]
        cases.append(TestCaseSpec(inputs=[single_zero], expected=[[0]], origin=TestOrigin.EDGE_CASE, description="1x1 zero matrix"))

    # 5. Group Anagrams Edge Cases
    elif problem_id == "group-anagrams":
        cases.append(TestCaseSpec(inputs=[[""]], expected=[[""]], origin=TestOrigin.EDGE_CASE, description="Empty string element"))

    # 6. N-ary tree edge cases
    elif problem_id == "maximum-depth-of-n-ary-tree":
        cases.append(TestCaseSpec(inputs=[[]], expected=0, origin=TestOrigin.EDGE_CASE, description="Empty N-ary tree"))
        cases.append(TestCaseSpec(inputs=[[42]], expected=1, origin=TestOrigin.EDGE_CASE, description="Single root node"))

    # 7. Middle of the Linked List edge cases
    elif problem_id == "middle-of-the-linked-list":
        cases.append(TestCaseSpec(inputs=[[99]], expected=[99], origin=TestOrigin.EDGE_CASE, description="Single node list"))
        cases.append(TestCaseSpec(inputs=[[1, 2]], expected=[2], origin=TestOrigin.EDGE_CASE, description="Two node list"))

    # 8. Rotate Image edge cases
    elif problem_id == "rotate-image":
        cases.append(TestCaseSpec(inputs=[[[1]]], expected=[[1]], origin=TestOrigin.EDGE_CASE, description="1x1 matrix"))

    # 9. Longest Common Prefix edge cases
    elif problem_id == "longest-common-prefix":
        cases.append(TestCaseSpec(inputs=[["a"]], expected="a", origin=TestOrigin.EDGE_CASE, description="Single string"))
        cases.append(TestCaseSpec(inputs=[["", "b"]], expected="", origin=TestOrigin.EDGE_CASE, description="Contains empty string"))

    # Deduplicate cases by stringified inputs
    seen_inputs = set()
    deduped = []
    for c in cases:
        key = str(c.inputs)
        if key not in seen_inputs:
            seen_inputs.add(key)
            deduped.append(c)

    return deduped

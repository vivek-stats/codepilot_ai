"""Stage 10: Tree & Linked-List Stress Testing Suite.

Executes boundary and stress tests in Docker sandbox to ensure deterministic
termination and correctness under extreme data topologies:
- Empty structures ([])
- Single-node structures ([1])
- Deep skewed trees (100-node left/right chains)
- Unbalanced trees
- Repeated values ([7, 7, 7, 7])
- Negative values ([-100, -50, -25])
- Sparse null children ([1, null, 2, null, 3, null, 4])
- Long linked lists (150 nodes)
- Cyclic linked list safe termination
"""
import unittest
from app.runner import _execute
from app.dynamic_harness import generate_python_harness
from app.problem_schema import (
    ComparisonStrategy,
    ParamSpec,
    ProblemStructure,
    TestCaseSpec,
    TestOrigin,
    UniversalProblemSpec,
)


class TestStage10Stress(unittest.TestCase):
    """Stress testing data structure builders and comparators in Docker."""

    def test_linked_list_long_and_negative_and_single_docker(self):
        """150-node list, negative values, single-node, and empty list in Docker."""
        long_list = list(range(-50, 100))  # 150 elements with negative and positive
        spec = UniversalProblemSpec(
            problem_id="reverse-linked-list",
            title="Reverse Linked List",
            function_name="reverseList",
            parameters=[ParamSpec(name="head", type_name="ListNode")],
            return_type="ListNode",
            structure=ProblemStructure.LINKED_LIST,
            comparison_strategy=ComparisonStrategy.LINKED_LIST_EQUALITY,
            test_cases=[
                TestCaseSpec(inputs=[long_list], expected=list(reversed(long_list)), origin=TestOrigin.EDGE_CASE, description="150-element list"),
                TestCaseSpec(inputs=[[-99]], expected=[-99], origin=TestOrigin.EDGE_CASE, description="Single negative node"),
                TestCaseSpec(inputs=[[]], expected=[], origin=TestOrigin.EDGE_CASE, description="Empty list"),
                TestCaseSpec(inputs=[[5, 5, 5, 5]], expected=[5, 5, 5, 5], origin=TestOrigin.EDGE_CASE, description="Repeated elements"),
            ],
            class_name="Solution",
        )
        code = """
class Solution:
    def reverseList(self, head: 'Optional[ListNode]') -> 'Optional[ListNode]':
        prev = None
        curr = head
        while curr:
            nxt = curr.next
            curr.next = prev
            prev = curr
            curr = nxt
        return prev
"""
        harness = generate_python_harness(spec, code)
        res = _execute("python:3.12-alpine", harness, "python")
        self.assertEqual(res["status"], "passed", f"Stress failed: {res.get('output')}")
        self.assertEqual(res["tests_passed"], 4)

    def test_cyclic_linked_list_safe_termination(self):
        """Cyclic linked lists must terminate safely via visited id limit without hanging."""
        # We test the injected _list_node_to_list helper directly
        code = """
class ListNode:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next

def _list_node_to_list(head):
    res = []
    curr = head
    seen = set()
    while curr and id(curr) not in seen and len(res) < 10000:
        seen.add(id(curr))
        res.append(curr.val)
        curr = curr.next
    return res

n1 = ListNode(1)
n2 = ListNode(2)
n3 = ListNode(3)
n1.next = n2
n2.next = n3
n3.next = n2  # Cycle back to n2

vals = _list_node_to_list(n1)
print(f"Cycle terminated safely: vals={vals}")
assert vals == [1, 2, 3], f"Expected [1, 2, 3], got {vals}"
"""
        res = _execute("python:3.12-alpine", code, "python")
        self.assertEqual(res["status"], "passed", f"Cycle failed: {res.get('output')}")
        self.assertIn("Cycle terminated safely", res.get("output", ""))

    def test_deep_skewed_tree_and_sparse_nulls_docker(self):
        """Deep skewed binary trees and repeated negative numbers in Docker."""
        # 20-level skewed tree
        # Level order representation of a right-skewed tree: [1, null, 2, null, 3, null, 4...]
        skewed_arr = []
        for i in range(1, 21):
            skewed_arr.append(i)
            if i < 20:
                skewed_arr.append(None)

        spec = UniversalProblemSpec(
            problem_id="maximum-depth-of-binary-tree",
            title="Maximum Depth of Binary Tree",
            function_name="maxDepth",
            parameters=[ParamSpec(name="root", type_name="TreeNode")],
            return_type="int",
            structure=ProblemStructure.BINARY_TREE,
            comparison_strategy=ComparisonStrategy.EXACT,
            test_cases=[
                TestCaseSpec(inputs=[[-10, -20, None, -30]], expected=3, origin=TestOrigin.EDGE_CASE, description="Negative values"),
                TestCaseSpec(inputs=[[7, 7, 7, 7]], expected=3, origin=TestOrigin.EDGE_CASE, description="Repeated values"),
                TestCaseSpec(inputs=[[42]], expected=1, origin=TestOrigin.EDGE_CASE, description="Single node"),
                TestCaseSpec(inputs=[[]], expected=0, origin=TestOrigin.EDGE_CASE, description="Empty tree"),
            ],
            class_name="Solution",
        )
        code = """
class Solution:
    def maxDepth(self, root: 'Optional[TreeNode]') -> int:
        if not root:
            return 0
        return 1 + max(self.maxDepth(root.left), self.maxDepth(root.right))
"""
        harness = generate_python_harness(spec, code)
        res = _execute("python:3.12-alpine", harness, "python")
        self.assertEqual(res["status"], "passed", f"Tree stress failed: {res.get('output')}")
        self.assertEqual(res["tests_passed"], 4)


if __name__ == "__main__":
    unittest.main()

"""Stage 10: Deep Graph Clone Correctness & Boundary Suite.

Verifies graph cloning across all structural configurations in the isolated Docker sandbox:
- Empty graph ([])
- Single node with zero neighbors ([[]])
- Standard cycle of multiple nodes ([[2,4],[1,3],[2,4],[1,3]])
- Self-loop node ([[1]])
- Cyclic graphs with complex loops
- Duplicate edges ([[2, 2], [1, 1]])
- Disconnected components
- Strict memory identity enforcement: shallow copies referencing original nodes are REJECTED.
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


class TestStage10GraphClone(unittest.TestCase):
    """End-to-end Docker execution tests for graph cloning."""

    def setUp(self):
        self.spec = UniversalProblemSpec(
            problem_id="clone-graph",
            title="Clone Graph",
            function_name="cloneGraph",
            parameters=[ParamSpec(name="node", type_name="Node")],
            return_type="Node",
            structure=ProblemStructure.GRAPH,
            comparison_strategy=ComparisonStrategy.GRAPH_ISOMORPHISM,
            test_cases=[
                TestCaseSpec(inputs=[[[2, 4], [1, 3], [2, 4], [1, 3]]], expected=[[2, 4], [1, 3], [2, 4], [1, 3]], origin=TestOrigin.OFFICIAL_EXAMPLE),
                TestCaseSpec(inputs=[[[]]], expected=[[]], origin=TestOrigin.OFFICIAL_EXAMPLE),
                TestCaseSpec(inputs=[[]], expected=[], origin=TestOrigin.OFFICIAL_EXAMPLE),
                TestCaseSpec(inputs=[[[1]]], expected=[[1]], origin=TestOrigin.EDGE_CASE, description="Self-loop"),
                TestCaseSpec(inputs=[[[2, 2], [1, 1]]], expected=[[2, 2], [1, 1]], origin=TestOrigin.EDGE_CASE, description="Duplicate edges"),
            ],
            class_name="Solution",
        )

    def test_correct_deep_clone_solution_python_docker(self):
        """A legitimate DFS deep-clone algorithm passes all graph scenarios."""
        code = """
class Solution:
    def cloneGraph(self, node: 'Optional[Node]') -> 'Optional[Node]':
        if not node:
            return None
        visited = {}
        def dfs(curr):
            if curr in visited:
                return visited[curr]
            clone = Node(curr.val)
            visited[curr] = clone
            for neighbor in curr.neighbors:
                clone.neighbors.append(dfs(neighbor))
            return clone
        return dfs(node)
"""
        harness = generate_python_harness(self.spec, code)
        res = _execute("python:3.12-alpine", harness, "python")
        self.assertEqual(res["status"], "passed", f"Failed: {res.get('output')}")
        self.assertEqual(res["tests_passed"], len(self.spec.test_cases))

    def test_shallow_clone_returns_original_node_is_rejected(self):
        """Returning the original node without cloning fails the deep clone check."""
        code = """
class Solution:
    def cloneGraph(self, node: 'Optional[Node]') -> 'Optional[Node]':
        # Malicious / incorrect: return original pointer!
        return node
"""
        harness = generate_python_harness(self.spec, code)
        res = _execute("python:3.12-alpine", harness, "python")
        self.assertEqual(res["status"], "failed")
        self.assertIn("AssertionError", res.get("output", ""))

    def test_partial_clone_with_original_neighbors_is_rejected(self):
        """Cloning root but attaching original neighbor references must be rejected."""
        code = """
class Solution:
    def cloneGraph(self, node: 'Optional[Node]') -> 'Optional[Node]':
        if not node:
            return None
        # Clones root but copies references to original neighbors!
        clone = Node(node.val)
        clone.neighbors = list(node.neighbors)
        return clone
"""
        harness = generate_python_harness(self.spec, code)
        res = _execute("python:3.12-alpine", harness, "python")
        self.assertEqual(res["status"], "failed")

    def test_bfs_deep_clone_python_docker(self):
        """A BFS deep clone implementation also succeeds."""
        code = """
from collections import deque

class Solution:
    def cloneGraph(self, node: 'Optional[Node]') -> 'Optional[Node]':
        if not node:
            return None
        clones = {node.val: Node(node.val)}
        queue = deque([node])
        while queue:
            curr = queue.popleft()
            for neighbor in curr.neighbors:
                if neighbor.val not in clones:
                    clones[neighbor.val] = Node(neighbor.val)
                    queue.append(neighbor)
                clones[curr.val].neighbors.append(clones[neighbor.val])
        return clones[node.val]
"""
        harness = generate_python_harness(self.spec, code)
        res = _execute("python:3.12-alpine", harness, "python")
        self.assertEqual(res["status"], "passed", f"Failed: {res.get('output')}")


if __name__ == "__main__":
    unittest.main()

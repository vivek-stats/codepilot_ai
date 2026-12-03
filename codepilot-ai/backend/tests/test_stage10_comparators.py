"""Stage 10: Rigorous Comparator Verification Suite.

Tests every comparator strategy across positive, negative, equivalent, mutated,
empty, and boundary conditions to ensure strict compliance with problem contracts.
"""
import unittest
from app.problem_schema import ComparisonStrategy
from app.comparators import Comparators


class TestStage10Comparators(unittest.TestCase):
    """Direct execution testing of all comparator logic across all strategies."""

    def _eval_python_comparator(self, strategy: ComparisonStrategy, got, expected, mutated_arg=None, tol=1e-5) -> bool:
        code = Comparators.python_comparator(strategy, float_tolerance=tol)
        # Structure helper stubs if needed
        local_scope = {
            "_list_node_to_list": lambda head: [head.val] if hasattr(head, "val") else list(head),
            "_tree_node_to_list": lambda root: [root.val] if hasattr(root, "val") else list(root),
            "_graph_to_adj": lambda n: [[2], [1]] if hasattr(n, "neighbors") else list(n),
        }
        exec(code, local_scope)
        return local_scope["_compare_results"](got, expected, mutated_arg)

    # -------------------------------------------------------------------------
    # 1. EXACT COMPARATOR
    # -------------------------------------------------------------------------
    def test_exact_comparator_matching(self):
        self.assertTrue(self._eval_python_comparator(ComparisonStrategy.EXACT, 42, 42))
        self.assertTrue(self._eval_python_comparator(ComparisonStrategy.EXACT, [1, 2, 3], [1, 2, 3]))
        self.assertTrue(self._eval_python_comparator(ComparisonStrategy.EXACT, "abc", "abc"))

    def test_exact_comparator_mismatches(self):
        self.assertFalse(self._eval_python_comparator(ComparisonStrategy.EXACT, 42, 43))
        self.assertFalse(self._eval_python_comparator(ComparisonStrategy.EXACT, [1, 2, 3], [1, 3, 2]))
        self.assertFalse(self._eval_python_comparator(ComparisonStrategy.EXACT, "abc", "abcd"))

    def test_exact_comparator_empty(self):
        self.assertTrue(self._eval_python_comparator(ComparisonStrategy.EXACT, [], []))
        self.assertTrue(self._eval_python_comparator(ComparisonStrategy.EXACT, "", ""))

    # -------------------------------------------------------------------------
    # 2. UNORDERED LIST COMPARATOR
    # -------------------------------------------------------------------------
    def test_unordered_list_equivalent_different_order(self):
        self.assertTrue(self._eval_python_comparator(ComparisonStrategy.UNORDERED_LIST, [1, 2], [2, 1]))
        self.assertTrue(self._eval_python_comparator(ComparisonStrategy.UNORDERED_LIST, [3, 1, 2], [1, 2, 3]))

    def test_unordered_list_mismatch(self):
        self.assertFalse(self._eval_python_comparator(ComparisonStrategy.UNORDERED_LIST, [1, 2, 3], [1, 2, 4]))
        self.assertFalse(self._eval_python_comparator(ComparisonStrategy.UNORDERED_LIST, [1, 2], [1, 2, 3]))

    # -------------------------------------------------------------------------
    # 3. UNORDERED MATRIX COMPARATOR (e.g. Group Anagrams, Subsets)
    # -------------------------------------------------------------------------
    def test_unordered_matrix_equivalent_permutations(self):
        got = [["eat", "tea", "ate"], ["tan", "nat"], ["bat"]]
        expected = [["bat"], ["nat", "tan"], ["ate", "eat", "tea"]]
        self.assertTrue(self._eval_python_comparator(ComparisonStrategy.UNORDERED_MATRIX, got, expected))

    def test_unordered_matrix_mismatch(self):
        got = [["eat", "tea"], ["tan", "nat"]]
        expected = [["eat", "tea"], ["tan", "bat"]]
        self.assertFalse(self._eval_python_comparator(ComparisonStrategy.UNORDERED_MATRIX, got, expected))

    def test_unordered_matrix_empty(self):
        self.assertTrue(self._eval_python_comparator(ComparisonStrategy.UNORDERED_MATRIX, [], []))
        self.assertTrue(self._eval_python_comparator(ComparisonStrategy.UNORDERED_MATRIX, [[]], [[]]))

    # -------------------------------------------------------------------------
    # 4. FLOAT TOLERANCE COMPARATOR
    # -------------------------------------------------------------------------
    def test_float_tolerance_within_epsilon(self):
        self.assertTrue(self._eval_python_comparator(ComparisonStrategy.FLOAT_TOLERANCE, 2.500001, 2.5, tol=1e-5))
        self.assertTrue(self._eval_python_comparator(ComparisonStrategy.FLOAT_TOLERANCE, 2.499999, 2.5, tol=1e-5))
        self.assertTrue(self._eval_python_comparator(ComparisonStrategy.FLOAT_TOLERANCE, 0.0, 0.0, tol=1e-5))

    def test_float_tolerance_outside_epsilon(self):
        self.assertFalse(self._eval_python_comparator(ComparisonStrategy.FLOAT_TOLERANCE, 2.51, 2.5, tol=1e-5))
        self.assertFalse(self._eval_python_comparator(ComparisonStrategy.FLOAT_TOLERANCE, 2.50002, 2.5, tol=1e-5))

    # -------------------------------------------------------------------------
    # 5. IN-PLACE MUTATION COMPARATOR (Set Matrix Zeroes, Rotate Image)
    # -------------------------------------------------------------------------
    def test_in_place_mutation_success(self):
        mutated = [[1, 0], [0, 0]]
        expected = [[1, 0], [0, 0]]
        self.assertTrue(self._eval_python_comparator(ComparisonStrategy.IN_PLACE_MUTATION, got=None, expected=expected, mutated_arg=mutated))

    def test_in_place_mutation_failure(self):
        mutated = [[1, 1], [0, 0]]
        expected = [[1, 0], [0, 0]]
        self.assertFalse(self._eval_python_comparator(ComparisonStrategy.IN_PLACE_MUTATION, got=None, expected=expected, mutated_arg=mutated))

    # -------------------------------------------------------------------------
    # 6. IN-PLACE SLICE COMPARATOR (Remove Duplicates)
    # -------------------------------------------------------------------------
    def test_in_place_slice_valid_k_and_prefix(self):
        mutated_nums = [1, 2, 2, 3]  # prefix [1, 2] is correct
        expected_slice = [1, 2]
        self.assertTrue(self._eval_python_comparator(ComparisonStrategy.IN_PLACE_SLICE, got=2, expected=expected_slice, mutated_arg=mutated_nums))

    def test_in_place_slice_wrong_k(self):
        mutated_nums = [1, 2, 3]
        expected_slice = [1, 2]
        # Return k=3 but expected length is 2
        self.assertFalse(self._eval_python_comparator(ComparisonStrategy.IN_PLACE_SLICE, got=3, expected=expected_slice, mutated_arg=mutated_nums))

    def test_in_place_slice_wrong_prefix_elements(self):
        mutated_nums = [1, 3, 2]
        expected_slice = [1, 2]
        self.assertFalse(self._eval_python_comparator(ComparisonStrategy.IN_PLACE_SLICE, got=2, expected=expected_slice, mutated_arg=mutated_nums))

    # -------------------------------------------------------------------------
    # 7. LINKED LIST EQUALITY COMPARATOR
    # -------------------------------------------------------------------------
    def test_linked_list_empty_normalization(self):
        # Empty list represented as None vs []
        self.assertTrue(self._eval_python_comparator(ComparisonStrategy.LINKED_LIST_EQUALITY, got=None, expected=[]))
        self.assertTrue(self._eval_python_comparator(ComparisonStrategy.LINKED_LIST_EQUALITY, got=[], expected=None))

    def test_linked_list_matching_values(self):
        self.assertTrue(self._eval_python_comparator(ComparisonStrategy.LINKED_LIST_EQUALITY, got=[1, 2, 3], expected=[1, 2, 3]))

    def test_linked_list_mismatched_values(self):
        self.assertFalse(self._eval_python_comparator(ComparisonStrategy.LINKED_LIST_EQUALITY, got=[1, 2, 3], expected=[1, 2, 4]))

    # -------------------------------------------------------------------------
    # 8. TREE EQUALITY COMPARATOR
    # -------------------------------------------------------------------------
    def test_tree_equality_empty_normalization(self):
        self.assertTrue(self._eval_python_comparator(ComparisonStrategy.TREE_EQUALITY, got=None, expected=[]))
        self.assertTrue(self._eval_python_comparator(ComparisonStrategy.TREE_EQUALITY, got=[], expected=[]))

    def test_tree_equality_matching(self):
        self.assertTrue(self._eval_python_comparator(ComparisonStrategy.TREE_EQUALITY, got=[1, 2, 3], expected=[1, 2, 3]))

    # -------------------------------------------------------------------------
    # 9. GRAPH ISOMORPHISM & DEEP CLONE COMPARATOR
    # -------------------------------------------------------------------------
    def test_graph_isomorphism_empty(self):
        self.assertTrue(self._eval_python_comparator(ComparisonStrategy.GRAPH_ISOMORPHISM, got=None, expected=[]))

    def test_graph_isomorphism_shallow_copy_rejection(self):
        class MockNode:
            def __init__(self, val):
                self.val = val
                self.neighbors = []

        orig = MockNode(1)
        # Returning original node reference must fail deep clone check
        self.assertFalse(self._eval_python_comparator(ComparisonStrategy.GRAPH_ISOMORPHISM, got=orig, expected=[[]], mutated_arg=orig))

    def test_graph_isomorphism_deep_copy_success(self):
        class MockNode:
            def __init__(self, val):
                self.val = val
                self.neighbors = []

        orig = MockNode(1)
        cloned = MockNode(1)
        code = Comparators.python_comparator(ComparisonStrategy.GRAPH_ISOMORPHISM)
        scope = {"_graph_to_adj": lambda n: [[]]}
        exec(code, scope)
        self.assertTrue(scope["_compare_results"](cloned, [[]], mutated_arg=orig))


if __name__ == "__main__":
    unittest.main()

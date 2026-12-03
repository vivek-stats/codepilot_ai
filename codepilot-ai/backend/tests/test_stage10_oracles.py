"""Stage 10: Reference Oracle Integrity & Mathematical Verification Suite.

Audits every independent reference oracle algorithm against known mathematical truths
and boundary conditions, verifying test provenance and ensuring reference failures
can never produce false passes.
"""
import unittest
from app.reference_oracles import ReferenceOracles, enrich_test_cases_with_oracles
from app.problem_schema import TestCaseSpec, TestOrigin


class TestStage10Oracles(unittest.TestCase):
    """Rigorous audit of reference oracle implementations."""

    def test_linked_list_oracle(self):
        self.assertEqual(ReferenceOracles.reverse_linked_list([1, 2, 3, 4, 5]), [5, 4, 3, 2, 1])
        self.assertEqual(ReferenceOracles.reverse_linked_list([]), [])
        self.assertEqual(ReferenceOracles.reverse_linked_list([42]), [42])

    def test_merge_two_sorted_lists_oracle(self):
        self.assertEqual(ReferenceOracles.merge_two_sorted_lists([1, 2, 4], [1, 3, 4]), [1, 1, 2, 3, 4, 4])
        self.assertEqual(ReferenceOracles.merge_two_sorted_lists([], []), [])
        self.assertEqual(ReferenceOracles.merge_two_sorted_lists([-5, 0], [-2, 3]), [-5, -2, 0, 3])

    def test_add_two_numbers_oracle(self):
        # 342 + 465 = 807 -> [7, 0, 8]
        self.assertEqual(ReferenceOracles.add_two_numbers([2, 4, 3], [5, 6, 4]), [7, 0, 8])
        # 0 + 0 = 0 -> [0]
        self.assertEqual(ReferenceOracles.add_two_numbers([0], [0]), [0])

    def test_max_depth_nary_tree_oracle(self):
        # [1, null, 3, 2, 4, null, 5, 6] -> 3
        tree = [1, None, 3, 2, 4, None, 5, 6]
        self.assertEqual(ReferenceOracles.max_depth_nary_tree(tree), 3)
        self.assertEqual(ReferenceOracles.max_depth_nary_tree([]), 0)
        self.assertEqual(ReferenceOracles.max_depth_nary_tree([1]), 1)

    def test_middle_node_oracle(self):
        self.assertEqual(ReferenceOracles.middle_node([1, 2, 3, 4, 5]), [3, 4, 5])
        self.assertEqual(ReferenceOracles.middle_node([1, 2, 3, 4, 5, 6]), [4, 5, 6])
        self.assertEqual(ReferenceOracles.middle_node([1]), [1])
        self.assertEqual(ReferenceOracles.middle_node([]), [])

    def test_remove_nth_from_end_oracle(self):
        self.assertEqual(ReferenceOracles.remove_nth_from_end([1, 2, 3, 4, 5], 2), [1, 2, 3, 5])
        self.assertEqual(ReferenceOracles.remove_nth_from_end([1], 1), [])
        self.assertEqual(ReferenceOracles.remove_nth_from_end([1, 2], 1), [1])
        self.assertEqual(ReferenceOracles.remove_nth_from_end([1, 2], 2), [2])

    def test_diameter_of_binary_tree_oracle(self):
        # [1, 2, 3, 4, 5] -> path 4-2-1-3 or 5-2-1-3 has length 3
        self.assertEqual(ReferenceOracles.diameter_of_binary_tree([1, 2, 3, 4, 5]), 3)
        self.assertEqual(ReferenceOracles.diameter_of_binary_tree([1, 2]), 1)
        self.assertEqual(ReferenceOracles.diameter_of_binary_tree([]), 0)

    def test_is_symmetric_tree_oracle(self):
        self.assertTrue(ReferenceOracles.is_symmetric_tree([1, 2, 2, 3, 4, 4, 3]))
        self.assertFalse(ReferenceOracles.is_symmetric_tree([1, 2, 2, None, 3, None, 3]))
        self.assertTrue(ReferenceOracles.is_symmetric_tree([]))

    def test_insert_interval_oracle(self):
        self.assertEqual(ReferenceOracles.insert_interval([[1, 3], [6, 9]], [2, 5]), [[1, 5], [6, 9]])
        self.assertEqual(
            ReferenceOracles.insert_interval([[1, 2], [3, 5], [6, 7], [8, 10], [12, 16]], [4, 8]),
            [[1, 2], [3, 10], [12, 16]],
        )
        self.assertEqual(ReferenceOracles.insert_interval([], [5, 7]), [[5, 7]])

    def test_rotate_image_oracle(self):
        m = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
        expected = [[7, 4, 1], [8, 5, 2], [9, 6, 3]]
        self.assertEqual(ReferenceOracles.rotate_image(m), expected)
        self.assertEqual(ReferenceOracles.rotate_image([[1]]), [[1]])

    def test_house_robber_oracle(self):
        self.assertEqual(ReferenceOracles.house_robber([1, 2, 3, 1]), 4)
        self.assertEqual(ReferenceOracles.house_robber([2, 7, 9, 3, 1]), 12)
        self.assertEqual(ReferenceOracles.house_robber([0]), 0)

    def test_longest_common_prefix_oracle(self):
        self.assertEqual(ReferenceOracles.longest_common_prefix(["flower", "flow", "flight"]), "fl")
        self.assertEqual(ReferenceOracles.longest_common_prefix(["dog", "racecar", "car"]), "")
        self.assertEqual(ReferenceOracles.longest_common_prefix([]), "")

    def test_min_subarray_len_oracle(self):
        self.assertEqual(ReferenceOracles.min_subarray_len(7, [2, 3, 1, 2, 4, 3]), 2)
        self.assertEqual(ReferenceOracles.min_subarray_len(4, [1, 4, 4]), 1)
        self.assertEqual(ReferenceOracles.min_subarray_len(11, [1, 1, 1, 1, 1, 1, 1, 1]), 0)

    def test_enrichment_preserves_provenance(self):
        cases = [TestCaseSpec(inputs=[[1, 2, 3]], expected=[3, 2, 1], origin=TestOrigin.OFFICIAL_EXAMPLE)]
        enriched = enrich_test_cases_with_oracles("reverse-linked-list", cases)
        self.assertGreater(len(enriched), len(cases))
        origins = {c.origin for c in enriched}
        self.assertIn(TestOrigin.OFFICIAL_EXAMPLE, origins)
        self.assertIn(TestOrigin.EDGE_CASE, origins)
        self.assertIn(TestOrigin.REFERENCE_ORACLE, origins)


if __name__ == "__main__":
    unittest.main()

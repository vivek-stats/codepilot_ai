"""Unit tests for Stage 11 Robust LLM Code Extractor."""
import unittest
from app.code_extractor import (
    extract_solution_payload,
    sanitize_json_escapes,
    extract_code_field_regex,
    extract_markdown_code_blocks,
    extract_raw_solution_class,
    validate_code_structure,
)


class TestStage11CodeExtractor(unittest.TestCase):
    def test_strict_valid_json(self):
        raw = '''{
  "code": "class Solution:\\n    def twoSum(self, nums: List[int], target: int) -> List[int]:\\n        return [0, 1]",
  "approach": "Hash map",
  "time_complexity": "O(n)",
  "space_complexity": "O(n)"
}'''
        res = extract_solution_payload(raw, "python", "twoSum")
        self.assertTrue(res["success"])
        self.assertEqual(res["extraction_method"], "strict_json")
        self.assertIn("class Solution", res["code"])

    def test_json_with_invalid_escape_sequence(self):
        # Reproduces group-anagrams failure: \' in JSON string
        raw = '{"code": "class Solution:\\n    def groupAnagrams(self, strs: List[str]):\\n        s = \\\'\\\'.join(sorted(strs[0]))\\n        return [[s]]", "approach": "sort", "time_complexity": "O(n)", "space_complexity": "O(n)"}'
        res = extract_solution_payload(raw, "python", "groupAnagrams")
        self.assertTrue(res["success"])
        self.assertIn("class Solution", res["code"])

    def test_json_with_trailing_comma(self):
        raw = '''{
  "code": "class Solution:\\n    def maxDepth(self, root):\\n        return 1",
  "approach": "DFS",
  "time_complexity": "O(n)",
  "space_complexity": "O(h)",
}'''
        res = extract_solution_payload(raw, "python", "maxDepth")
        self.assertTrue(res["success"])
        self.assertIn("class Solution", res["code"])

    def test_json_with_unescaped_quotes_in_subsequent_fields(self):
        # Reproduces longest-common-prefix failure: unescaped quote in time_complexity
        raw = '''{
  "code": "class Solution:\\n    def longestCommonPrefix(self, strs: List[str]) -> str:\\n        return \\"\\"",
  "approach": "Prefix matching",
  "time_complexity": "O(S)", where S is total characters",
  "space_complexity": "O(1)"
}'''
        res = extract_solution_payload(raw, "python", "longestCommonPrefix")
        self.assertTrue(res["success"])
        self.assertIn("class Solution", res["code"])

    def test_markdown_fenced_code(self):
        raw = '''Here is the solution to your problem:
```python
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
```
Hope this is helpful!'''
        res = extract_solution_payload(raw, "python", "reverseList")
        self.assertTrue(res["success"])
        self.assertEqual(res["extraction_method"], "markdown_fence")
        self.assertIn("class Solution", res["code"])

    def test_raw_solution_text_without_fences(self):
        raw = '''Sure! The solution in Python:

class Solution:
    def climbStairs(self, n: int) -> int:
        a, b = 1, 1
        for _ in range(n - 1):
            a, b = b, a + b
        return b

### Complexity
- Time: O(n)
- Space: O(1)'''
        res = extract_solution_payload(raw, "python", "climbStairs")
        self.assertTrue(res["success"])
        self.assertEqual(res["extraction_method"], "raw_solution_scan")
        self.assertIn("class Solution", res["code"])

    def test_malformed_syntax_rejected(self):
        raw = '''class Solution:
    def broken(self:
        return 1
'''
        res = extract_solution_payload(raw, "python", "broken")
        self.assertFalse(res["success"])
        self.assertEqual(res["extraction_method"], "failed")

    def test_missing_expected_method_rejected(self):
        raw = '''class Solution:
    def wrongMethod(self, x: int) -> int:
        return x
'''
        res = extract_solution_payload(raw, "python", "expectedMethod")
        self.assertFalse(res["success"])


if __name__ == "__main__":
    unittest.main()

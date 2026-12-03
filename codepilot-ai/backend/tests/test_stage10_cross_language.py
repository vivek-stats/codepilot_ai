"""Stage 10: Full Cross-Language Universal Execution Verification Suite.

Validates the compatibility matrix through real Docker container execution across
all 4 supported languages (Python, Java, C++, TypeScript) for all LeetCode data structures:
- Linked lists (ListNode)
- Binary trees (TreeNode)
- N-ary trees (Node with children)
- Graphs (Node with neighbors & deep clone validation)
- In-place matrices (void return, 2D in-place mutation)
- In-place arrays (k returned, prefix slice verified)
- Intervals (nested intervals)
- Unordered collections (multiset equivalence)
- Floating-point tolerances (epsilon <= 1e-5)
"""
import unittest
from app.runner import _harness, _execute, validate_solutions
from app.catalog import get_problem


class TestStage10CrossLanguage(unittest.TestCase):
    """End-to-end multi-language verification in isolated Docker containers."""

    # -------------------------------------------------------------------------
    # 1. LINKED LISTS (ListNode)
    # -------------------------------------------------------------------------
    def test_linked_list_all_languages(self):
        prob = get_problem("reverse-linked-list")
        solutions = {
            "python": {
                "code": """
class Solution:
    def reverseList(self, head: Optional[ListNode]) -> Optional[ListNode]:
        prev, curr = None, head
        while curr:
            nxt = curr.next
            curr.next = prev
            prev = curr
            curr = nxt
        return prev
"""
            },
            "java": {
                "code": """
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
            },
            "cpp": {
                "code": """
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
            },
            "typescript": {
                "code": """
class Solution {
    reverseList(head: ListNode | null): ListNode | null {
        let prev: ListNode | null = null;
        let curr: ListNode | null = head;
        while (curr !== null) {
            const next: ListNode | null = curr.next;
            curr.next = prev;
            prev = curr;
            curr = next;
        }
        return prev;
    }
}
"""
            },
        }
        res = validate_solutions(prob, solutions)
        self.assertEqual(res["status"], "passed", f"Linked list failed: {res}")
        for lang in ("python", "java", "cpp", "typescript"):
            self.assertEqual(res["languages"][lang]["status"], "passed", f"{lang} failed: {res['languages'][lang].get('output')}")

    # -------------------------------------------------------------------------
    # 2. BINARY TREES (TreeNode)
    # -------------------------------------------------------------------------
    def test_binary_tree_all_languages(self):
        prob = get_problem("maximum-depth-of-binary-tree")
        solutions = {
            "python": {
                "code": """
class Solution:
    def maxDepth(self, root: Optional[TreeNode]) -> int:
        if not root:
            return 0
        return 1 + max(self.maxDepth(root.left), self.maxDepth(root.right))
"""
            },
            "java": {
                "code": """
class Solution {
    public int maxDepth(TreeNode root) {
        if (root == null) return 0;
        return 1 + Math.max(maxDepth(root.left), maxDepth(root.right));
    }
}
"""
            },
            "cpp": {
                "code": """
class Solution {
public:
    int maxDepth(TreeNode* root) {
        if (!root) return 0;
        return 1 + max(maxDepth(root->left), maxDepth(root->right));
    }
};
"""
            },
            "typescript": {
                "code": """
class Solution {
    maxDepth(root: TreeNode | null): number {
        if (!root) return 0;
        return 1 + Math.max(this.maxDepth(root.left), this.maxDepth(root.right));
    }
}
"""
            },
        }
        res = validate_solutions(prob, solutions)
        self.assertEqual(res["status"], "passed", f"Binary tree failed: {res}")
        for lang in ("python", "java", "cpp", "typescript"):
            self.assertEqual(res["languages"][lang]["status"], "passed", f"{lang} failed: {res['languages'][lang].get('output')}")

    # -------------------------------------------------------------------------
    # 3. N-ARY TREES (Node with children)
    # -------------------------------------------------------------------------
    def test_nary_tree_all_languages(self):
        prob = get_problem("maximum-depth-of-n-ary-tree")
        solutions = {
            "python": {
                "code": """
class Solution:
    def maxDepth(self, root: 'Optional[Node]') -> int:
        if not root:
            return 0
        if not root.children:
            return 1
        return 1 + max(self.maxDepth(c) for c in root.children)
"""
            },
            "java": {
                "code": """
class Solution {
    public int maxDepth(Node root) {
        if (root == null) return 0;
        if (root.children == null || root.children.isEmpty()) return 1;
        int m = 0;
        for (Node c : root.children) {
            m = Math.max(m, maxDepth(c));
        }
        return 1 + m;
    }
}
"""
            },
            "cpp": {
                "code": """
class Solution {
public:
    int maxDepth(Node* root) {
        if (!root) return 0;
        if (root->children.empty()) return 1;
        int m = 0;
        for (Node* c : root->children) {
            m = max(m, maxDepth(c));
        }
        return 1 + m;
    }
};
"""
            },
            "typescript": {
                "code": """
class Solution {
    maxDepth(root: Node | null): number {
        if (!root) return 0;
        if (!root.children || root.children.length === 0) return 1;
        let m = 0;
        for (const c of root.children) {
            m = Math.max(m, this.maxDepth(c));
        }
        return 1 + m;
    }
}
"""
            },
        }
        res = validate_solutions(prob, solutions)
        self.assertEqual(res["status"], "passed", f"N-ary tree failed: {res}")
        for lang in ("python", "java", "cpp", "typescript"):
            self.assertEqual(res["languages"][lang]["status"], "passed", f"{lang} failed: {res['languages'][lang].get('output')}")

    # -------------------------------------------------------------------------
    # 4. GRAPHS (Clone Graph)
    # -------------------------------------------------------------------------
    def test_graph_clone_all_languages(self):
        prob = get_problem("clone-graph")
        solutions = {
            "python": {
                "code": """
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
            },
            "java": {
                "code": """
class Solution {
    private Map<Node, Node> visited = new HashMap<>();

    public Node cloneGraph(Node node) {
        if (node == null) return null;
        if (visited.containsKey(node)) return visited.get(node);

        Node clone = new Node(node.val);
        visited.put(node, clone);
        for (Node neighbor : node.neighbors) {
            clone.neighbors.add(cloneGraph(neighbor));
        }
        return clone;
    }
}
"""
            },
            "cpp": {
                "code": """
class Solution {
private:
    unordered_map<Node*, Node*> visited;
public:
    Node* cloneGraph(Node* node) {
        if (!node) return nullptr;
        if (visited.count(node)) return visited[node];

        Node* clone = new Node(node->val);
        visited[node] = clone;
        for (Node* neighbor : node->neighbors) {
            clone->neighbors.push_back(cloneGraph(neighbor));
        }
        return clone;
    }
};
"""
            },
            "typescript": {
                "code": """
class Solution {
    private visited = new Map<Node, Node>();

    cloneGraph(node: Node | null): Node | null {
        if (!node) return null;
        if (this.visited.has(node)) return this.visited.get(node)!;

        const clone = new Node(node.val);
        this.visited.set(node, clone);
        for (const neighbor of node.neighbors) {
            clone.neighbors.push(this.cloneGraph(neighbor)!);
        }
        return clone;
    }
}
"""
            },
        }
        res = validate_solutions(prob, solutions)
        self.assertEqual(res["status"], "passed", f"Graph clone failed: {res}")
        for lang in ("python", "java", "cpp", "typescript"):
            self.assertEqual(res["languages"][lang]["status"], "passed", f"{lang} failed: {res['languages'][lang].get('output')}")

    # -------------------------------------------------------------------------
    # 5. IN-PLACE MATRICES (Rotate Image / Set Matrix Zeroes)
    # -------------------------------------------------------------------------
    def test_in_place_matrix_all_languages(self):
        prob = get_problem("rotate-image")
        solutions = {
            "python": {
                "code": """
class Solution:
    def rotate(self, matrix: List[List[int]]) -> None:
        n = len(matrix)
        for i in range(n):
            for j in range(i, n):
                matrix[i][j], matrix[j][i] = matrix[j][i], matrix[i][j]
        for i in range(n):
            matrix[i].reverse()
"""
            },
            "java": {
                "code": """
class Solution {
    public void rotate(int[][] matrix) {
        int n = matrix.length;
        for (int i = 0; i < n; i++) {
            for (int j = i; j < n; j++) {
                int temp = matrix[i][j];
                matrix[i][j] = matrix[j][i];
                matrix[j][i] = temp;
            }
        }
        for (int i = 0; i < n; i++) {
            for (int j = 0; j < n / 2; j++) {
                int temp = matrix[i][j];
                matrix[i][j] = matrix[i][n - 1 - j];
                matrix[i][n - 1 - j] = temp;
            }
        }
    }
}
"""
            },
            "cpp": {
                "code": """
class Solution {
public:
    void rotate(vector<vector<int>>& matrix) {
        int n = matrix.size();
        for (int i = 0; i < n; i++) {
            for (int j = i; j < n; j++) {
                swap(matrix[i][j], matrix[j][i]);
            }
        }
        for (int i = 0; i < n; i++) {
            reverse(matrix[i].begin(), matrix[i].end());
        }
    }
};
"""
            },
            "typescript": {
                "code": """
class Solution {
    rotate(matrix: number[][]): void {
        const n = matrix.length;
        for (let i = 0; i < n; i++) {
            for (let j = i; j < n; j++) {
                const temp = matrix[i][j];
                matrix[i][j] = matrix[j][i];
                matrix[j][i] = temp;
            }
        }
        for (let i = 0; i < n; i++) {
            matrix[i].reverse();
        }
    }
}
"""
            },
        }
        res = validate_solutions(prob, solutions)
        self.assertEqual(res["status"], "passed", f"Rotate image failed: {res}")
        for lang in ("python", "java", "cpp", "typescript"):
            self.assertEqual(res["languages"][lang]["status"], "passed", f"{lang} failed: {res['languages'][lang].get('output')}")

    # -------------------------------------------------------------------------
    # 6. IN-PLACE ARRAYS (Remove Duplicates)
    # -------------------------------------------------------------------------
    def test_in_place_array_all_languages(self):
        prob = get_problem("remove-duplicates-from-sorted-array")
        solutions = {
            "python": {
                "code": """
class Solution:
    def removeDuplicates(self, nums: List[int]) -> int:
        if not nums:
            return 0
        k = 1
        for i in range(1, len(nums)):
            if nums[i] != nums[k - 1]:
                nums[k] = nums[i]
                k += 1
        return k
"""
            },
            "java": {
                "code": """
class Solution {
    public int removeDuplicates(int[] nums) {
        if (nums.length == 0) return 0;
        int k = 1;
        for (int i = 1; i < nums.length; i++) {
            if (nums[i] != nums[k - 1]) {
                nums[k] = nums[i];
                k++;
            }
        }
        return k;
    }
}
"""
            },
            "cpp": {
                "code": """
class Solution {
public:
    int removeDuplicates(vector<int>& nums) {
        if (nums.empty()) return 0;
        int k = 1;
        for (size_t i = 1; i < nums.size(); i++) {
            if (nums[i] != nums[k - 1]) {
                nums[k] = nums[i];
                k++;
            }
        }
        return k;
    }
};
"""
            },
            "typescript": {
                "code": """
class Solution {
    removeDuplicates(nums: number[]): number {
        if (nums.length === 0) return 0;
        let k = 1;
        for (let i = 1; i < nums.length; i++) {
            if (nums[i] !== nums[k - 1]) {
                nums[k] = nums[i];
                k++;
            }
        }
        return k;
    }
}
"""
            },
        }
        res = validate_solutions(prob, solutions)
        self.assertEqual(res["status"], "passed", f"Remove duplicates failed: {res}")
        for lang in ("python", "java", "cpp", "typescript"):
            self.assertEqual(res["languages"][lang]["status"], "passed", f"{lang} failed: {res['languages'][lang].get('output')}")

    # -------------------------------------------------------------------------
    # 7. INTERVALS (Merge Intervals)
    # -------------------------------------------------------------------------
    def test_intervals_all_languages(self):
        prob = get_problem("merge-intervals")
        solutions = {
            "python": {
                "code": """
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
            },
            "java": {
                "code": """
class Solution {
    public int[][] merge(int[][] intervals) {
        Arrays.sort(intervals, (a, b) -> Integer.compare(a[0], b[0]));
        List<int[]> res = new ArrayList<>();
        for (int[] interval : intervals) {
            if (res.isEmpty() || res.get(res.size() - 1)[1] < interval[0]) {
                res.add(interval.clone());
            } else {
                res.get(res.size() - 1)[1] = Math.max(res.get(res.size() - 1)[1], interval[1]);
            }
        }
        return res.toArray(new int[res.size()][]);
    }
}
"""
            },
            "cpp": {
                "code": """
class Solution {
public:
    vector<vector<int>> merge(vector<vector<int>>& intervals) {
        sort(intervals.begin(), intervals.end());
        vector<vector<int>> merged;
        for (auto& interval : intervals) {
            if (merged.empty() || merged.back()[1] < interval[0]) {
                merged.push_back(interval);
            } else {
                merged.back()[1] = max(merged.back()[1], interval[1]);
            }
        }
        return merged;
    }
};
"""
            },
            "typescript": {
                "code": """
class Solution {
    merge(intervals: number[][]): number[][] {
        intervals.sort((a, b) => a[0] - b[0]);
        const merged: number[][] = [];
        for (const interval of intervals) {
            if (merged.length === 0 || merged[merged.length - 1][1] < interval[0]) {
                merged.push([...interval]);
            } else {
                merged[merged.length - 1][1] = Math.max(merged[merged.length - 1][1], interval[1]);
            }
        }
        return merged;
    }
}
"""
            },
        }
        res = validate_solutions(prob, solutions)
        self.assertEqual(res["status"], "passed", f"Merge intervals failed: {res}")
        for lang in ("python", "java", "cpp", "typescript"):
            self.assertEqual(res["languages"][lang]["status"], "passed", f"{lang} failed: {res['languages'][lang].get('output')}")

    # -------------------------------------------------------------------------
    # 8. FLOATING POINT (Median of Two Sorted Arrays)
    # -------------------------------------------------------------------------
    def test_float_tolerance_all_languages(self):
        prob = get_problem("median-of-two-sorted-arrays")
        solutions = {
            "python": {
                "code": """
class Solution:
    def findMedianSortedArrays(self, nums1: List[int], nums2: List[int]) -> float:
        merged = sorted(nums1 + nums2)
        n = len(merged)
        if n % 2 == 1:
            return float(merged[n // 2])
        return (merged[n // 2 - 1] + merged[n // 2]) / 2.0
"""
            },
            "java": {
                "code": """
class Solution {
    public double findMedianSortedArrays(int[] nums1, int[] nums2) {
        int[] m = new int[nums1.length + nums2.length];
        System.arraycopy(nums1, 0, m, 0, nums1.length);
        System.arraycopy(nums2, 0, m, nums1.length, nums2.length);
        Arrays.sort(m);
        int n = m.length;
        if (n % 2 == 1) return (double) m[n / 2];
        return ((double) m[n / 2 - 1] + (double) m[n / 2]) / 2.0;
    }
}
"""
            },
            "cpp": {
                "code": """
class Solution {
public:
    double findMedianSortedArrays(vector<int>& nums1, vector<int>& nums2) {
        vector<int> m = nums1;
        m.insert(m.end(), nums2.begin(), nums2.end());
        sort(m.begin(), m.end());
        int n = m.size();
        if (n % 2 == 1) return (double)m[n / 2];
        return ((double)m[n / 2 - 1] + (double)m[n / 2]) / 2.0;
    }
};
"""
            },
            "typescript": {
                "code": """
class Solution {
    findMedianSortedArrays(nums1: number[], nums2: number[]): number {
        const m = nums1.concat(nums2).sort((a, b) => a - b);
        const n = m.length;
        if (n % 2 === 1) return m[Math.floor(n / 2)];
        return (m[n / 2 - 1] + m[n / 2]) / 2.0;
    }
}
"""
            },
        }
        res = validate_solutions(prob, solutions)
        self.assertEqual(res["status"], "passed", f"Median failed: {res}")
        for lang in ("python", "java", "cpp", "typescript"):
            self.assertEqual(res["languages"][lang]["status"], "passed", f"{lang} failed: {res['languages'][lang].get('output')}")


if __name__ == "__main__":
    unittest.main()

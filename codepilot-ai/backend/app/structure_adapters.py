"""Data Structure Adapters for CodePilot AI Stage 9.

Generates reusable, production-tested boilerplate and serialization routines
for Linked Lists (ListNode), Binary Trees (TreeNode), N-ary Trees, and Graphs (Node)
across Python, Java, C++, and TypeScript.
"""
from __future__ import annotations


class StructureAdapters:
    """Provides boilerplate code injection for LeetCode complex data structures."""

    # -------------------------------------------------------------------------
    # PYTHON ADAPTERS
    # -------------------------------------------------------------------------
    @staticmethod
    def python_definitions() -> str:
        return """
# --- CodePilot AI Standard Data Structure Definitions ---
class ListNode:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next

class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right

class Node:
    def __init__(self, val=0, children=None, neighbors=None):
        self.val = val
        self.children = children if children is not None else []
        self.neighbors = neighbors if neighbors is not None else []

def _build_list_node(arr):
    if not arr:
        return None
    dummy = ListNode(0)
    curr = dummy
    for x in arr:
        curr.next = ListNode(x)
        curr = curr.next
    return dummy.next

def _list_node_to_list(head):
    res = []
    curr = head
    seen = set()
    while curr and id(curr) not in seen and len(res) < 10000:
        seen.add(id(curr))
        res.append(curr.val)
        curr = curr.next
    return res

def _build_tree_node(arr):
    if not arr or arr[0] is None:
        return None
    root = TreeNode(arr[0])
    queue = [root]
    i = 1
    while queue and i < len(arr):
        node = queue.pop(0)
        if i < len(arr) and arr[i] is not None:
            node.left = TreeNode(arr[i])
            queue.append(node.left)
        i += 1
        if i < len(arr) and arr[i] is not None:
            node.right = TreeNode(arr[i])
            queue.append(node.right)
        i += 1
    return root

def _tree_node_to_list(root):
    if not root:
        return []
    res = []
    queue = [root]
    while queue:
        node = queue.pop(0)
        if node:
            res.append(node.val)
            queue.append(node.left)
            queue.append(node.right)
        else:
            res.append(None)
    while res and res[-1] is None:
        res.pop()
    return res

def _build_graph(adj):
    if not adj:
        return None
    nodes = {i + 1: Node(i + 1) for i in range(len(adj))}
    for i, neighbors in enumerate(adj):
        nodes[i + 1].neighbors = [nodes[n] for n in neighbors if n in nodes]
    return nodes.get(1)

def _build_nary_tree(arr):
    if not arr or arr[0] is None:
        return None
    root = Node(arr[0], [])
    queue = [root]
    i = 2
    while queue and i < len(arr):
        parent = queue.pop(0)
        children = []
        while i < len(arr) and arr[i] is not None:
            child = Node(arr[i], [])
            children.append(child)
            queue.append(child)
            i += 1
        parent.children = children
        i += 1
    return root

def _nary_tree_to_list(root):
    if not root:
        return []
    res = [root.val, None]
    queue = [root]
    while queue:
        curr = queue.pop(0)
        if curr.children:
            for child in curr.children:
                res.append(child.val)
                queue.append(child)
            res.append(None)
    while res and res[-1] is None:
        res.pop()
    return res

def _graph_to_adj(node):
    if not node:
        return []
    visited = {}
    def dfs(curr):
        if not curr or curr.val in visited:
            return
        visited[curr.val] = [n.val for n in curr.neighbors]
        for n in curr.neighbors:
            dfs(n)
    dfs(node)
    max_val = max(visited.keys()) if visited else 0
    return [visited.get(i, []) for i in range(1, max_val + 1)]
"""

    # -------------------------------------------------------------------------
    # JAVA ADAPTERS
    # -------------------------------------------------------------------------
    @staticmethod
    def java_type_definitions() -> str:
        return """
// --- CodePilot AI Standard LeetCode Structure Definitions ---
class ListNode {
    public int val;
    public ListNode next;
    public ListNode() {}
    public ListNode(int val) { this.val = val; }
    public ListNode(int val, ListNode next) { this.val = val; this.next = next; }
}

class TreeNode {
    public int val;
    public TreeNode left;
    public TreeNode right;
    public TreeNode() {}
    public TreeNode(int val) { this.val = val; }
    public TreeNode(int val, TreeNode left, TreeNode right) {
        this.val = val;
        this.left = left;
        this.right = right;
    }
}

class Node {
    public int val;
    public List<Node> children;
    public List<Node> neighbors;
    public Node() {
        children = new ArrayList<>();
        neighbors = new ArrayList<>();
    }
    public Node(int _val) {
        val = _val;
        children = new ArrayList<>();
        neighbors = new ArrayList<>();
    }
    public Node(int _val, List<Node> _children) {
        val = _val;
        children = _children;
        neighbors = new ArrayList<>();
    }
}
"""

    @staticmethod
    def java_helpers() -> str:
        return """
    static ListNode _build_list_node(int[] arr) {
        if (arr == null || arr.length == 0) return null;
        ListNode dummy = new ListNode(0);
        ListNode curr = dummy;
        for (int x : arr) {
            curr.next = new ListNode(x);
            curr = curr.next;
        }
        return dummy.next;
    }

    static List<Integer> _list_node_to_list(ListNode head) {
        List<Integer> res = new ArrayList<>();
        Set<ListNode> seen = new HashSet<>();
        ListNode curr = head;
        while (curr != null && !seen.contains(curr) && res.size() < 10000) {
            seen.add(curr);
            res.add(curr.val);
            curr = curr.next;
        }
        return res;
    }

    static TreeNode _build_tree_node(Integer[] arr) {
        if (arr == null || arr.length == 0 || arr[0] == null) return null;
        TreeNode root = new TreeNode(arr[0]);
        Queue<TreeNode> queue = new LinkedList<>();
        queue.offer(root);
        int i = 1;
        while (!queue.isEmpty() && i < arr.length) {
            TreeNode curr = queue.poll();
            if (i < arr.length && arr[i] != null) {
                curr.left = new TreeNode(arr[i]);
                queue.offer(curr.left);
            }
            i++;
            if (i < arr.length && arr[i] != null) {
                curr.right = new TreeNode(arr[i]);
                queue.offer(curr.right);
            }
            i++;
        }
        return root;
    }

    static List<Integer> _tree_node_to_list(TreeNode root) {
        List<Integer> res = new ArrayList<>();
        if (root == null) return res;
        Queue<TreeNode> queue = new LinkedList<>();
        queue.offer(root);
        while (!queue.isEmpty()) {
            TreeNode curr = queue.poll();
            if (curr != null) {
                res.add(curr.val);
                queue.offer(curr.left);
                queue.offer(curr.right);
            } else {
                res.add(null);
            }
        }
        while (!res.isEmpty() && res.get(res.size() - 1) == null) {
            res.remove(res.size() - 1);
        }
        return res;
    }

    static Node _build_graph(int[][] adj) {
        if (adj == null || adj.length == 0) return null;
        Map<Integer, Node> map = new HashMap<>();
        for (int i = 0; i < adj.length; i++) {
            map.put(i + 1, new Node(i + 1));
        }
        for (int i = 0; i < adj.length; i++) {
            Node curr = map.get(i + 1);
            for (int neighbor : adj[i]) {
                if (map.containsKey(neighbor)) {
                    curr.neighbors.add(map.get(neighbor));
                }
            }
        }
        return map.get(1);
    }

    static Node _build_nary_tree(Integer[] arr) {
        if (arr == null || arr.length == 0 || arr[0] == null) return null;
        Node root = new Node(arr[0], new ArrayList<>());
        Queue<Node> queue = new LinkedList<>();
        queue.offer(root);
        int i = 2;
        while (!queue.isEmpty() && i < arr.length) {
            Node parent = queue.poll();
            List<Node> children = new ArrayList<>();
            while (i < arr.length && arr[i] != null) {
                Node child = new Node(arr[i], new ArrayList<>());
                children.add(child);
                queue.offer(child);
                i++;
            }
            parent.children = children;
            i++;
        }
        return root;
    }

    static List<Integer> _nary_tree_to_list(Node root) {
        List<Integer> res = new ArrayList<>();
        if (root == null) return res;
        res.add(root.val);
        res.add(null);
        Queue<Node> queue = new LinkedList<>();
        queue.offer(root);
        while (!queue.isEmpty()) {
            Node curr = queue.poll();
            if (curr.children != null && !curr.children.isEmpty()) {
                for (Node child : curr.children) {
                    res.add(child.val);
                    queue.offer(child);
                }
                res.add(null);
            }
        }
        while (!res.isEmpty() && res.get(res.size() - 1) == null) {
            res.remove(res.size() - 1);
        }
        return res;
    }

    static int[][] _graph_to_adj(Node node) {
        if (node == null) return new int[0][0];
        Map<Integer, List<Integer>> visited = new HashMap<>();
        Queue<Node> queue = new LinkedList<>();
        queue.offer(node);
        visited.put(node.val, new ArrayList<>());

        while (!queue.isEmpty()) {
            Node curr = queue.poll();
            List<Integer> neighbors = new ArrayList<>();
            for (Node n : curr.neighbors) {
                neighbors.add(n.val);
                if (!visited.containsKey(n.val)) {
                    visited.put(n.val, new ArrayList<>());
                    queue.offer(n);
                }
            }
            visited.put(curr.val, neighbors);
        }

        int n = visited.size();
        int[][] res = new int[n][];
        for (int i = 1; i <= n; i++) {
            List<Integer> neighbors = visited.getOrDefault(i, Collections.emptyList());
            res[i - 1] = new int[neighbors.size()];
            for (int j = 0; j < neighbors.size(); j++) {
                res[i - 1][j] = neighbors.get(j);
            }
        }
        return res;
    }
"""

    @staticmethod
    def java_definitions() -> str:
        return StructureAdapters.java_type_definitions() + "\n" + StructureAdapters.java_helpers()

    # -------------------------------------------------------------------------
    # C++ ADAPTERS
    # -------------------------------------------------------------------------
    @staticmethod
    def cpp_definitions() -> str:
        return """
// --- CodePilot AI Standard Data Structure Definitions ---
struct ListNode {
    int val;
    ListNode *next;
    ListNode() : val(0), next(nullptr) {}
    ListNode(int x) : val(x), next(nullptr) {}
    ListNode(int x, ListNode *next) : val(x), next(next) {}
};

struct TreeNode {
    int val;
    TreeNode *left;
    TreeNode *right;
    TreeNode() : val(0), left(nullptr), right(nullptr) {}
    TreeNode(int x) : val(x), left(nullptr), right(nullptr) {}
    TreeNode(int x, TreeNode *left, TreeNode *right) : val(x), left(left), right(right) {}
};

class Node {
public:
    int val;
    vector<Node*> children;
    vector<Node*> neighbors;
    Node() : val(0) {}
    Node(int _val) : val(_val) {}
    Node(int _val, vector<Node*> _neighbors) : val(_val), neighbors(_neighbors) {}
};

static ListNode* _build_list_node(const vector<int>& arr) {
    if (arr.empty()) return nullptr;
    ListNode dummy(0);
    ListNode* curr = &dummy;
    for (int x : arr) {
        curr->next = new ListNode(x);
        curr = curr->next;
    }
    return dummy.next;
}

static vector<int> _list_node_to_list(ListNode* head) {
    vector<int> res;
    unordered_set<ListNode*> seen;
    ListNode* curr = head;
    while (curr && !seen.count(curr) && res.size() < 10000) {
        seen.insert(curr);
        res.push_back(curr->val);
        curr = curr->next;
    }
    return res;
}

static TreeNode* _build_tree_node(const vector<string>& arr) {
    if (arr.empty() || arr[0] == "null") return nullptr;
    TreeNode* root = new TreeNode(stoi(arr[0]));
    queue<TreeNode*> q;
    q.push(root);
    size_t i = 1;
    while (!q.empty() && i < arr.size()) {
        TreeNode* curr = q.front();
        q.pop();
        if (i < arr.size() && arr[i] != "null") {
            curr->left = new TreeNode(stoi(arr[i]));
            q.push(curr->left);
        }
        i++;
        if (i < arr.size() && arr[i] != "null") {
            curr->right = new TreeNode(stoi(arr[i]));
            q.push(curr->right);
        }
        i++;
    }
    return root;
}

static vector<string> _tree_node_to_list(TreeNode* root) {
    vector<string> res;
    if (!root) return res;
    queue<TreeNode*> q;
    q.push(root);
    while (!q.empty()) {
        TreeNode* curr = q.front();
        q.pop();
        if (curr) {
            res.push_back(to_string(curr->val));
            q.push(curr->left);
            q.push(curr->right);
        } else {
            res.push_back("null");
        }
    }
    while (!res.empty() && res.back() == "null") {
        res.pop_back();
    }
    return res;
}

static Node* _build_graph(const vector<vector<int>>& adj) {
    if (adj.empty()) return nullptr;
    unordered_map<int, Node*> nodes;
    for (size_t i = 0; i < adj.size(); i++) {
        nodes[i + 1] = new Node(i + 1);
    }
    for (size_t i = 0; i < adj.size(); i++) {
        Node* curr = nodes[i + 1];
        for (int neighbor : adj[i]) {
            if (nodes.count(neighbor)) {
                curr->neighbors.push_back(nodes[neighbor]);
            }
        }
    }
    return nodes[1];
}

static Node* _build_nary_tree(const vector<string>& arr) {
    if (arr.empty() || arr[0] == "null") return nullptr;
    Node* root = new Node(stoi(arr[0]));
    queue<Node*> q;
    q.push(root);
    size_t i = 2;
    while (!q.empty() && i < arr.size()) {
        Node* parent = q.front();
        q.pop();
        while (i < arr.size() && arr[i] != "null") {
            Node* child = new Node(stoi(arr[i]));
            parent->children.push_back(child);
            q.push(child);
            i++;
        }
        i++;
    }
    return root;
}

static vector<string> _nary_tree_to_list(Node* root) {
    vector<string> res;
    if (!root) return res;
    res.push_back(to_string(root->val));
    res.push_back("null");
    queue<Node*> q;
    q.push(root);
    while (!q.empty()) {
        Node* curr = q.front();
        q.pop();
        if (!curr->children.empty()) {
            for (Node* child : curr->children) {
                res.push_back(to_string(child->val));
                q.push(child);
            }
            res.push_back("null");
        }
    }
    while (!res.empty() && res.back() == "null") {
        res.pop_back();
    }
    return res;
}

static vector<vector<int>> _graph_to_adj(Node* node) {
    if (!node) return {};
    unordered_map<int, vector<int>> visited;
    queue<Node*> q;
    q.push(node);
    visited[node->val] = {};

    while (!q.empty()) {
        Node* curr = q.front();
        q.pop();
        vector<int> neighbors;
        for (Node* n : curr->neighbors) {
            neighbors.push_back(n->val);
            if (!visited.count(n->val)) {
                visited[n->val] = {};
                q.push(n);
            }
        }
        visited[curr->val] = neighbors;
    }

    size_t n = visited.size();
    vector<vector<int>> res(n);
    for (size_t i = 1; i <= n; i++) {
        res[i - 1] = visited[i];
    }
    return res;
}
"""

    # -------------------------------------------------------------------------
    # TYPESCRIPT ADAPTERS
    # -------------------------------------------------------------------------
    @staticmethod
    def typescript_definitions() -> str:
        return """
// --- CodePilot AI Standard Data Structure Definitions ---
class ListNode {
    val: number;
    next: ListNode | null;
    constructor(val?: number, next?: ListNode | null) {
        this.val = (val === undefined ? 0 : val);
        this.next = (next === undefined ? null : next);
    }
}

class TreeNode {
    val: number;
    left: TreeNode | null;
    right: TreeNode | null;
    constructor(val?: number, left?: TreeNode | null, right?: TreeNode | null) {
        this.val = (val === undefined ? 0 : val);
        this.left = (left === undefined ? null : left);
        this.right = (right === undefined ? null : right);
    }
}

class Node {
    val: number;
    children: Node[];
    neighbors: Node[];
    constructor(val?: number, children?: Node[], neighbors?: Node[]) {
        this.val = (val === undefined ? 0 : val);
        this.children = (children === undefined ? [] : children);
        this.neighbors = (neighbors === undefined ? [] : neighbors);
    }
}

function _build_list_node(arr: number[]): ListNode | null {
    if (!arr || arr.length === 0) return null;
    const dummy = new ListNode(0);
    let curr = dummy;
    for (const x of arr) {
        curr.next = new ListNode(x);
        curr = curr.next;
    }
    return dummy.next;
}

function _list_node_to_list(head: ListNode | null): number[] {
    const res: number[] = [];
    const seen = new Set<ListNode>();
    let curr = head;
    while (curr && !seen.has(curr) && res.length < 10000) {
        seen.add(curr);
        res.push(curr.val);
        curr = curr.next;
    }
    return res;
}

function _build_tree_node(arr: (number | null)[]): TreeNode | null {
    if (!arr || arr.length === 0 || arr[0] === null) return null;
    const root = new TreeNode(arr[0] as number);
    const queue: TreeNode[] = [root];
    let i = 1;
    while (queue.length > 0 && i < arr.length) {
        const curr = queue.shift()!;
        if (i < arr.length && arr[i] !== null && arr[i] !== undefined) {
            curr.left = new TreeNode(arr[i] as number);
            queue.push(curr.left);
        }
        i++;
        if (i < arr.length && arr[i] !== null && arr[i] !== undefined) {
            curr.right = new TreeNode(arr[i] as number);
            queue.push(curr.right);
        }
        i++;
    }
    return root;
}

function _tree_node_to_list(root: TreeNode | null): (number | null)[] {
    if (!root) return [];
    const res: (number | null)[] = [];
    const queue: (TreeNode | null)[] = [root];
    while (queue.length > 0) {
        const curr = queue.shift();
        if (curr) {
            res.push(curr.val);
            queue.push(curr.left);
            queue.push(curr.right);
        } else {
            res.push(null);
        }
    }
    while (res.length > 0 && res[res.length - 1] === null) {
        res.pop();
    }
    return res;
}

function _build_graph(adj: number[][]): Node | null {
    if (!adj || adj.length === 0) return null;
    const nodes = new Map<number, Node>();
    for (let i = 0; i < adj.length; i++) {
        nodes.set(i + 1, new Node(i + 1));
    }
    for (let i = 0; i < adj.length; i++) {
        const curr = nodes.get(i + 1)!;
        for (const neighbor of adj[i]) {
            if (nodes.has(neighbor)) {
                curr.neighbors.push(nodes.get(neighbor)!);
            }
        }
    }
    return nodes.get(1) || null;
}

function _build_nary_tree(arr: (number | null)[]): Node | null {
    if (!arr || arr.length === 0 || arr[0] === null) return null;
    const root = new Node(arr[0] as number, []);
    const queue: Node[] = [root];
    let i = 2;
    while (queue.length > 0 && i < arr.length) {
        const parent = queue.shift()!;
        const children: Node[] = [];
        while (i < arr.length && arr[i] !== null && arr[i] !== undefined) {
            const child = new Node(arr[i] as number, []);
            children.push(child);
            queue.push(child);
            i++;
        }
        parent.children = children;
        i++;
    }
    return root;
}

function _nary_tree_to_list(root: Node | null): (number | null)[] {
    if (!root) return [];
    const res: (number | null)[] = [root.val, null];
    const queue: Node[] = [root];
    while (queue.length > 0) {
        const curr = queue.shift()!;
        if (curr.children && curr.children.length > 0) {
            for (const child of curr.children) {
                res.push(child.val);
                queue.push(child);
            }
            res.push(null);
        }
    }
    while (res.length > 0 && res[res.length - 1] === null) {
        res.pop();
    }
    return res;
}

function _graph_to_adj(node: Node | null): number[][] {
    if (!node) return [];
    const visited = new Map<number, number[]>();
    const queue: Node[] = [node];
    visited.set(node.val, []);

    while (queue.length > 0) {
        const curr = queue.shift()!;
        const neighbors: number[] = [];
        for (const n of curr.neighbors) {
            neighbors.push(n.val);
            if (!visited.has(n.val)) {
                visited.set(n.val, []);
                queue.push(n);
            }
        }
        visited.set(curr.val, neighbors);
    }

    const n = visited.size;
    const res: number[][] = [];
    for (let i = 1; i <= n; i++) {
        res.push(visited.get(i) || []);
    }
    return res;
}
"""

"""Advanced Comparator Engine for CodePilot AI Stage 9.

Generates language-specific comparison logic for complex LeetCode output contracts:
- In-place mutation (Set Matrix Zeroes, Rotate Image)
- In-place slice & length comparison (Remove Duplicates)
- Structural linked list and tree equality
- Graph isomorphism and deep cloning checks
- Floating-point epsilon tolerance
- Unordered matrix/collection matching (Group Anagrams)
"""
from __future__ import annotations

from .problem_schema import ComparisonStrategy


class Comparators:
    """Generates comparison helper functions injected directly into isolated harnesses."""

    # -------------------------------------------------------------------------
    # PYTHON COMPARATOR
    # -------------------------------------------------------------------------
    @staticmethod
    def python_comparator(strategy: ComparisonStrategy, float_tolerance: float = 1e-5) -> str:
        return f"""
def _compare_results(got, expected, mutated_arg=None):
    strategy = "{strategy.value}"
    
    if strategy == "in_place_mutation":
        return mutated_arg == expected
        
    if strategy == "in_place_slice":
        # got is the returned count k, mutated_arg is the modified list
        if not isinstance(got, int) or got != len(expected):
            return False
        return mutated_arg[:got] == expected
        
    if strategy == "linked_list_equality":
        # Both got and expected can be either ListNode, None, or list
        got_list = [] if got is None else (_list_node_to_list(got) if hasattr(got, 'val') else got)
        exp_list = [] if expected is None else (_list_node_to_list(expected) if hasattr(expected, 'val') else expected)
        return got_list == exp_list
        
    if strategy == "tree_equality":
        got_list = [] if got is None else (_tree_node_to_list(got) if hasattr(got, 'val') else got)
        exp_list = [] if expected is None else (_tree_node_to_list(expected) if hasattr(expected, 'val') else expected)
        return got_list == exp_list
        
    if strategy == "graph_isomorphism":
        got_adj = [] if got is None else (_graph_to_adj(got) if hasattr(got, 'neighbors') else got)
        exp_adj = [] if expected is None else (_graph_to_adj(expected) if hasattr(expected, 'neighbors') else expected)
        if got is not None and mutated_arg is not None:
            if hasattr(got, 'neighbors') and hasattr(mutated_arg, 'neighbors'):
                orig_ids = set()
                def _collect_ids(curr):
                    if not curr or id(curr) in orig_ids:
                        return
                    orig_ids.add(id(curr))
                    for n in getattr(curr, 'neighbors', []):
                        _collect_ids(n)
                _collect_ids(mutated_arg)
                
                def _check_clone_ids(curr, visited=None):
                    if visited is None:
                        visited = set()
                    if not curr or id(curr) in visited:
                        return True
                    if id(curr) in orig_ids:
                        return False
                    visited.add(id(curr))
                    for n in getattr(curr, 'neighbors', []):
                        if not _check_clone_ids(n, visited):
                            return False
                    return True
                if not _check_clone_ids(got):
                    return False
            elif got is mutated_arg:
                return False
        return got_adj == exp_adj
        
    if strategy == "float_tolerance":
        if not isinstance(got, (int, float)) or not isinstance(expected, (int, float)):
            return False
        return abs(float(got) - float(expected)) <= {float_tolerance}
        
    if strategy == "unordered_matrix":
        if not isinstance(got, list) or not isinstance(expected, list):
            return False
        sorted_got = sorted([sorted(sub) for sub in got])
        sorted_exp = sorted([sorted(sub) for sub in expected])
        return sorted_got == sorted_exp
        
    if strategy == "unordered_list":
        if isinstance(got, (list, tuple, set)) and isinstance(expected, (list, tuple, set)):
            return sorted(list(got)) == sorted(list(expected))
        return got == expected

    return got == expected
"""

    # -------------------------------------------------------------------------
    # JAVA COMPARATOR
    # -------------------------------------------------------------------------
    @staticmethod
    def java_comparator(strategy: ComparisonStrategy, float_tolerance: float = 1e-5) -> str:
        return f"""
    static boolean _compare_results(Object got, Object expected, Object mutatedArg) {{
        String strategy = "{strategy.value}";

        if ("in_place_mutation".equals(strategy)) {{
            return _deep_equals(mutatedArg, expected);
        }}
        if ("in_place_slice".equals(strategy)) {{
            if (!(got instanceof Integer)) return false;
            int k = (Integer) got;
            if (mutatedArg instanceof int[] && expected instanceof int[]) {{
                int[] m = (int[]) mutatedArg;
                int[] exp = (int[]) expected;
                if (k != exp.length) return false;
                for (int i = 0; i < k; i++) {{
                    if (m[i] != exp[i]) return false;
                }}
                return true;
            }}
            return false;
        }}
        if ("linked_list_equality".equals(strategy)) {{
            List<Integer> gotList = (got == null) ? Collections.emptyList() : ((got instanceof ListNode) ? _list_node_to_list((ListNode) got) : (List<Integer>) got);
            List<Integer> expList = (expected == null) ? Collections.emptyList() : ((expected instanceof ListNode) ? _list_node_to_list((ListNode) expected) : (List<Integer>) expected);
            return Objects.equals(gotList, expList);
        }}
        if ("tree_equality".equals(strategy)) {{
            List<Integer> gotList = (got == null) ? Collections.emptyList() : ((got instanceof TreeNode) ? _tree_node_to_list((TreeNode) got) : (List<Integer>) got);
            List<Integer> expList = (expected == null) ? Collections.emptyList() : ((expected instanceof TreeNode) ? _tree_node_to_list((TreeNode) expected) : (List<Integer>) expected);
            return Objects.equals(gotList, expList);
        }}
        if ("graph_isomorphism".equals(strategy)) {{
            if (got == null && (expected == null || (expected instanceof int[][] && ((int[][]) expected).length == 0))) return true;
            if (expected == null && (got == null || (got instanceof int[][] && ((int[][]) got).length == 0))) return true;
            if (got == null || expected == null) return false;
            if (mutatedArg != null && got == mutatedArg) return false;
            int[][] gotAdj = (got instanceof Node) ? _graph_to_adj((Node) got) : (int[][]) got;
            int[][] expAdj = (int[][]) expected;
            return Arrays.deepEquals(gotAdj, expAdj);
        }}
        if ("float_tolerance".equals(strategy)) {{
            double g = ((Number) got).doubleValue();
            double e = ((Number) expected).doubleValue();
            return Math.abs(g - e) <= {float_tolerance};
        }}
        if ("unordered_matrix".equals(strategy)) {{
            if (got instanceof List && expected instanceof List) {{
                List<List<String>> g = (List<List<String>>) got;
                List<List<String>> exp = (List<List<String>>) expected;
                List<String> gNorm = new ArrayList<>();
                for (List<String> sub : g) {{
                    List<String> copy = new ArrayList<>(sub);
                    Collections.sort(copy);
                    gNorm.add(copy.toString());
                }}
                List<String> expNorm = new ArrayList<>();
                for (List<String> sub : exp) {{
                    List<String> copy = new ArrayList<>(sub);
                    Collections.sort(copy);
                    expNorm.add(copy.toString());
                }}
                Collections.sort(gNorm);
                Collections.sort(expNorm);
                return gNorm.equals(expNorm);
            }}
        }}
        return _deep_equals(got, expected);
    }}

    static boolean _deep_equals(Object a, Object b) {{
        if (a == b) return true;
        if (a == null || b == null) return false;
        if (a instanceof int[] && b instanceof int[]) return Arrays.equals((int[]) a, (int[]) b);
        if (a instanceof int[][] && b instanceof int[][]) return Arrays.deepEquals((Object[]) a, (Object[]) b);
        if (a instanceof char[][] && b instanceof char[][]) return Arrays.deepEquals((Object[]) a, (Object[]) b);
        if (a instanceof Object[] && b instanceof Object[]) return Arrays.deepEquals((Object[]) a, (Object[]) b);
        return Objects.equals(a, b);
    }}
"""

    # -------------------------------------------------------------------------
    # C++ COMPARATOR
    # -------------------------------------------------------------------------
    @staticmethod
    def cpp_comparator(strategy: ComparisonStrategy, float_tolerance: float = 1e-5) -> str:
        if strategy == ComparisonStrategy.FLOAT_TOLERANCE:
            return f"""
template <typename T, typename U>
bool _compare_results(const T& got, const U& expected, const void* mutated_arg = nullptr) {{
    return abs((double)got - (double)expected) <= {float_tolerance};
}}
"""
        elif strategy == ComparisonStrategy.IN_PLACE_SLICE:
            return """
template <typename T, typename U>
bool _compare_results(const T& got, const U& expected, const void* mutated_arg = nullptr) {
    if (got != (int)expected.size()) return false;
    if (!mutated_arg) return false;
    const auto* vec = reinterpret_cast<const U*>(mutated_arg);
    for (int i = 0; i < got; i++) {
        if ((*vec)[i] != expected[i]) return false;
    }
    return true;
}
"""
        elif strategy == ComparisonStrategy.UNORDERED_LIST:
            return """
template <typename T, typename U>
bool _compare_results(const T& got, const U& expected, const void* mutated_arg = nullptr) {
    auto g = got;
    auto e = expected;
    sort(g.begin(), g.end());
    sort(e.begin(), e.end());
    return g == e;
}
"""
        elif strategy == ComparisonStrategy.UNORDERED_MATRIX:
            return """
template <typename T, typename U>
bool _compare_results(const T& got, const U& expected, const void* mutated_arg = nullptr) {
    auto g = got;
    auto e = expected;
    for (auto& row : g) sort(row.begin(), row.end());
    for (auto& row : e) sort(row.begin(), row.end());
    sort(g.begin(), g.end());
    sort(e.begin(), e.end());
    return g == e;
}
"""
        elif strategy == ComparisonStrategy.GRAPH_ISOMORPHISM:
            return """
template <typename T, typename U>
bool _compare_results(const T& got, const U& expected, const void* mutated_arg = nullptr) {
    return got == expected;
}
"""
        else:
            return """
template <typename T, typename U>
bool _compare_results(const T& got, const U& expected, const void* mutated_arg = nullptr) {
    return got == expected;
}
"""

    # -------------------------------------------------------------------------
    # TYPESCRIPT COMPARATOR
    # -------------------------------------------------------------------------
    @staticmethod
    def typescript_comparator(strategy: ComparisonStrategy, float_tolerance: float = 1e-5) -> str:
        return f"""
function _compare_results(got: any, expected: any, mutatedArg: any = null): boolean {{
    const strategy = "{strategy.value}";

    if (strategy === "in_place_mutation") {{
        return JSON.stringify(mutatedArg) === JSON.stringify(expected);
    }}
    if (strategy === "in_place_slice") {{
        if (typeof got !== "number" || !Array.isArray(expected)) return false;
        if (got !== expected.length) return false;
        const slice = (mutatedArg || []).slice(0, got);
        return JSON.stringify(slice) === JSON.stringify(expected);
    }}
    if (strategy === "linked_list_equality") {{
        const gotList = (got === null || got === undefined) ? [] : ((got && typeof got === "object" && "val" in got) ? _list_node_to_list(got) : got);
        const expList = (expected === null || expected === undefined) ? [] : ((expected && typeof expected === "object" && "val" in expected) ? _list_node_to_list(expected) : expected);
        return JSON.stringify(gotList) === JSON.stringify(expList);
    }}
    if (strategy === "tree_equality") {{
        const gotList = (got === null || got === undefined) ? [] : ((got && typeof got === "object" && "val" in got) ? _tree_node_to_list(got) : got);
        const expList = (expected === null || expected === undefined) ? [] : ((expected && typeof expected === "object" && "val" in expected) ? _tree_node_to_list(expected) : expected);
        return JSON.stringify(gotList) === JSON.stringify(expList);
    }}
    if (strategy === "graph_isomorphism") {{
        const gotAdj = (got === null || got === undefined) ? [] : ((got && typeof got === "object" && "neighbors" in got) ? _graph_to_adj(got) : got);
        const expAdj = (expected === null || expected === undefined) ? [] : ((expected && typeof expected === "object" && "neighbors" in expected) ? _graph_to_adj(expected) : expected);
        if (got && mutatedArg && got === mutatedArg) return false;
        return JSON.stringify(gotAdj) === JSON.stringify(expAdj);
    }}
    if (strategy === "float_tolerance") {{
        return Math.abs(Number(got) - Number(expected)) <= {float_tolerance};
    }}
    if (strategy === "unordered_matrix") {{
        if (!Array.isArray(got) || !Array.isArray(expected)) return false;
        const normGot = got.map((sub: any[]) => [...sub].sort().join(",")).sort();
        const normExp = expected.map((sub: any[]) => [...sub].sort().join(",")).sort();
        return JSON.stringify(normGot) === JSON.stringify(normExp);
    }}
    if (strategy === "unordered_list") {{
        if (Array.isArray(got) && Array.isArray(expected)) {{
            return JSON.stringify([...got].sort()) === JSON.stringify([...expected].sort());
        }}
    }}
    return JSON.stringify(got) === JSON.stringify(expected);
}}
"""

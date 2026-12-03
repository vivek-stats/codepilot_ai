"""Universal Dynamic Test Harness Engine for CodePilot AI Stage 9.

Generates strongly typed, isolated execution harnesses for LeetCode-style
algorithmic problems across Python, Java, C++, and TypeScript without
requiring manual per-problem boilerplate registration.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

from .config import settings
from .problem_schema import (
    ProblemStructure,
    ComparisonStrategy,
    TestOrigin,
    ParamSpec,
    TestCaseSpec,
    UniversalProblemSpec,
)
from .type_registry import TypeRegistry
from .structure_adapters import StructureAdapters
from .comparators import Comparators
from .reference_oracles import enrich_test_cases_with_oracles

PYTHON_IMPORTS = "from typing import List, Optional, Dict, Tuple, Set, Any\nimport heapq, collections, bisect, math, copy\n"
JAVA_IMPORTS = "import java.util.*;\nimport java.io.*;\n"
CPP_IMPORTS = (
    "#include <iostream>\n"
    "#include <vector>\n"
    "#include <string>\n"
    "#include <algorithm>\n"
    "#include <unordered_map>\n"
    "#include <unordered_set>\n"
    "#include <queue>\n"
    "#include <stack>\n"
    "#include <cmath>\n"
    "#include <sstream>\n    "#include <type_traits>\n"
    "using namespace std;\n"
)


# Backward compatibility dataclasses for Stage 8 tests
@dataclass
class ProblemParameter:
    name: str
    type_name: str = "auto"


@dataclass
class TestCase:
    inputs: list[Any]
    expected: Any
    input_names: list[str] = field(default_factory=list)


@dataclass
class ProblemMetadata:
    problem_id: str
    title: str
    function_name: str
    parameters: list[ProblemParameter]
    return_type: str
    test_cases: list[TestCase]
    order_agnostic: bool = False
    float_tolerance: float | None = None


def _infer_type_from_value(val: Any) -> str:
    """Infer standard type descriptor from a sample value."""
    if isinstance(val, bool):
        return "bool"
    if isinstance(val, int):
        return "int"
    if isinstance(val, float):
        return "float"
    if isinstance(val, str):
        if len(val) == 1:
            return "char"
        return "string"
    if isinstance(val, list):
        if not val:
            return "int[]"
        first = val[0]
        if isinstance(first, list):
            sub = _infer_type_from_value(first)
            return f"{sub}[]"
        sub = _infer_type_from_value(first)
        return f"{sub}[]"
    return "auto"


def _clean_json_like_text(text: str) -> str:
    """Convert non-strict Python or JS literal text into valid JSON."""
    s = text.strip()
    s = re.sub(r"\bTrue\b", "true", s)
    s = re.sub(r"\bFalse\b", "false", s)
    s = re.sub(r"\bNone\b", "null", s)
    s = s.replace("'", '"')
    return s


def _parse_examples_into_test_cases(examples_str: str) -> tuple[str | None, list[TestCaseSpec]]:
    """Parse common LeetCode example string representations into structured TestCases."""
    test_cases: list[TestCaseSpec] = []
    inferred_function_name: str | None = None

    if not examples_str or not examples_str.strip():
        return None, []

    chunks = re.split(r"[;\n]+", examples_str.strip())
    for chunk in chunks:
        chunk = chunk.strip()
        if not chunk or "->" not in chunk:
            continue
        try:
            lhs, rhs = chunk.split("->", 1)
            lhs, rhs = lhs.strip(), rhs.strip()

            clean_rhs = _clean_json_like_text(rhs)
            expected = json.loads(clean_rhs)

            fn_match = re.search(r"([a-zA-Z_][a-zA-Z0-9_]*)\s*\(", lhs)
            if fn_match:
                inferred_function_name = fn_match.group(1)

            arg_matches = list(re.finditer(r"([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*([^,=]+(?:\[.*?\]|\".*?\"|'.*?'|[^,]+)*)", lhs))
            if arg_matches:
                args = []
                names = []
                for m in arg_matches:
                    name = m.group(1).strip()
                    val_str = m.group(2).strip()
                    clean_val = _clean_json_like_text(val_str)
                    val = json.loads(clean_val)
                    args.append(val)
                    names.append(name)
                test_cases.append(TestCaseSpec(inputs=args, expected=expected, input_names=names, origin=TestOrigin.OFFICIAL_EXAMPLE))
            else:
                clean_lhs = _clean_json_like_text(lhs)
                val = json.loads(clean_lhs)
                test_cases.append(TestCaseSpec(inputs=[val], expected=expected, input_names=["arg0"], origin=TestOrigin.OFFICIAL_EXAMPLE))
        except Exception:
            continue

    return inferred_function_name, test_cases


def extract_problem_spec(problem: dict[str, Any]) -> UniversalProblemSpec | None:
    """Normalize problem representation into UniversalProblemSpec."""
    pid = problem.get("id") or problem.get("problem_id") or "unseen-problem"
    title = problem.get("title") or pid.replace("-", " ").title()

    explicit_func = problem.get("function_name") or problem.get("method_name")
    explicit_params = problem.get("parameters")
    explicit_return = problem.get("return_type")
    explicit_tests = problem.get("test_cases")
    raw_structure = problem.get("structure")
    raw_strategy = problem.get("comparison_strategy")
    order_agnostic = bool(problem.get("order_agnostic", False))
    float_tolerance = float(problem.get("float_tolerance", 1e-5))
    in_place_idx = problem.get("in_place_param_index")
    returns_length_for_slice = bool(problem.get("returns_length_for_slice", False))

    structure = ProblemStructure(raw_structure) if raw_structure in ProblemStructure._value2member_map_ else ProblemStructure.PRIMITIVE_ARRAY
    strategy = ComparisonStrategy(raw_strategy) if raw_strategy in ComparisonStrategy._value2member_map_ else (
        ComparisonStrategy.UNORDERED_LIST if order_agnostic else ComparisonStrategy.EXACT
    )

    cases: list[TestCaseSpec] = []
    if explicit_tests and isinstance(explicit_tests, list):
        for t in explicit_tests:
            if isinstance(t, dict):
                if "inputs" in t and "expected" in t:
                    if isinstance(t["inputs"], dict):
                        inputs = list(t["inputs"].values())
                        names = list(t["inputs"].keys())
                    elif isinstance(t["inputs"], list):
                        inputs = t["inputs"]
                        names = [f"arg{idx}" for idx in range(len(inputs))]
                    else:
                        inputs = [t["inputs"]]
                        names = ["arg0"]
                    cases.append(TestCaseSpec(inputs=inputs, expected=t["expected"], input_names=names, origin=TestOrigin.OFFICIAL_EXAMPLE))
                elif "args" in t and "expected" in t:
                    inputs = t["args"] if isinstance(t["args"], list) else [t["args"]]
                    cases.append(TestCaseSpec(inputs=inputs, expected=t["expected"], origin=TestOrigin.OFFICIAL_EXAMPLE))

    # Parse examples if test cases missing
    if not cases:
        parsed_func, parsed_cases = _parse_examples_into_test_cases(problem.get("examples", ""))
        cases = parsed_cases
        if not explicit_func and parsed_func:
            explicit_func = parsed_func

    if not cases:
        return None

    # Derive canonical function name
    if not explicit_func:
        parts = pid.replace("_", "-").split("-")
        explicit_func = parts[0] + "".join(w.capitalize() for w in parts[1:])

    # Enrich cases with independent reference oracles and edge cases
    cases = enrich_test_cases_with_oracles(pid, cases)

    # Resolve parameters
    params: list[ParamSpec] = []
    if explicit_params and isinstance(explicit_params, list):
        for p in explicit_params:
            if isinstance(p, dict):
                p_name = p.get("name", "arg")
                p_type = p.get("type") or p.get("type_name") or "auto"
                p_mut = bool(p.get("is_mutation_target", False))
                params.append(ParamSpec(name=p_name, type_name=p_type, is_mutation_target=p_mut))
    elif cases:
        sample_inputs = cases[0].inputs
        for idx, val in enumerate(sample_inputs):
            name = cases[0].input_names[idx] if idx < len(cases[0].input_names) else f"arg{idx}"
            params.append(ParamSpec(name=name, type_name=_infer_type_from_value(val)))

    ret_type = explicit_return or (_infer_type_from_value(cases[0].expected) if cases else "int")

    return UniversalProblemSpec(
        problem_id=pid,
        title=title,
        function_name=explicit_func,
        parameters=params,
        return_type=ret_type,
        structure=structure,
        comparison_strategy=strategy,
        test_cases=cases,
        class_name="Solution",
        float_tolerance=float_tolerance,
        in_place_param_index=in_place_idx,
        returns_length_for_slice=returns_length_for_slice,
        order_agnostic=order_agnostic,
        constraints=problem.get("constraints", ""),
        difficulty=problem.get("difficulty", "Medium"),
        topics=problem.get("topics", []),
    )


def extract_problem_metadata(problem: dict[str, Any]) -> ProblemMetadata | None:
    """Backward compatibility wrapper returning ProblemMetadata."""
    spec = extract_problem_spec(problem)
    if not spec:
        return None
    return ProblemMetadata(
        problem_id=spec.problem_id,
        title=spec.title,
        function_name=spec.function_name,
        parameters=[ProblemParameter(name=p.name, type_name=p.type_name) for p in spec.parameters],
        return_type=spec.return_type,
        test_cases=[TestCase(inputs=tc.inputs, expected=tc.expected, input_names=tc.input_names) for tc in spec.test_cases],
        order_agnostic=spec.order_agnostic,
        float_tolerance=spec.float_tolerance,
    )


# ---------------------------------------------------------------------------
# Language Literal Serializers
# ---------------------------------------------------------------------------

def _to_python_literal(val: Any) -> str:
    return repr(val)


def _to_typescript_literal(val: Any) -> str:
    return json.dumps(val)


def _to_java_literal(val: Any, type_hint: str = "auto") -> str:
    """Format Java typed literals for primitive types, arrays, matrices, and strings."""
    if val is None:
        return "null"
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, (int, float)):
        return str(val)
    if isinstance(val, str):
        if type_hint == "char" or len(val) == 1 and type_hint.startswith("char"):
            escaped = val.replace("'", "\\'")
            return f"'{escaped}'"
        escaped = json.dumps(val)
        return escaped
    if isinstance(val, list):
        if not val:
            if "char[][]" in type_hint:
                return "new char[0][0]"
            if "int[][]" in type_hint or type_hint == "Node":
                return "new int[0][0]"
            if type_hint in ("TreeNode", "Integer[]"):
                return "new Integer[0]"
            if "char[]" in type_hint:
                return "new char[0]"
            if "String[]" in type_hint:
                return "new String[0]"
            return "new int[0]"

        first = val[0]
        if isinstance(first, list):
            # 2D array
            if first and isinstance(first[0], str) and (len(first[0]) == 1 or "char" in type_hint):
                inner_rows = []
                for row in val:
                    cells = ["'" + str(c).replace("'", "\\'") + "'" for c in row]
                    inner_rows.append("{" + ", ".join(cells) + "}")
                return "new char[][]{" + ", ".join(inner_rows) + "}"
            else:
                inner_rows = []
                for row in val:
                    cells = [str(c) for c in row]
                    inner_rows.append("{" + ", ".join(cells) + "}")
                return "new int[][]{" + ", ".join(inner_rows) + "}"
        else:
            # 1D array
            if isinstance(first, str):
                if type_hint == "char[]" or (len(first) == 1 and type_hint.startswith("char")):
                    cells = ["'" + c.replace("'", "\\'") + "'" for c in val]
                    return "new char[]{" + ", ".join(cells) + "}"
                cells = [json.dumps(c) for c in val]
                return "new String[]{" + ", ".join(cells) + "}"
            cells = [str(c) if c is not None else "null" for c in val]
            if type_hint in ("TreeNode", "Integer[]") or any(c is None for c in val):
                return "new Integer[]{" + ", ".join(cells) + "}"
            return "new int[]{" + ", ".join(cells) + "}"
    return str(val)


def _to_cpp_literal(val: Any, type_hint: str = "auto") -> str:
    """Format C++17 initializer list literals."""
    if val is None:
        return "nullptr"
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, (int, float)):
        return str(val)
    if isinstance(val, str):
        if type_hint == "char" or len(val) == 1 and type_hint.startswith("char"):
            escaped = val.replace("'", "\\'")
            return f"'{escaped}'"
        return json.dumps(val)
    if isinstance(val, list):
        if not val:
            return "{}"
        first = val[0]
        if isinstance(first, list):
            inner = [_to_cpp_literal(row, type_hint) for row in val]
            return "{" + ", ".join(inner) + "}"
        else:
            cells = [_to_cpp_literal(c, type_hint="char" if "char" in type_hint else "auto") for c in val]
            return "{" + ", ".join(cells) + "}"
    return str(val)


# ---------------------------------------------------------------------------
# Language Harness Generators
# ---------------------------------------------------------------------------

def generate_python_harness(spec: UniversalProblemSpec, code: str) -> str:
    """Generate isolated Python 3.12 verification harness with full data structure adapters."""
    clean_code = code.strip()
    if "from typing import" not in clean_code and "import typing" not in clean_code:
        clean_code = PYTHON_IMPORTS + "\n" + clean_code

    adapters_code = StructureAdapters.python_definitions()
    comparator_code = Comparators.python_comparator(spec.comparison_strategy, spec.float_tolerance)

    test_tuples = []
    for tc in spec.test_cases:
        tup_inputs = ", ".join(_to_python_literal(x) for x in tc.inputs)
        tup_expected = _to_python_literal(tc.expected)
        test_tuples.append(f"    (({tup_inputs},), {tup_expected})")
    cases_code = ",\n".join(test_tuples)

    # Argument preparation logic
    param_prep = []
    call_args = []
    for idx, p in enumerate(spec.parameters):
        t_norm = TypeRegistry.normalize_type_descriptor(p.type_name)
        if t_norm == "ListNode":
            param_prep.append(f"        _arg{idx} = _build_list_node(_raw_args[{idx}])")
        elif t_norm == "TreeNode":
            param_prep.append(f"        _arg{idx} = _build_tree_node(_raw_args[{idx}])")
        elif t_norm == "Node":
            if spec.structure == ProblemStructure.NARY_TREE:
                param_prep.append(f"        _arg{idx} = _build_nary_tree(_raw_args[{idx}])")
            else:
                param_prep.append(f"        _arg{idx} = _build_graph(_raw_args[{idx}])")
        else:
            param_prep.append(f"        _arg{idx} = copy.deepcopy(_raw_args[{idx}])")
        call_args.append(f"_arg{idx}")

    prep_code = "\n".join(param_prep)
    call_expr = ", ".join(call_args)
    mutated_target = f"_arg{spec.in_place_param_index}" if spec.in_place_param_index is not None else ("_arg0" if spec.comparison_strategy == ComparisonStrategy.GRAPH_ISOMORPHISM else "None")

    harness = f"""import copy
from typing import *

{adapters_code}

{clean_code}

# --- Dynamic Harness for {spec.title} ---
{comparator_code}

_cases = [
{cases_code}
]

_s = Solution()
_passed = 0
for _i, (_raw_args, _expected) in enumerate(_cases, 1):
    try:
{prep_code}
        _fn = getattr(_s, "{spec.function_name}", None)
        if not callable(_fn):
            raise AttributeError("Solution must implement method '{spec.function_name}'")
        _got = _fn({call_expr})
        if _compare_results(_got, _expected, {mutated_target}):
            print(f"TEST {{_i}}: PASS")
            _passed += 1
        else:
            print(f"TEST {{_i}}: FAIL - expected {{_expected}}, got {{_got}}")
            raise AssertionError(f"Test {{_i}} failed: expected {{_expected}}, got {{_got}}")
    except Exception as _exc:
        if not str(_exc).startswith("Test "):
            print(f"TEST {{_i}}: FAIL - {{type(_exc).__name__}}: {{_exc}}")
        raise

print(f"PASS: {{_passed}} {spec.title} tests")
"""
    return harness


def generate_java_harness(spec: UniversalProblemSpec, code: str) -> str:
    """Generate isolated Java 17 verification harness with full data structure adapters."""
    clean_code = re.sub(r"\bpublic\s+class\s+Solution\b", "class Solution", code.strip())
    # Strip any top-level imports from solution code since Main.java has them at the top
    clean_code = re.sub(r"^\s*import\s+[^;]+;\s*", "", clean_code, flags=re.MULTILINE)

    type_defs = StructureAdapters.java_type_definitions()
    helpers_code = StructureAdapters.java_helpers()
    comparator_code = Comparators.java_comparator(spec.comparison_strategy, spec.float_tolerance)

    test_blocks = []
    for idx, tc in enumerate(spec.test_cases, 1):
        lines = [f"        // Test Case {idx}"]
        call_args = []
        mutated_var = "null"

        for p_idx, p_val in enumerate(tc.inputs):
            p_meta = spec.parameters[p_idx] if p_idx < len(spec.parameters) else ParamSpec(name=f"arg{p_idx}", type_name="auto")
            t_norm = TypeRegistry.normalize_type_descriptor(p_meta.type_name)
            if t_norm == "Node" and spec.structure == ProblemStructure.NARY_TREE:
                lit = _to_java_literal(p_val, "Integer[]")
            else:
                lit = _to_java_literal(p_val, t_norm)
            var_name = f"tc{idx}_arg{p_idx}"

            if t_norm == "ListNode":
                lines.append(f"        ListNode {var_name} = _build_list_node({lit});")
                call_args.append(var_name)
            elif t_norm == "TreeNode":
                lines.append(f"        TreeNode {var_name} = _build_tree_node({lit});")
                call_args.append(var_name)
            elif t_norm == "Node":
                if spec.structure == ProblemStructure.NARY_TREE:
                    lines.append(f"        Node {var_name} = _build_nary_tree({lit});")
                else:
                    lines.append(f"        Node {var_name} = _build_graph({lit});")
                call_args.append(var_name)
            elif isinstance(p_val, list):
                if p_val and isinstance(p_val[0], list):
                    if isinstance(p_val[0][0], str):
                        lines.append(f"        char[][] {var_name} = {lit};")
                        call_args.append(var_name)
                    else:
                        lines.append(f"        int[][] {var_name} = {lit};")
                        call_args.append(var_name)
                else:
                    if p_val and isinstance(p_val[0], str):
                        lines.append(f"        String[] {var_name} = {lit};")
                        call_args.append(var_name)
                    else:
                        lines.append(f"        int[] {var_name} = {lit};")
                        call_args.append(var_name)
            elif isinstance(p_val, str):
                lines.append(f"        String {var_name} = {lit};")
                call_args.append(var_name)
            elif isinstance(p_val, bool):
                lines.append(f"        boolean {var_name} = {lit};")
                call_args.append(var_name)
            elif isinstance(p_val, float):
                lines.append(f"        double {var_name} = {lit};")
                call_args.append(var_name)
            else:
                lines.append(f"        int {var_name} = {lit};")
                call_args.append(var_name)

            if spec.in_place_param_index == p_idx:
                mutated_var = call_args[-1]
            elif spec.comparison_strategy == ComparisonStrategy.GRAPH_ISOMORPHISM and p_idx == 0:
                mutated_var = var_name

        exp_norm = TypeRegistry.normalize_type_descriptor(spec.return_type)
        exp_lit = _to_java_literal(tc.expected, exp_norm)
        exp_var = f"tc{idx}_expected"

        if exp_norm == "ListNode":
            lines.append(f"        ListNode {exp_var} = _build_list_node({exp_lit});")
        elif exp_norm == "TreeNode":
            lines.append(f"        TreeNode {exp_var} = _build_tree_node({exp_lit});")
        elif exp_norm == "Node":
            lines.append(f"        int[][] {exp_var} = {exp_lit};")
        elif isinstance(tc.expected, list):
            if tc.expected and isinstance(tc.expected[0], list):
                if isinstance(tc.expected[0][0], str):
                    lines.append(f"        char[][] {exp_var} = {exp_lit};")
                else:
                    lines.append(f"        int[][] {exp_var} = {exp_lit};")
            else:
                if tc.expected and isinstance(tc.expected[0], str):
                    lines.append(f"        String[] {exp_var} = {exp_lit};")
                else:
                    lines.append(f"        int[] {exp_var} = {exp_lit};")
        elif isinstance(tc.expected, str):
            lines.append(f"        String {exp_var} = {exp_lit};")
        elif isinstance(tc.expected, bool):
            lines.append(f"        boolean {exp_var} = {exp_lit};")
        elif isinstance(tc.expected, float):
            lines.append(f"        double {exp_var} = {exp_lit};")
        elif tc.expected is None:
            lines.append(f"        Object {exp_var} = null;")
        else:
            lines.append(f"        int {exp_var} = {exp_lit};")

        call_str = f"s.{spec.function_name}({', '.join(call_args)})"
        if spec.return_type == "void":
            lines.append(f"        {call_str};")
            lines.append(f"        Object tc{idx}_got = null;")
        else:
            lines.append(f"        Object tc{idx}_got = {call_str};")

        lines.append(f"""        if (_compare_results(tc{idx}_got, {exp_var}, {mutated_var})) {{
            System.out.println("TEST {idx}: PASS");
            passed++;
        }} else {{
            System.out.println("TEST {idx}: FAIL");
            throw new AssertionError("Test {idx} failed");
        }}""")

        test_blocks.append("\n".join(lines))

    all_tests_code = "\n\n".join(test_blocks)

    harness = f"""import java.util.*;
import java.io.*;

{type_defs}

class Main {{
{helpers_code}

{comparator_code}

    static int[][] _deep_copy_matrix(int[][] m) {{
        if (m == null) return null;
        int[][] res = new int[m.length][];
        for (int i = 0; i < m.length; i++) res[i] = m[i].clone();
        return res;
    }}

    static char[][] _deep_copy_matrix(char[][] m) {{
        if (m == null) return null;
        char[][] res = new char[m.length][];
        for (int i = 0; i < m.length; i++) res[i] = m[i].clone();
        return res;
    }}

    public static void main(String[] args) {{
        Solution s = new Solution();
        int passed = 0;

{all_tests_code}

        System.out.println("PASS: " + passed + " {spec.title} tests");
    }}
}}

{clean_code}
"""
    return harness


def generate_cpp_harness(spec: UniversalProblemSpec, code: str) -> str:
    """Generate isolated C++17 verification harness with full data structure adapters."""
    clean_code = code.strip()
    adapters_code = StructureAdapters.cpp_definitions()
    comparator_code = Comparators.cpp_comparator(spec.comparison_strategy, spec.float_tolerance)

    test_blocks = []
    for idx, tc in enumerate(spec.test_cases, 1):
        lines = [f"    // Test Case {idx}"]
        call_args = []
        mutated_arg_ptr = "nullptr"

        for p_idx, p_val in enumerate(tc.inputs):
            p_meta = spec.parameters[p_idx] if p_idx < len(spec.parameters) else ParamSpec(name=f"arg{p_idx}", type_name="auto")
            t_norm = TypeRegistry.normalize_type_descriptor(p_meta.type_name)
            lit = _to_cpp_literal(p_val, t_norm)
            var_name = f"tc{idx}_arg{p_idx}"

            if t_norm == "ListNode":
                lines.append(f"    vector<int> {var_name}_raw = {lit};")
                lines.append(f"    ListNode* {var_name} = _build_list_node({var_name}_raw);")
                call_args.append(var_name)
            elif t_norm == "TreeNode":
                raw_strs = ["null" if x is None else str(x) for x in p_val] if isinstance(p_val, list) else []
                lines.append(f"    vector<string> {var_name}_raw = {_to_cpp_literal(raw_strs)};")
                lines.append(f"    TreeNode* {var_name} = _build_tree_node({var_name}_raw);")
                call_args.append(var_name)
            elif t_norm == "Node":
                if spec.structure == ProblemStructure.NARY_TREE:
                    raw_strs = ["null" if x is None else str(x) for x in p_val] if isinstance(p_val, list) else []
                    lines.append(f"    vector<string> {var_name}_raw = {_to_cpp_literal(raw_strs)};")
                    lines.append(f"    Node* {var_name} = _build_nary_tree({var_name}_raw);")
                else:
                    lines.append(f"    vector<vector<int>> {var_name}_raw = {lit};")
                    lines.append(f"    Node* {var_name} = _build_graph({var_name}_raw);")
                call_args.append(var_name)
            elif isinstance(p_val, list):
                if p_val and isinstance(p_val[0], list):
                    if isinstance(p_val[0][0], str):
                        lines.append(f"    vector<vector<char>> {var_name} = {lit};")
                    else:
                        lines.append(f"    vector<vector<int>> {var_name} = {lit};")
                else:
                    if p_val and isinstance(p_val[0], str):
                        lines.append(f"    vector<string> {var_name} = {lit};")
                    else:
                        lines.append(f"    vector<int> {var_name} = {lit};")
                call_args.append(var_name)
            elif isinstance(p_val, str):
                lines.append(f"    string {var_name} = {lit};")
                call_args.append(var_name)
            elif isinstance(p_val, bool):
                lines.append(f"    bool {var_name} = {lit};")
                call_args.append(var_name)
            elif isinstance(p_val, float):
                lines.append(f"    double {var_name} = {lit};")
                call_args.append(var_name)
            else:
                lines.append(f"    int {var_name} = {lit};")
                call_args.append(var_name)

            if spec.in_place_param_index == p_idx:
                mutated_arg_ptr = f"&{call_args[-1]}"
            elif spec.comparison_strategy == ComparisonStrategy.GRAPH_ISOMORPHISM and p_idx == 0:
                mutated_arg_ptr = f"(const void*){call_args[-1]}"

        exp_norm = TypeRegistry.normalize_type_descriptor(spec.return_type)
        exp_lit = _to_cpp_literal(tc.expected, exp_norm)
        exp_var = f"tc{idx}_expected"

        if exp_norm == "ListNode":
            lines.append(f"    vector<int> {exp_var} = {exp_lit};")
        elif exp_norm == "TreeNode":
            raw_strs = ["null" if x is None else str(x) for x in tc.expected] if isinstance(tc.expected, list) else []
            lines.append(f"    vector<string> {exp_var} = {_to_cpp_literal(raw_strs)};")
        elif exp_norm == "Node":
            lines.append(f"    vector<vector<int>> {exp_var} = {exp_lit};")
        elif isinstance(tc.expected, list):
            if tc.expected and isinstance(tc.expected[0], list):
                if tc.expected[0] and isinstance(tc.expected[0][0], str):
                    lines.append(f"    vector<vector<char>> {exp_var} = {exp_lit};")
                else:
                    lines.append(f"    vector<vector<int>> {exp_var} = {exp_lit};")
            else:
                if tc.expected and isinstance(tc.expected[0], str):
                    lines.append(f"    vector<string> {exp_var} = {exp_lit};")
                else:
                    lines.append(f"    vector<int> {exp_var} = {exp_lit};")
        elif isinstance(tc.expected, str):
            lines.append(f"    string {exp_var} = {exp_lit};")
        elif isinstance(tc.expected, bool):
            lines.append(f"    bool {exp_var} = {exp_lit};")
        elif isinstance(tc.expected, float):
            lines.append(f"    double {exp_var} = {exp_lit};")
        else:
            lines.append(f"    int {exp_var} = {exp_lit};")

        call_str = f"s.{spec.function_name}({', '.join(call_args)})"
        if exp_norm == "ListNode":
            lines.append(f"    ListNode* tc{idx}_raw_got = {call_str};")
            lines.append(f"    vector<int> tc{idx}_got = _list_node_to_list(tc{idx}_raw_got);")
        elif exp_norm == "TreeNode":
            lines.append(f"    TreeNode* tc{idx}_raw_got = {call_str};")
            lines.append(f"    vector<string> tc{idx}_got = _tree_node_to_list(tc{idx}_raw_got);")
        elif exp_norm == "Node":
            lines.append(f"    Node* tc{idx}_raw_got = {call_str};")
            if spec.comparison_strategy == ComparisonStrategy.GRAPH_ISOMORPHISM:
                lines.append(f"    if (tc{idx}_raw_got != nullptr && (const void*)tc{idx}_raw_got == {mutated_arg_ptr} && !{exp_var}.empty()) {{")
                lines.append(f"        cout << \"TEST {idx}: FAIL (Shallow copy detected)\\n\";")
                lines.append(f"        throw runtime_error(\"Test {idx} failed: Shallow copy\");")
                lines.append(f"    }}")
            lines.append(f"    vector<vector<int>> tc{idx}_got = _graph_to_adj(tc{idx}_raw_got);")
        elif spec.return_type == "void":
            lines.append(f"    {call_str};")
            lines.append(f"    auto tc{idx}_got = {call_args[spec.in_place_param_index or 0]};")
        else:
            lines.append(f"    auto tc{idx}_got = {call_str};")

        lines.append(f"""    if (_compare_results(tc{idx}_got, {exp_var}, {mutated_arg_ptr})) {{
        cout << "TEST {idx}: PASS\\n";
        passed++;
    }} else {{
        cout << "TEST {idx}: FAIL\\n";
        throw runtime_error("Test {idx} failed");
    }}""")

        test_blocks.append("\n".join(lines))

    all_tests_code = "\n\n".join(test_blocks)

    harness = f"""{CPP_IMPORTS}

{adapters_code}

{clean_code}

{comparator_code}

int main() {{
    Solution s;
    int passed = 0;

{all_tests_code}

    cout << "PASS: " << passed << " {spec.title} tests\\n";
    return 0;
}}
"""
    return harness


def generate_typescript_harness(spec: UniversalProblemSpec, code: str) -> str:
    """Generate isolated TypeScript verification harness with full data structure adapters."""
    clean_code = code.strip()
    adapters_code = StructureAdapters.typescript_definitions()
    comparator_code = Comparators.typescript_comparator(spec.comparison_strategy, spec.float_tolerance)

    cases_raw = json.dumps([{"args": tc.inputs, "expected": tc.expected} for tc in spec.test_cases])

    param_prep = []
    call_args = []
    for idx, p in enumerate(spec.parameters):
        t_norm = TypeRegistry.normalize_type_descriptor(p.type_name)
        if t_norm == "ListNode":
            param_prep.append(f"        const _arg{idx} = _build_list_node(_freshArgs[{idx}]);")
        elif t_norm == "TreeNode":
            param_prep.append(f"        const _arg{idx} = _build_tree_node(_freshArgs[{idx}]);")
        elif t_norm == "Node":
            if spec.structure == ProblemStructure.NARY_TREE:
                param_prep.append(f"        const _arg{idx} = _build_nary_tree(_freshArgs[{idx}]);")
            else:
                param_prep.append(f"        const _arg{idx} = _build_graph(_freshArgs[{idx}]);")
        else:
            param_prep.append(f"        const _arg{idx} = _freshArgs[{idx}];")
        call_args.append(f"_arg{idx}")

    prep_code = "\n".join(param_prep)
    call_expr = ", ".join(call_args)
    mutated_target = f"_arg{spec.in_place_param_index}" if spec.in_place_param_index is not None else ("_arg0" if spec.comparison_strategy == ComparisonStrategy.GRAPH_ISOMORPHISM else "null")

    harness = f"""
{adapters_code}

{clean_code}

{comparator_code}

const _s = new Solution();
const _cases = {cases_raw};

let _passed = 0;
for (let _i = 0; _i < _cases.length; _i++) {{
    const _c = _cases[_i];
    const _freshArgs = JSON.parse(JSON.stringify(_c.args));
    try {{
        const _fn = (_s as any)["{spec.function_name}"];
        if (typeof _fn !== "function") {{
            throw new Error("Method '{spec.function_name}' is not defined on Solution");
        }}
{prep_code}
        const _got = _fn.call(_s, {call_expr});
        if (_compare_results(_got, _c.expected, {mutated_target})) {{
            console.log(`TEST ${{_i + 1}}: PASS`);
            _passed++;
        }} else {{
            console.log(`TEST ${{_i + 1}}: FAIL - expected ${{JSON.stringify(_c.expected)}}, got ${{JSON.stringify(_got)}}`);
            throw new Error(`Test ${{_i + 1}} failed`);
        }}
    }} catch (_err: any) {{
        if (!_err.message?.startsWith("Test ")) {{
            console.log(`TEST ${{_i + 1}}: FAIL - ${{_err.message || _err}}`);
        }}
        throw _err;
    }}
}}
console.log(`PASS: ${{_passed}} {spec.title} tests`);
"""
    return harness


def generate_dynamic_harness(
    problem: dict[str, Any],
    language: str,
    code: str,
) -> tuple[str, str] | None:
    """Generate the runtime image and complete source string for a problem/language.
    
    Returns (docker_image, executable_source) or None if harness cannot be dynamically built.
    """
    from .runner import IMAGE_ALLOWLIST, normalize_language

    norm_lang = normalize_language(language)
    image = IMAGE_ALLOWLIST.get(norm_lang)
    if not image or not code or not code.strip():
        return None

    spec = extract_problem_spec(problem)
    if not spec or not spec.test_cases:
        return None

    try:
        if norm_lang == "python":
            source = generate_python_harness(spec, code)
        elif norm_lang == "java":
            source = generate_java_harness(spec, code)
        elif norm_lang == "cpp":
            source = generate_cpp_harness(spec, code)
        elif norm_lang == "typescript":
            source = generate_typescript_harness(spec, code)
        else:
            return None
        return image, source
    except Exception:
        return None

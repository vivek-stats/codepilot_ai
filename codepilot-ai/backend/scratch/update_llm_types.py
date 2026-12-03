from pathlib import Path

llm_path = Path(__file__).resolve().parent.parent / "app" / "llm.py"
content = llm_path.read_text(encoding="utf-8").replace("\r\n", "\n")

target = '''def _format_signature_hint(problem: dict[str, Any], lang: str) -> str:
    """Derive exact LeetCode class and method signature to constrain the LLM generation."""
    try:
        from .dynamic_harness import extract_problem_metadata
        meta = extract_problem_metadata(problem)
        if not meta:
            return ""

        fn = meta.function_name
        params = meta.parameters
        ret = meta.return_type

        def py_type(t: str) -> str:
            if "char[][]" in t or "string[][]" in t: return "List[List[str]]"
            if "int[][]" in t: return "List[List[int]]"
            if "char[]" in t or "string[]" in t: return "List[str]"
            if "int[]" in t: return "List[int]"
            if "bool" in t: return "bool"
            if "string" in t or "char" in t: return "str"
            if "int" in t: return "int"
            if "float" in t: return "float"
            return "Any"

        def java_type(t: str) -> str:
            if "char[][]" in t: return "char[][]"
            if "int[][]" in t: return "int[][]"
            if "char[]" in t: return "char[]"
            if "string[]" in t: return "String[]"
            if "int[]" in t: return "int[]"
            if "bool" in t: return "boolean"
            if "string" in t: return "String"
            if "char" in t: return "char"
            if "int" in t: return "int"
            if "float" in t: return "double"
            return "Object"

        def cpp_type(t: str) -> str:
            if "char[][]" in t: return "vector<vector<char>>&"
            if "int[][]" in t: return "vector<vector<int>>&"
            if "char[]" in t: return "vector<char>&"
            if "string[]" in t: return "vector<string>&"
            if "int[]" in t: return "vector<int>&"
            if "bool" in t: return "bool"
            if "string" in t: return "string"
            if "char" in t: return "char"
            if "int" in t: return "int"
            if "float" in t: return "double"
            return "auto"

        def ts_type(t: str) -> str:
            if "char[][]" in t or "string[][]" in t: return "string[][]"
            if "int[][]" in t: return "number[][]"
            if "char[]" in t or "string[]" in t: return "string[]"
            if "int[]" in t: return "number[]"
            if "bool" in t: return "boolean"
            if "string" in t or "char" in t: return "string"
            if "int" in t or "float" in t: return "number"
            return "any"

        if lang == "python":
            args = ", ".join(f"{p.name}: {py_type(p.type_name)}" for p in params)
            return f"class Solution:\\n    def {fn}(self, {args}) -> {py_type(ret)}:"
        elif lang == "java":
            args = ", ".join(f"{java_type(p.type_name)} {p.name}" for p in params)
            return f"class Solution {{\\n    public {java_type(ret)} {fn}({args}) {{\\n        // code\\n    }}\\n}}"
        elif lang == "cpp":
            args = ", ".join(f"{cpp_type(p.type_name)} {p.name}" for p in params)
            ret_cpp = cpp_type(ret).rstrip("&")
            return f"class Solution {{\\npublic:\\n    {ret_cpp} {fn}({args}) {{\\n        // code\\n    }}\\n}};"
        elif lang == "typescript":
            args = ", ".join(f"{p.name}: {ts_type(p.type_name)}" for p in params)
            return f"class Solution {{\\n    {fn}({args}): {ts_type(ret)} {{\\n        // code\\n    }}\\n}}"
        return ""'''

replacement = '''def _format_signature_hint(problem: dict[str, Any], lang: str) -> str:
    """Derive exact LeetCode class and method signature to constrain the LLM generation."""
    try:
        from .dynamic_harness import extract_problem_spec
        from .type_registry import TypeRegistry
        spec = extract_problem_spec(problem)
        if not spec:
            return ""

        fn = spec.function_name
        params = spec.parameters
        ret = spec.return_type

        if lang == "python":
            args = ", ".join(f"{p.name}: {TypeRegistry.to_python(p.type_name)}" for p in params)
            return f"class Solution:\\n    def {fn}(self, {args}) -> {TypeRegistry.to_python(ret)}:"
        elif lang == "java":
            args = ", ".join(f"{TypeRegistry.to_java(p.type_name)} {p.name}" for p in params)
            return f"class Solution {{\\n    public {TypeRegistry.to_java(ret)} {fn}({args}) {{\\n        // code\\n    }}\\n}}"
        elif lang == "cpp":
            args = ", ".join(f"{TypeRegistry.to_cpp(p.type_name, is_param=True)} {p.name}" for p in params)
            return f"class Solution {{\\npublic:\\n    {TypeRegistry.to_cpp(ret, is_param=False)} {fn}({args}) {{\\n        // code\\n    }}\\n}};"
        elif lang == "typescript":
            args = ", ".join(f"{p.name}: {TypeRegistry.to_typescript(p.type_name)}" for p in params)
            return f"class Solution {{\\n    {fn}({args}): {TypeRegistry.to_typescript(ret)} {{\\n        // code\\n    }}\\n}}"
        return ""'''

assert target in content, "target not found in llm.py"
content = content.replace(target, replacement, 1)

llm_path.write_text(content, encoding="utf-8")
print("Successfully updated llm.py with TypeRegistry!")

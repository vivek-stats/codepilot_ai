"""Universal Type Registry for CodePilot AI Stage 9.

Translates normalized problem type descriptors into language-specific types,
constructors, signatures, and literal declarations for Python, Java, C++, and TypeScript.
"""
from __future__ import annotations

import re
from typing import Any


class TypeRegistry:
    """Central registry and translator for LeetCode algorithmic types."""

    @staticmethod
    def normalize_type_descriptor(raw_type: str) -> str:
        """Normalize type string from various representations into canonical format."""
        s = raw_type.strip()
        # Common LeetCode aliases
        if s in ("integer", "number", "long"):
            return "int"
        if s in ("boolean",):
            return "bool"
        if s in ("str", "String"):
            return "string"
        if s in ("character", "Character"):
            return "char"
        if s in ("List[int]", "int[]", "vector<int>", "Array<number>"):
            return "int[]"
        if s in ("List[str]", "List[string]", "String[]", "string[]", "vector<string>"):
            return "string[]"
        if s in ("List[List[int]]", "int[][]", "vector<vector<int>>"):
            return "int[][]"
        if s in ("List[List[str]]", "List[List[string]]", "char[][]", "vector<vector<char>>"):
            return "char[][]"
        if s in ("List[List[String]]", "string[][]", "vector<vector<string>>"):
            return "string[][]"
        if s in ("ListNode", "Optional[ListNode]", "ListNode*", "ListNode | null"):
            return "ListNode"
        if s in ("List[ListNode]", "List[Optional[ListNode]]", "ListNode[]", "vector<ListNode*>"):
            return "ListNode[]"
        if s in ("TreeNode", "Optional[TreeNode]", "TreeNode*", "TreeNode | null"):
            return "TreeNode"
        if s in ("Node", "Optional[Node]", "Node*", "Node | null"):
            return "Node"
        if s in ("None", "void"):
            return "void"
        return s

    @staticmethod
    def to_python(t: str) -> str:
        """Map canonical type to Python 3.12 typing annotation."""
        t_norm = TypeRegistry.normalize_type_descriptor(t)
        if t_norm == "int":
            return "int"
        if t_norm == "float":
            return "float"
        if t_norm == "bool":
            return "bool"
        if t_norm in ("string", "char"):
            return "str"
        if t_norm == "int[]":
            return "List[int]"
        if t_norm == "int[][]":
            return "List[List[int]]"
        if t_norm in ("char[]", "string[]"):
            return "List[str]"
        if t_norm in ("char[][]", "string[][]"):
            return "List[List[str]]"
        if t_norm == "ListNode":
            return "Optional[ListNode]"
        if t_norm == "ListNode[]":
            return "List[Optional[ListNode]]"
        if t_norm == "TreeNode":
            return "Optional[TreeNode]"
        if t_norm == "Node":
            return "Optional['Node']"
        if t_norm == "void":
            return "None"
        return "Any"

    @staticmethod
    def to_java(t: str, boxed: bool = False) -> str:
        """Map canonical type to Java 17 type declaration."""
        t_norm = TypeRegistry.normalize_type_descriptor(t)
        if t_norm == "int":
            return "Integer" if boxed else "int"
        if t_norm == "float":
            return "Double" if boxed else "double"
        if t_norm == "bool":
            return "Boolean" if boxed else "boolean"
        if t_norm == "string":
            return "String"
        if t_norm == "char":
            return "Character" if boxed else "char"
        if t_norm == "int[]":
            return "int[]"
        if t_norm == "int[][]":
            return "int[][]"
        if t_norm == "char[]":
            return "char[]"
        if t_norm == "char[][]":
            return "char[][]"
        if t_norm == "string[]":
            return "String[]"
        if t_norm == "string[][]":
            return "List<List<String>>" if boxed else "String[][]"
        if t_norm == "ListNode":
            return "ListNode"
        if t_norm == "ListNode[]":
            return "ListNode[]"
        if t_norm == "TreeNode":
            return "TreeNode"
        if t_norm == "Node":
            return "Node"
        if t_norm == "void":
            return "void"
        return "Object"

    @staticmethod
    def to_cpp(t: str, is_param: bool = True) -> str:
        """Map canonical type to C++17 type declaration."""
        t_norm = TypeRegistry.normalize_type_descriptor(t)
        ref = "&" if is_param else ""
        if t_norm == "int":
            return "int"
        if t_norm == "float":
            return "double"
        if t_norm == "bool":
            return "bool"
        if t_norm == "string":
            return f"string{ref}"
        if t_norm == "char":
            return "char"
        if t_norm == "int[]":
            return f"vector<int>{ref}"
        if t_norm == "int[][]":
            return f"vector<vector<int>>{ref}"
        if t_norm == "char[]":
            return f"vector<char>{ref}"
        if t_norm == "char[][]":
            return f"vector<vector<char>>{ref}"
        if t_norm == "string[]":
            return f"vector<string>{ref}"
        if t_norm == "string[][]":
            return f"vector<vector<string>>{ref}"
        if t_norm == "ListNode":
            return "ListNode*"
        if t_norm == "ListNode[]":
            return f"vector<ListNode*>{ref}"
        if t_norm == "TreeNode":
            return "TreeNode*"
        if t_norm == "Node":
            return "Node*"
        if t_norm == "void":
            return "void"
        return "auto"

    @staticmethod
    def to_typescript(t: str) -> str:
        """Map canonical type to TypeScript type annotation."""
        t_norm = TypeRegistry.normalize_type_descriptor(t)
        if t_norm in ("int", "float"):
            return "number"
        if t_norm == "bool":
            return "boolean"
        if t_norm in ("string", "char"):
            return "string"
        if t_norm == "int[]":
            return "number[]"
        if t_norm == "int[][]":
            return "number[][]"
        if t_norm in ("char[]", "string[]"):
            return "string[]"
        if t_norm in ("char[][]", "string[][]"):
            return "string[][]"
        if t_norm == "ListNode":
            return "ListNode | null"
        if t_norm == "ListNode[]":
            return "(ListNode | null)[]"
        if t_norm == "TreeNode":
            return "TreeNode | null"
        if t_norm == "Node":
            return "Node | null"
        if t_norm == "void":
            return "void"
        return "any"

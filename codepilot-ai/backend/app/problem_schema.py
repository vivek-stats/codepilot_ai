"""Universal Problem Type System and Normalized Schema for CodePilot AI Stage 9.

Defines the normalized intermediate representation for LeetCode algorithmic problems,
handling arbitrary data structures, input/output serialization, mutation contracts,
and verification comparison strategies.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Literal


class ProblemStructure(str, Enum):
    """Categorization of primary data structure or algorithm paradigm."""
    PRIMITIVE_ARRAY = "primitive_array"
    STRING = "string"
    LINKED_LIST = "linked_list"
    BINARY_TREE = "binary_tree"
    NARY_TREE = "nary_tree"
    GRAPH = "graph"
    MATRIX = "matrix"
    INTERVAL = "interval"
    IN_PLACE_ARRAY = "in_place_array"
    IN_PLACE_MATRIX = "in_place_matrix"
    CUSTOM = "custom"


class ComparisonStrategy(str, Enum):
    """Strict verification strategy chosen according to problem contract."""
    EXACT = "exact"
    UNORDERED_LIST = "unordered_list"
    UNORDERED_MATRIX = "unordered_matrix"
    FLOAT_TOLERANCE = "float_tolerance"
    LINKED_LIST_EQUALITY = "linked_list_equality"
    TREE_EQUALITY = "tree_equality"
    GRAPH_ISOMORPHISM = "graph_isomorphism"
    IN_PLACE_MUTATION = "in_place_mutation"
    IN_PLACE_SLICE = "in_place_slice"


class TestOrigin(str, Enum):
    """Provenance and authority of test case data."""
    OFFICIAL_EXAMPLE = "official_example"
    REFERENCE_ORACLE = "reference_oracle"
    EDGE_CASE = "edge_case"
    CURATED_FIXTURE = "curated_fixture"
    UNVERIFIED = "unverified"


@dataclass
class ParamSpec:
    """Specification of a single method parameter."""
    name: str
    type_name: str
    is_mutation_target: bool = False
    description: str = ""


@dataclass
class TestCaseSpec:
    """A verified, typed test case with full provenance tracking."""
    inputs: list[Any]
    expected: Any
    origin: TestOrigin = TestOrigin.OFFICIAL_EXAMPLE
    input_names: list[str] = field(default_factory=list)
    description: str = ""
    # In-place verification metadata
    expected_mutated_args: dict[int, Any] = field(default_factory=dict)
    slice_length_arg_index: int | None = None


@dataclass
class UniversalProblemSpec:
    """Normalized intermediate problem representation for universal execution."""
    problem_id: str
    title: str
    function_name: str
    parameters: list[ParamSpec]
    return_type: str
    structure: ProblemStructure
    comparison_strategy: ComparisonStrategy
    test_cases: list[TestCaseSpec]
    class_name: str = "Solution"
    float_tolerance: float = 1e-5
    in_place_param_index: int | None = None
    returns_length_for_slice: bool = False
    order_agnostic: bool = False
    constraints: str = ""
    difficulty: str = "Medium"
    topics: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "problem_id": self.problem_id,
            "title": self.title,
            "function_name": self.function_name,
            "class_name": self.class_name,
            "parameters": [
                {"name": p.name, "type_name": p.type_name, "is_mutation_target": p.is_mutation_target}
                for p in self.parameters
            ],
            "return_type": self.return_type,
            "structure": self.structure.value,
            "comparison_strategy": self.comparison_strategy.value,
            "test_cases_count": len(self.test_cases),
            "test_cases": [
                {
                    "inputs": tc.inputs,
                    "expected": tc.expected,
                    "origin": tc.origin.value,
                    "input_names": tc.input_names,
                    "description": tc.description,
                }
                for tc in self.test_cases
            ],
            "float_tolerance": self.float_tolerance,
            "in_place_param_index": self.in_place_param_index,
            "returns_length_for_slice": self.returns_length_for_slice,
            "difficulty": self.difficulty,
            "topics": self.topics,
        }

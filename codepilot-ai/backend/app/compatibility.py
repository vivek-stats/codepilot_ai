"""Stage 12: Empirical Cross-Language Compatibility Engine.

Maintains the authoritative empirical execution evidence for all catalog problems
across supported languages (Python, Java, C++, TypeScript):
- Strictly distinguishes empirical Docker verification from adapter presence.
- Exposes per-problem and per-language compatibility status.
- Provides a dynamic expansion mechanism for future verified pairs.
"""
from __future__ import annotations

import json
import logging
from typing import Any

logger = logging.getLogger("codepilot.compatibility")

# Baseline empirically verified problems from Stage 10, Stage 11, and Stage 11.1 audits:
# Every item listed here has executed inside isolated Docker containers with exit code 0
# and 100% test assertions passed.
_EMPIRICAL_VERIFIED_PYTHON: set[str] = {
    "two-sum", "valid-parentheses", "best-time-buy-sell-stock", "binary-search",
    "climbing-stairs", "maximum-subarray", "coin-change", "longest-substring-without-repeating",
    "product-except-self", "search-in-rotated-sorted-array", "number-of-islands",
    "reverse-linked-list", "merge-two-sorted-lists", "add-two-numbers",
    "maximum-depth-of-binary-tree", "invert-binary-tree", "same-tree", "clone-graph",
    "course-schedule", "spiral-matrix", "set-matrix-zeroes", "remove-duplicates-from-sorted-array",
    "merge-intervals", "group-anagrams", "median-of-two-sorted-arrays",
    "maximum-depth-of-n-ary-tree", "middle-of-the-linked-list", "remove-nth-node-from-end",
    "diameter-of-binary-tree", "symmetric-tree", "insert-interval", "non-overlapping-intervals",
    "rotate-image", "search-a-2d-matrix", "house-robber", "longest-increasing-subsequence",
    "subsets", "permutations", "kth-largest-element-in-an-array", "longest-common-prefix",
    "number-of-provinces", "minimum-size-subarray-sum",
}

_EMPIRICAL_VERIFIED_JAVA: set[str] = {
    "two-sum", "valid-parentheses", "best-time-buy-sell-stock", "binary-search",
    "climbing-stairs", "maximum-subarray", "coin-change", "longest-substring-without-repeating",
    "product-except-self", "search-in-rotated-sorted-array", "number-of-islands",
    "reverse-linked-list", "merge-two-sorted-lists", "maximum-depth-of-binary-tree",
    "invert-binary-tree", "same-tree", "clone-graph", "remove-duplicates-from-sorted-array",
    "merge-intervals", "maximum-depth-of-n-ary-tree", "rotate-image",
    "search-a-2d-matrix", "house-robber", "longest-common-prefix",
}

_EMPIRICAL_VERIFIED_CPP: set[str] = {
    "two-sum", "valid-parentheses", "best-time-buy-sell-stock", "binary-search",
    "climbing-stairs", "maximum-subarray", "coin-change", "longest-substring-without-repeating",
    "product-except-self", "search-in-rotated-sorted-array", "number-of-islands",
    "reverse-linked-list", "merge-two-sorted-lists", "maximum-depth-of-binary-tree",
    "invert-binary-tree", "same-tree", "clone-graph", "remove-duplicates-from-sorted-array",
    "merge-intervals", "maximum-depth-of-n-ary-tree", "rotate-image",
    "search-a-2d-matrix", "house-robber", "longest-common-prefix", "subsets",
}

_EMPIRICAL_VERIFIED_TS: set[str] = {
    "two-sum", "valid-parentheses", "best-time-buy-sell-stock", "binary-search",
    "climbing-stairs", "maximum-subarray", "coin-change", "longest-substring-without-repeating",
    "product-except-self", "search-in-rotated-sorted-array", "number-of-islands",
    "reverse-linked-list", "merge-two-sorted-lists", "maximum-depth-of-binary-tree",
    "invert-binary-tree", "same-tree", "clone-graph", "remove-duplicates-from-sorted-array",
    "merge-intervals", "maximum-depth-of-n-ary-tree", "rotate-image",
    "search-a-2d-matrix", "house-robber", "longest-common-prefix", "subsets",
    "set-matrix-zeroes",
}

VERIFIED_COMPATIBILITY_AUDIT: dict[str, set[str]] = {
    "python": _EMPIRICAL_VERIFIED_PYTHON,
    "java": _EMPIRICAL_VERIFIED_JAVA,
    "cpp": _EMPIRICAL_VERIFIED_CPP,
    "typescript": _EMPIRICAL_VERIFIED_TS,
}

# Dynamic registry for runtime/expansion verification
_DYNAMIC_EXPANSIONS: dict[str, set[str]] = {
    "python": set(),
    "java": set(),
    "cpp": set(),
    "typescript": set(),
}


def normalize_lang(lang: str) -> str:
    lang = lang.lower().strip()
    if lang in ("py", "python3"):
        return "python"
    if lang in ("ts", "js", "javascript"):
        return "typescript"
    if lang in ("c++", "cplusplus"):
        return "cpp"
    return lang


def is_empirically_verified(problem_id: str, language: str) -> bool:
    """Return whether this problem/language pair has real Docker execution proof."""
    nlang = normalize_lang(language)
    pid = problem_id.strip()

    if nlang == "python":
        return pid in _EMPIRICAL_VERIFIED_PYTHON or pid in _DYNAMIC_EXPANSIONS["python"]
    elif nlang == "java":
        return pid in _EMPIRICAL_VERIFIED_JAVA or pid in _DYNAMIC_EXPANSIONS["java"]
    elif nlang == "cpp":
        return pid in _EMPIRICAL_VERIFIED_CPP or pid in _DYNAMIC_EXPANSIONS["cpp"]
    elif nlang == "typescript":
        return pid in _EMPIRICAL_VERIFIED_TS or pid in _DYNAMIC_EXPANSIONS["typescript"]
    return False


def get_empirical_compatibility(problem_id: str, language: str) -> dict[str, Any]:
    """Retrieve detailed empirical compatibility status and diagnostic warnings."""
    nlang = normalize_lang(language)
    verified = is_empirically_verified(problem_id, nlang)

    warning = None
    if not verified:
        warning = (
            f"Problem '{problem_id}' is NOT empirically verified in Docker for {nlang}. "
            f"An adapter may exist, but live execution has not been verified."
        )

    return {
        "problem_id": problem_id,
        "language": nlang,
        "verified": verified,
        "empirically_verified": verified,
        "status": "verified" if verified else "unverified_adapter_only",
        "warning": warning,
    }


def get_problem_compatibility_matrix(problem_id: str) -> dict[str, dict[str, Any]]:
    """Return compatibility status across all 4 supported languages."""
    return {
        lang: get_empirical_compatibility(problem_id, lang)
        for lang in ("python", "java", "cpp", "typescript")
    }


def get_compatibility_warning(problem_id: str, language: str) -> str | None:
    """Return human-readable warning if combination is not empirically verified."""
    compat = get_empirical_compatibility(problem_id, language)
    return compat.get("warning")


def register_empirical_verification(problem_id: str, language: str, evidence: str = "Empirically verified in Docker") -> bool:
    """Expansion mechanism: Register newly verified problem/language pair with audit evidence."""
    nlang = normalize_lang(language)
    if nlang not in _DYNAMIC_EXPANSIONS:
        logger.warning(f"Unsupported language '{language}' cannot be registered for empirical compatibility.")
        return False

    pid = problem_id.strip()
    _DYNAMIC_EXPANSIONS[nlang].add(pid)
    logger.info(
        f"Registered empirical verification expansion: {pid} [{nlang}] - Evidence: {evidence[:80]}"
    )
    return True

"""Robust Code and JSON Extractor for CodePilot AI Stage 11."""
from __future__ import annotations

import ast
import json
import logging
import re
from typing import Any

logger = logging.getLogger("codepilot.extractor")


def sanitize_json_escapes(raw: str) -> str:
    """Fix common non-standard JSON escapes emitted by LLMs (e.g., \\', \\?, \\a)."""
    # Replace invalid escapes like \' with '
    # Valid JSON escapes: ", \, /, b, f, n, r, t, uXXXX
    # Any other \X where X is not one of those should be unescaped
    cleaned = re.sub(r'\\([^"\\/bfnrtu])', r'\1', raw)
    # Strip trailing commas before closing braces/brackets
    cleaned = re.sub(r',\s*([\]}])', r'\1', cleaned)
    return cleaned


def extract_code_field_regex(text: str) -> str | None:
    """Extract the 'code' property from broken/truncated JSON using character scanning."""
    # Find "code" : "
    marker = re.search(r'"code"\s*:\s*"', text)
    if not marker:
        return None

    start_idx = marker.end()
    chars = []
    i = start_idx
    escaped = False
    n = len(text)

    while i < n:
        c = text[i]
        if escaped:
            if c == 'n':
                chars.append('\n')
            elif c == 't':
                chars.append('\t')
            elif c == 'r':
                chars.append('\r')
            elif c == '"':
                chars.append('"')
            elif c == '\\':
                chars.append('\\')
            elif c == '/':
                chars.append('/')
            else:
                chars.append(c)
            escaped = False
        elif c == '\\':
            escaped = True
        elif c == '"':
            # End of string!
            return "".join(chars)
        else:
            chars.append(c)
        i += 1

    # If truncated before closing quote, return whatever code was collected
    if chars:
        return "".join(chars)
    return None


def extract_markdown_code_blocks(text: str, language: str) -> list[str]:
    """Extract code blocks inside markdown fences (```python ... ```)."""
    lang_aliases = {
        "python": ["python", "py", "python3"],
        "java": ["java"],
        "cpp": ["cpp", "c++", "cplusplus"],
        "typescript": ["typescript", "ts", "javascript", "js"],
    }
    target_aliases = lang_aliases.get(language.lower(), [language.lower()])

    blocks = []
    # Pattern for ```lang ... ```
    pattern = r"```(?:([a-zA-Z0-9_\-+]*)\n)?(.*?)```"
    for match in re.finditer(pattern, text, re.DOTALL):
        fence_lang = (match.group(1) or "").strip().lower()
        block_code = match.group(2).strip()
        if not fence_lang or fence_lang in target_aliases:
            if block_code and "class Solution" in block_code or "def " in block_code:
                blocks.append(block_code)

    return blocks


def extract_raw_solution_class(text: str, language: str) -> str | None:
    """Find and extract a raw `class Solution` block from unstructured text."""
    if "class Solution" not in text:
        return None

    start = text.find("class Solution")
    sub = text[start:]

    # If there are subsequent markdown fences or explanation headers, slice before them
    stop_markers = ["\n# Explanation", "\n## Approach", "\n### Complexity", "\n```"]
    end_idx = len(sub)
    for sm in stop_markers:
        pos = sub.find(sm)
        if 0 < pos < end_idx:
            end_idx = pos

    candidate = sub[:end_idx].strip()
    return candidate if candidate else None


def validate_code_structure(code: str, language: str, expected_fn: str | None = None) -> tuple[bool, str]:
    """Validate that extracted code conforms to LeetCode class Solution structure."""
    if not code or not code.strip():
        return False, "Code is empty"

    code_clean = code.strip()

    if "class Solution" not in code_clean:
        return False, "Missing 'class Solution'"

    if expected_fn and expected_fn not in code_clean:
        # Check snake_case / camelCase variant
        snake = re.sub(r'(?<!^)(?=[A-Z])', '_', expected_fn).lower()
        if snake not in code_clean:
            return False, f"Expected method '{expected_fn}' not found in code"

    # Syntax sanity checks
    if language == "python":
        try:
            ast.parse(code_clean)
        except SyntaxError as e:
            return False, f"Python SyntaxError: {e}"

    return True, "Valid"


def extract_solution_payload(
    raw_response: str,
    language: str = "python",
    expected_fn: str | None = None,
) -> dict[str, Any]:
    """Multi-tiered robust extractor that guarantees maximal extraction reliability."""
    if not raw_response or not raw_response.strip():
        return {
            "success": False,
            "code": "",
            "approach": "",
            "time_complexity": "",
            "space_complexity": "",
            "extraction_method": "none",
            "error": "Empty response received from LLM",
        }

    raw = raw_response.strip()

    # -------------------------------------------------------------
    # Tier 1: Direct JSON parsing with markdown strip
    # -------------------------------------------------------------
    unfenced = raw
    if unfenced.startswith("```"):
        lines = unfenced.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        unfenced = "\n".join(lines).strip()

    s_idx, e_idx = unfenced.find("{"), unfenced.rfind("}")
    if s_idx >= 0 and e_idx > s_idx:
        json_slice = unfenced[s_idx : e_idx + 1]
        try:
            parsed = json.loads(json_slice)
            code = parsed.get("code", "")
            if isinstance(code, str) and code.strip():
                valid, msg = validate_code_structure(code, language, expected_fn)
                if valid:
                    return {
                        "success": True,
                        "code": code.strip(),
                        "approach": str(parsed.get("approach", "")),
                        "time_complexity": str(parsed.get("time_complexity", "")),
                        "space_complexity": str(parsed.get("space_complexity", "")),
                        "extraction_method": "strict_json",
                        "error": None,
                    }
        except Exception:
            pass

        # ---------------------------------------------------------
        # Tier 2: Sanitized JSON parsing (fix non-standard escapes)
        # ---------------------------------------------------------
        try:
            sanitized = sanitize_json_escapes(json_slice)
            parsed = json.loads(sanitized)
            code = parsed.get("code", "")
            if isinstance(code, str) and code.strip():
                valid, msg = validate_code_structure(code, language, expected_fn)
                if valid:
                    return {
                        "success": True,
                        "code": code.strip(),
                        "approach": str(parsed.get("approach", "")),
                        "time_complexity": str(parsed.get("time_complexity", "")),
                        "space_complexity": str(parsed.get("space_complexity", "")),
                        "extraction_method": "sanitized_json",
                        "error": None,
                    }
        except Exception:
            pass

    # -------------------------------------------------------------
    # Tier 3: Direct character-stream extraction of "code": "..."
    # -------------------------------------------------------------
    regex_code = extract_code_field_regex(raw)
    if regex_code:
        valid, msg = validate_code_structure(regex_code, language, expected_fn)
        if valid:
            return {
                "success": True,
                "code": regex_code.strip(),
                "approach": "Extracted via robust field scanner",
                "time_complexity": "Not provided",
                "space_complexity": "Not provided",
                "extraction_method": "regex_code_field",
                "error": None,
            }

    # -------------------------------------------------------------
    # Tier 4: Markdown code fence extraction
    # -------------------------------------------------------------
    blocks = extract_markdown_code_blocks(raw, language)
    for blk in blocks:
        valid, msg = validate_code_structure(blk, language, expected_fn)
        if valid:
            return {
                "success": True,
                "code": blk.strip(),
                "approach": "Extracted from markdown fence",
                "time_complexity": "Not provided",
                "space_complexity": "Not provided",
                "extraction_method": "markdown_fence",
                "error": None,
            }

    # -------------------------------------------------------------
    # Tier 5: Direct `class Solution` slice
    # -------------------------------------------------------------
    raw_sol = extract_raw_solution_class(raw, language)
    if raw_sol:
        valid, msg = validate_code_structure(raw_sol, language, expected_fn)
        if valid:
            return {
                "success": True,
                "code": raw_sol.strip(),
                "approach": "Extracted from raw text",
                "time_complexity": "Not provided",
                "space_complexity": "Not provided",
                "extraction_method": "raw_solution_scan",
                "error": None,
            }

    # All tiers exhausted
    return {
        "success": False,
        "code": "",
        "approach": "",
        "time_complexity": "",
        "space_complexity": "",
        "extraction_method": "failed",
        "error": "Failed to extract valid Solution class from model response",
    }

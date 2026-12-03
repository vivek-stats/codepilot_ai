"""Diagnostic Feedback, Failure Classification, and Bounded Self-Repair for CodePilot AI Stage 11."""
from __future__ import annotations

import enum
import logging
import re
import time
from typing import Any

import httpx

from .code_extractor import extract_solution_payload
from .config import settings
from .dynamic_harness import extract_problem_spec
from .runner import validate_solutions

logger = logging.getLogger("codepilot.repair")


class FailureClassification(str, enum.Enum):
    PASSED = "passed"
    MALFORMED_MODEL_OUTPUT = "malformed_model_output"
    CODE_EXTRACTION_FAILED = "code_extraction_failed"
    COMPILATION_ERROR = "compilation_error"
    RUNTIME_ERROR = "runtime_error"
    TIMEOUT = "timeout"
    WRONG_ANSWER = "wrong_answer"
    HARNESS_GENERATION_FAILED = "harness_generation_failed"
    ORACLE_UNAVAILABLE = "oracle_unavailable"


def classify_failure(
    val_lang_res: dict[str, Any] | None,
    extraction_res: dict[str, Any] | None = None,
) -> FailureClassification:
    """Classify the failure category with high diagnostic precision."""
    if extraction_res and not extraction_res.get("success", False):
        err = (extraction_res.get("error") or "").lower()
        if "empty" in err or "json" in err:
            return FailureClassification.MALFORMED_MODEL_OUTPUT
        return FailureClassification.CODE_EXTRACTION_FAILED

    if not val_lang_res:
        return FailureClassification.HARNESS_GENERATION_FAILED

    status = val_lang_res.get("status", "failed")
    if status == "passed" and val_lang_res.get("tests_passed", 0) == val_lang_res.get("tests_total", 0) and val_lang_res.get("tests_total", 0) > 0:
        return FailureClassification.PASSED

    if status == "harness_generation_failed":
        return FailureClassification.HARNESS_GENERATION_FAILED

    if status in ("oracle_unavailable", "unsupported"):
        return FailureClassification.ORACLE_UNAVAILABLE

    if val_lang_res.get("timed_out", False) or status == "timeout":
        return FailureClassification.TIMEOUT

    if status == "compile_error" or val_lang_res.get("compile_output"):
        return FailureClassification.COMPILATION_ERROR

    output = val_lang_res.get("output", "") + "\n" + val_lang_res.get("stderr", "")

    if "SyntaxError" in output or "compile" in output.lower():
        return FailureClassification.COMPILATION_ERROR

    # If the output explicitly reports an expected vs got test assertion failure, it is WRONG_ANSWER
    if ("FAIL - expected" in output or "FAIL (Shallow copy" in output) and "ZeroDivisionError" not in output and "IndexError" not in output and "TypeError" not in output and "NameError" not in output:
        return FailureClassification.WRONG_ANSWER

    # Exclude pure harness AssertionError from being categorized as runtime error
    cleaned_output = re.sub(r'AssertionError:\s*Test \d+ failed.*', '', output)
    if "Traceback" in output or "Exception" in cleaned_output or "Error:" in cleaned_output or "runtime_error" in status:
        # Check if the error is from harness assertion
        if "AssertionError" in output and ("FAIL" in output or "expected" in output) and not any(err in output for err in ["ZeroDivisionError", "IndexError", "TypeError", "NameError", "AttributeError", "KeyError", "RecursionError", "NullPointer", "Segmentation"]):
            return FailureClassification.WRONG_ANSWER
        return FailureClassification.RUNTIME_ERROR

    if "FAIL" in output or val_lang_res.get("tests_passed", 0) < val_lang_res.get("tests_total", 0):
        return FailureClassification.WRONG_ANSWER

    return FailureClassification.WRONG_ANSWER


def can_attempt_repair(classification: FailureClassification) -> bool:
    """Determine whether self-repair can reasonably resolve this failure class."""
    unrepairable = {
        FailureClassification.PASSED,
        FailureClassification.HARNESS_GENERATION_FAILED,
        FailureClassification.ORACLE_UNAVAILABLE,
    }
    return classification not in unrepairable


def extract_diagnostic_details(problem: dict[str, Any], val_lang_res: dict[str, Any]) -> dict[str, Any]:
    """Parse out the exact failing test case input, expected output, and actual output."""
    if not val_lang_res:
        return {
            "error_summary": "Initial model output was malformed or failed code extraction",
            "failed_test_index": None,
            "failure_detail": "Failed to extract valid class Solution from model response",
            "failing_input": None,
            "expected_output": None,
        }

    output = val_lang_res.get("output", "") + "\n" + val_lang_res.get("stderr", "")

    # Check for compile or runtime error
    error_summary = ""
    for line in output.splitlines():
        if "Error:" in line or "Exception" in line or "AssertionError" in line:
            error_summary = line.strip()
            break
    if not error_summary and val_lang_res.get("compile_output"):
        error_summary = val_lang_res["compile_output"].splitlines()[0]

    failed_tc_idx = None
    tc_match = re.search(r"TEST\s+(\d+):\s+FAIL(?:\s*-\s*(.*))?", output)
    fail_detail = ""
    if tc_match:
        failed_tc_idx = int(tc_match.group(1))
        fail_detail = (tc_match.group(2) or "").strip()

    test_input = None
    expected_output = None
    if failed_tc_idx and "test_cases" in problem:
        cases = problem["test_cases"]
        if 1 <= failed_tc_idx <= len(cases):
            tc = cases[failed_tc_idx - 1]
            test_input = tc.get("inputs")
            expected_output = tc.get("expected")

    return {
        "error_summary": error_summary or "Test case assertion failure",
        "failed_test_index": failed_tc_idx,
        "failure_detail": fail_detail,
        "failing_input": test_input,
        "expected_output": expected_output,
    }


def build_repair_prompt(
    problem: dict[str, Any],
    language: str,
    failed_code: str,
    classification: FailureClassification,
    diagnostics: dict[str, Any],
    signature_hint: str,
) -> str:
    """Build a detailed, bounded diagnostic prompt informing the LLM of its precise error."""
    diag_lines = [
        f"- Diagnostic Failure Type: {classification.value}",
        f"- Failure Summary: {diagnostics.get('error_summary', 'Assertion failure')}",
    ]
    if diagnostics.get("failure_detail"):
        diag_lines.append(f"- Detail: {diagnostics['failure_detail']}")
    if diagnostics.get("failing_input") is not None:
        diag_lines.append(f"- Failing Test Input: {diagnostics['failing_input']}")
    if diagnostics.get("expected_output") is not None:
        diag_lines.append(f"- Expected Output: {diagnostics['expected_output']}")

    diag_section = "\n".join(diag_lines)

    prompt = f'''Your previous solution in {language} for "{problem["title"]}" failed isolated Docker verification.

Diagnostic Information:
{diag_section}

Your Previous Code:
```{language}
{failed_code}
```

Instructions:
1. Carefully diagnose the error above (e.g. missing import, unhandled edge case, incorrect logic, off-by-one).
2. Write a corrected complete implementation of `class Solution`.
3. You MUST use this EXACT class and method signature:
```{language}
{signature_hint}
```
4. Include any necessary standard imports (e.g. heapq, collections, bisect) within the code if needed.
5. Return ONLY a single valid JSON object with keys: approach, time_complexity, space_complexity, code.
Do NOT wrap code with markdown fences inside the JSON string.
'''
    return prompt


async def execute_bounded_self_repair(
    client: httpx.AsyncClient,
    url: str,
    headers: dict[str, str],
    problem: dict[str, Any],
    language: str,
    initial_code: str,
    initial_val_res: dict[str, Any],
    signature_hint: str,
    max_repair_attempts: int = 2,
    initial_extraction_res: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute bounded iterative repair (max 2 attempts) with diagnostic feedback."""
    current_code = initial_code
    current_val_res = initial_val_res
    repair_history: list[dict[str, Any]] = []

    for attempt in range(1, max_repair_attempts + 1):
        lang_res = current_val_res.get("languages", {}).get(language, {})
        if attempt == 1 and initial_extraction_res and not initial_extraction_res.get("success", False):
            classification = classify_failure(lang_res, initial_extraction_res)
        else:
            classification = classify_failure(lang_res)

        if classification == FailureClassification.PASSED:
            break

        if not can_attempt_repair(classification):
            logger.info(f"Failure class {classification.value} cannot be repaired. Aborting repair loop.")
            break

        diagnostics = extract_diagnostic_details(problem, lang_res)
        prompt = build_repair_prompt(problem, language, current_code, classification, diagnostics, signature_hint)

        logger.info(
            f"Attempting repair #{attempt} for '{problem['id']}' ({classification.value}: {diagnostics.get('error_summary')[:60]})..."
        )

        body = {
            "model": settings.llm_model,
            "temperature": 0.05,  # lower temperature for precision repair
            "stream": False,
            "messages": [
                {"role": "system", "content": "You are an expert competitive programmer fixing a failed LeetCode solution. Return one valid JSON object only."},
                {"role": "user", "content": prompt},
            ],
        }

        repair_start = time.perf_counter()
        raw_repair = ""
        try:
            resp = await client.post(url, headers=headers, json=body)
            resp.raise_for_status()
            data = resp.json()
            raw_repair = data["choices"][0]["message"]["content"]
        except Exception as exc:
            repair_history.append({
                "attempt": attempt,
                "classification": classification.value,
                "error": f"LLM repair request failed: {exc}",
                "repaired": False,
            })
            break

        repair_duration_ms = int((time.perf_counter() - repair_start) * 1000)

        # Extract payload using multi-tiered extractor
        payload = extract_solution_payload(raw_repair, language=language, expected_fn=problem.get("function_name"))
        if not payload["success"]:
            repair_history.append({
                "attempt": attempt,
                "classification": FailureClassification.CODE_EXTRACTION_FAILED.value,
                "error": payload["error"],
                "repaired": False,
                "duration_ms": repair_duration_ms,
            })
            continue

        repaired_code = payload["code"]

        # Run Docker validation on repaired solution
        val_res = validate_solutions(problem, {language: {"code": repaired_code}})
        val_lang = val_res.get("languages", {}).get(language, {})
        new_status = val_lang.get("status", "failed")
        tests_passed = val_lang.get("tests_passed", 0)
        tests_total = val_lang.get("tests_total", 0)

        repaired_successfully = (new_status == "passed" and tests_passed == tests_total and tests_total > 0)

        repair_history.append({
            "attempt": attempt,
            "initial_classification": classification.value,
            "diagnostics_sent": diagnostics.get("error_summary", ""),
            "repaired_code": repaired_code,
            "tests_passed": tests_passed,
            "tests_total": tests_total,
            "status": "passed" if repaired_successfully else "failed",
            "duration_ms": repair_duration_ms,
        })

        current_code = repaired_code
        current_val_res = val_res

        if repaired_successfully:
            logger.info(f"Repair #{attempt} SUCCESS for '{problem['id']}'! ({tests_passed}/{tests_total} tests passed)")
            break
        else:
            logger.warning(f"Repair #{attempt} failed for '{problem['id']}' ({tests_passed}/{tests_total} tests passed).")

    final_lang = current_val_res.get("languages", {}).get(language, {})
    final_passed = (
        final_lang.get("status") == "passed"
        and final_lang.get("tests_passed", 0) == final_lang.get("tests_total", 0)
        and final_lang.get("tests_total", 0) > 0
    )

    return {
        "final_code": current_code,
        "final_validation": current_val_res,
        "final_status": "passed" if final_passed else "failed",
        "repair_attempts": len(repair_history),
        "repair_history": repair_history,
        "repaired": final_passed and len(repair_history) > 0,
    }

"""Stage 11 Full Benchmark: 42 Catalog Problems with Robust Extraction & Bounded Self-Repair.

Evaluates:
- Part A: The 22 original Stage 10 benchmark problems (demonstrating fixes).
- Part B: 20 additional catalog problems (demonstrating breadth and generalization).
Total: 42 problems evaluated through fresh Ollama generation (qwen2.5-coder:3b) and Docker.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import sys
import time
from typing import Any

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

import httpx
from app.catalog import PROBLEMS
from app.config import settings
from app.code_extractor import extract_solution_payload
from app.llm import _format_signature_hint, _request_language
from app.repair import (
    FailureClassification,
    classify_failure,
    can_attempt_repair,
    execute_bounded_self_repair,
)
from app.runner import validate_solutions

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("stage11_benchmark")

# Part A: The 22 original Stage 10 benchmark problems
ORIGINAL_22_IDS = [
    "middle-of-the-linked-list",
    "remove-nth-node-from-end",
    "diameter-of-binary-tree",
    "symmetric-tree",
    "maximum-depth-of-n-ary-tree",
    "clone-graph",
    "course-schedule",
    "number-of-provinces",
    "house-robber",
    "longest-increasing-subsequence",
    "subsets",
    "permutations",
    "insert-interval",
    "non-overlapping-intervals",
    "rotate-image",
    "search-a-2d-matrix",
    "spiral-matrix",
    "set-matrix-zeroes",
    "kth-largest-element-in-an-array",
    "minimum-size-subarray-sum",
    "longest-common-prefix",
    "group-anagrams",
]

# Part B: 20 additional problems from catalog
ADDITIONAL_20_IDS = [
    "two-sum",
    "valid-parentheses",
    "best-time-buy-sell-stock",
    "binary-search",
    "climbing-stairs",
    "maximum-subarray",
    "coin-change",
    "longest-substring-without-repeating",
    "product-except-self",
    "search-in-rotated-sorted-array",
    "number-of-islands",
    "reverse-linked-list",
    "merge-two-sorted-lists",
    "add-two-numbers",
    "maximum-depth-of-binary-tree",
    "invert-binary-tree",
    "same-tree",
    "remove-duplicates-from-sorted-array",
    "merge-intervals",
    "median-of-two-sorted-arrays",
]


async def evaluate_problem_with_repair(
    client: httpx.AsyncClient,
    url: str,
    headers: dict[str, str],
    problem: dict[str, Any],
    group_name: str,
    lang: str = "python",
) -> dict[str, Any]:
    prob_id = problem["id"]
    title = problem["title"]
    logger.info(f"[{group_name}] Evaluating {prob_id} ({title})...")

    gen_start = time.perf_counter()
    gen_result = None
    gen_error = None

    try:
        gen_result = await _request_language(client, url, headers, problem, lang)
    except Exception as exc:
        gen_error = f"{type(exc).__name__}: {str(exc)}"
        logger.warning(f"Generation exception for {prob_id}: {gen_error}")

    gen_duration_ms = int((time.perf_counter() - gen_start) * 1000)

    # Initial extraction check
    if not gen_result or "code" not in gen_result:
        return {
            "problem_id": prob_id,
            "title": title,
            "group": group_name,
            "category": problem.get("topics", ["Unknown"])[0],
            "difficulty": problem.get("difficulty", "Unknown"),
            "initial_status": "inconclusive",
            "initial_classification": FailureClassification.MALFORMED_MODEL_OUTPUT.value,
            "initial_tests_passed": 0,
            "initial_tests_total": len(problem.get("test_cases", [])),
            "generation_duration_ms": gen_duration_ms,
            "first_attempt_passed": False,
            "repair_attempted": False,
            "repaired": False,
            "repair_attempts": 0,
            "repair_duration_ms": 0,
            "final_status": "inconclusive",
            "final_tests_passed": 0,
            "final_tests_total": len(problem.get("test_cases", [])),
            "error": gen_error,
        }

    initial_code = gen_result["code"]
    approach = gen_result.get("approach", "")
    time_comp = gen_result.get("time_complexity", "")
    space_comp = gen_result.get("space_complexity", "")
    provenance = gen_result.get("provenance", {})

    # Initial Docker validation
    val_res = validate_solutions(problem, {lang: {"code": initial_code}})
    lang_res = val_res.get("languages", {}).get(lang, {})
    initial_status = lang_res.get("status", "failed")
    initial_passed = lang_res.get("tests_passed", 0)
    initial_total = lang_res.get("tests_total", 0)
    exec_duration_ms = lang_res.get("duration_ms", 0)

    classification = classify_failure(lang_res)
    first_attempt_passed = (initial_status == "passed" and initial_passed == initial_total and initial_total > 0)

    logger.info(
        f"Initial run for {prob_id}: {'PASS' if first_attempt_passed else 'FAIL'} "
        f"({initial_passed}/{initial_total} passed in {exec_duration_ms}ms) [{classification.value}]"
    )

    # Self-repair logic
    repair_attempted = False
    repaired = False
    repair_attempts = 0
    repair_duration_ms = 0
    repair_history: list[dict[str, Any]] = []
    final_code = initial_code
    final_val_res = val_res
    final_passed_count = initial_passed
    final_total_count = initial_total
    final_status = "passed" if first_attempt_passed else "failed"

    if not first_attempt_passed and can_attempt_repair(classification):
        repair_attempted = True
        logger.info(f"Triggering bounded self-repair for {prob_id}...")
        sig_hint = _format_signature_hint(problem, lang)
        rep_start = time.perf_counter()

        repair_out = await execute_bounded_self_repair(
            client,
            url,
            headers,
            problem,
            lang,
            initial_code,
            val_res,
            sig_hint,
            max_repair_attempts=2,
        )

        repair_duration_ms = int((time.perf_counter() - rep_start) * 1000)
        final_code = repair_out["final_code"]
        final_val_res = repair_out["final_validation"]
        final_status = repair_out["final_status"]
        repaired = repair_out["repaired"]
        repair_attempts = repair_out["repair_attempts"]
        repair_history = repair_out["repair_history"]

        rep_lang = final_val_res.get("languages", {}).get(lang, {})
        final_passed_count = rep_lang.get("tests_passed", 0)
        final_total_count = rep_lang.get("tests_total", 0)

    return {
        "problem_id": prob_id,
        "title": title,
        "group": group_name,
        "category": problem.get("topics", ["Unknown"])[0],
        "difficulty": problem.get("difficulty", "Unknown"),
        "initial_status": "passed" if first_attempt_passed else "failed",
        "initial_classification": classification.value,
        "initial_tests_passed": initial_passed,
        "initial_tests_total": initial_total,
        "generation_duration_ms": gen_duration_ms,
        "docker_execution_duration_ms": exec_duration_ms,
        "first_attempt_passed": first_attempt_passed,
        "repair_attempted": repair_attempted,
        "repaired": repaired,
        "repair_attempts": repair_attempts,
        "repair_duration_ms": repair_duration_ms,
        "repair_history": repair_history,
        "final_status": final_status,
        "final_tests_passed": final_passed_count,
        "final_tests_total": final_total_count,
        "approach": approach,
        "time_complexity": time_comp,
        "space_complexity": space_comp,
        "initial_code_snippet": initial_code[:120] + "...",
        "final_code_snippet": final_code[:120] + "...",
    }


async def main():
    logger.info("=== STARTING STAGE 11 FULL BENCHMARK (42 PROBLEMS) ===")
    problems_by_id = {p["id"]: p for p in PROBLEMS}

    url = settings.llm_base_url.rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {settings.llm_api_key}", "Content-Type": "application/json"}

    results_original_22 = []
    results_additional_20 = []

    async with httpx.AsyncClient(timeout=180.0) as client:
        # Part A: Original 22 Problems
        logger.info("--- PART A: Evaluating Original 22 Stage 10 Problems ---")
        for idx, pid in enumerate(ORIGINAL_22_IDS, 1):
            prob = problems_by_id[pid]
            res = await evaluate_problem_with_repair(client, url, headers, prob, "Original 22", "python")
            results_original_22.append(res)

        # Part B: Additional 20 Problems
        logger.info("--- PART B: Evaluating 20 Additional Catalog Problems ---")
        for idx, pid in enumerate(ADDITIONAL_20_IDS, 1):
            prob = problems_by_id[pid]
            res = await evaluate_problem_with_repair(client, url, headers, prob, "Additional 20", "python")
            results_additional_20.append(res)

    all_results = results_original_22 + results_additional_20
    total = len(all_results)

    # Metrics calculation
    first_attempt_passed = sum(1 for r in all_results if r["first_attempt_passed"])
    final_passed = sum(1 for r in all_results if r["final_status"] == "passed")
    repaired_count = sum(1 for r in all_results if r["repaired"])
    repair_attempted_count = sum(1 for r in all_results if r["repair_attempted"])
    final_failed = sum(1 for r in all_results if r["final_status"] == "failed")
    inconclusive = sum(1 for r in all_results if r["final_status"] == "inconclusive")

    avg_gen_time = round(sum(r["generation_duration_ms"] for r in all_results) / total, 1) if total else 0
    repaired_items = [r for r in all_results if r["repair_attempted"]]
    avg_rep_time = (
        round(sum(r["repair_duration_ms"] for r in repaired_items) / len(repaired_items), 1)
        if repaired_items
        else 0
    )
    avg_exec_time = round(sum(r.get("docker_execution_duration_ms", 0) for r in all_results) / total, 1) if total else 0

    scorecard = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "model": settings.llm_model,
        "endpoint": settings.llm_base_url,
        "prompt_version": "v2.1",
        "total_problems_evaluated": total,
        "summary": {
            "first_attempt_pass_rate_percent": round((first_attempt_passed / total) * 100, 2),
            "final_pass_rate_percent": round((final_passed / total) * 100, 2),
            "repair_success_rate_percent": round((repaired_count / repair_attempted_count) * 100, 2)
            if repair_attempted_count
            else 0.0,
            "final_failure_rate_percent": round((final_failed / total) * 100, 2),
            "inconclusive_rate_percent": round((inconclusive / total) * 100, 2),
            "first_attempt_passed_count": first_attempt_passed,
            "final_passed_count": final_passed,
            "repaired_count": repaired_count,
            "repair_attempted_count": repair_attempted_count,
            "final_failed_count": final_failed,
            "inconclusive_count": inconclusive,
            "avg_generation_duration_ms": avg_gen_time,
            "avg_repair_duration_ms": avg_rep_time,
            "avg_docker_execution_duration_ms": avg_exec_time,
        },
        "breakdown_original_22": {
            "first_attempt_passed": sum(1 for r in results_original_22 if r["first_attempt_passed"]),
            "final_passed": sum(1 for r in results_original_22 if r["final_status"] == "passed"),
            "total": len(results_original_22),
        },
        "breakdown_additional_20": {
            "first_attempt_passed": sum(1 for r in results_additional_20 if r["first_attempt_passed"]),
            "final_passed": sum(1 for r in results_additional_20 if r["final_status"] == "passed"),
            "total": len(results_additional_20),
        },
        "results": all_results,
    }

    out_file = r"C:\Users\itsvi\.gemini\antigravity\brain\ef6ff561-5e44-4cfe-a083-51b94629ba2e\scratch\stage11_benchmark_results.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(scorecard, f, indent=2)

    logger.info("=" * 60)
    logger.info("STAGE 11 BENCHMARK COMPLETE!")
    logger.info(f"First-attempt passed: {first_attempt_passed}/{total} ({scorecard['summary']['first_attempt_pass_rate_percent']}%)")
    logger.info(f"Final passed (with repair): {final_passed}/{total} ({scorecard['summary']['final_pass_rate_percent']}%)")
    logger.info(f"Self-repaired successfully: {repaired_count}/{repair_attempted_count}")
    logger.info(f"Saved full scorecard to: {out_file}")
    logger.info("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())

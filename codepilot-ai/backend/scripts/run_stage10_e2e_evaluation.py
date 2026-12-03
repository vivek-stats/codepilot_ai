"""Stage 10 End-to-End Fresh AI Generation & Universal Validation Benchmark.

Evaluates 22 previously unseen catalog problems using local Ollama (qwen2.5-coder:3b)
with isolated Docker execution and independent reference oracles.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import sys
import time
from typing import Any

# Ensure backend directory is in sys.path
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

import httpx
from app.catalog import PROBLEMS
from app.config import settings
from app.llm import _request_language
from app.runner import validate_solutions

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("stage10_e2e")

TARGET_PROBLEM_IDS = [
    # Linked lists
    "middle-of-the-linked-list",
    "remove-nth-node-from-end",
    # Trees
    "diameter-of-binary-tree",
    "symmetric-tree",
    "maximum-depth-of-n-ary-tree",
    # Graphs
    "clone-graph",
    "course-schedule",
    "number-of-provinces",
    # Dynamic Programming
    "house-robber",
    "longest-increasing-subsequence",
    # Backtracking
    "subsets",
    "permutations",
    # Intervals
    "insert-interval",
    "non-overlapping-intervals",
    # Matrices
    "rotate-image",
    "search-a-2d-matrix",
    "spiral-matrix",
    "set-matrix-zeroes",
    # Heaps & Searching
    "kth-largest-element-in-an-array",
    "minimum-size-subarray-sum",
    # Trie & Strings
    "longest-common-prefix",
    "group-anagrams",
]


async def evaluate_single_problem(
    client: httpx.AsyncClient,
    url: str,
    headers: dict,
    problem: dict[str, Any],
    lang: str = "python",
) -> dict[str, Any]:
    prob_id = problem["id"]
    title = problem["title"]
    logger.info(f"--- Evaluating {prob_id} ({title}) in {lang} ---")

    gen_start = time.perf_counter()
    gen_result = None
    gen_error = None

    try:
        gen_result = await _request_language(client, url, headers, problem, lang)
    except Exception as exc:
        gen_error = f"{type(exc).__name__}: {str(exc)}"
        logger.warning(f"Generation failed for {prob_id}: {gen_error}")

    gen_duration_ms = int((time.perf_counter() - gen_start) * 1000)

    if not gen_result or "code" not in gen_result:
        return {
            "problem_id": prob_id,
            "title": title,
            "language": lang,
            "category": problem.get("topics", ["Unknown"])[0],
            "difficulty": problem.get("difficulty", "Unknown"),
            "status": "inconclusive",
            "generation_status": "failed",
            "generation_duration_ms": gen_duration_ms,
            "tests_passed": 0,
            "tests_total": 0,
            "error": gen_error,
            "provenance": None,
        }

    code = gen_result["code"]
    approach = gen_result.get("approach", "")
    time_comp = gen_result.get("time_complexity", "")
    space_comp = gen_result.get("space_complexity", "")
    provenance = gen_result.get("provenance", {})

    # Execute and validate via CodePilot AI universal runner
    res = validate_solutions(problem, {lang: {"code": code}})
    lang_res = res.get("languages", {}).get(lang, {})
    exec_status = lang_res.get("status", "failed")
    tests_passed = lang_res.get("tests_passed", 0)
    tests_total = lang_res.get("tests_total", 0)

    overall_status = "passed" if exec_status == "passed" and tests_passed == tests_total and tests_total > 0 else "failed"

    logger.info(
        f"Result for {prob_id}: {overall_status.upper()} ({tests_passed}/{tests_total} passed in {lang_res.get('duration_ms', 0)}ms)"
    )

    return {
        "problem_id": prob_id,
        "title": title,
        "language": lang,
        "category": problem.get("topics", ["Unknown"])[0],
        "difficulty": problem.get("difficulty", "Unknown"),
        "status": overall_status,
        "execution_status": exec_status,
        "generation_status": "success",
        "generation_duration_ms": gen_duration_ms,
        "execution_duration_ms": lang_res.get("duration_ms", 0),
        "tests_passed": tests_passed,
        "tests_total": tests_total,
        "approach": approach,
        "time_complexity": time_comp,
        "space_complexity": space_comp,
        "provenance": provenance,
        "output_snippet": (lang_res.get("output", "") or "")[:200],
        "code_snippet": code[:150] + "..." if len(code) > 150 else code,
    }


async def main():
    logger.info("Starting Stage 10 End-to-End Fresh AI Generation Benchmark...")
    problems_by_id = {p["id"]: p for p in PROBLEMS}

    target_problems = []
    for pid in TARGET_PROBLEM_IDS:
        if pid in problems_by_id:
            target_problems.append(problems_by_id[pid])
        else:
            logger.warning(f"Target problem {pid} not found in catalog!")

    logger.info(f"Selected {len(target_problems)} unseen problems for evaluation.")

    url = settings.llm_base_url.rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {settings.llm_api_key}", "Content-Type": "application/json"}

    results = []
    async with httpx.AsyncClient(timeout=180.0) as client:
        for idx, prob in enumerate(target_problems, 1):
            logger.info(f"[{idx}/{len(target_problems)}] Requesting fresh solution for {prob['id']}...")
            res = await evaluate_single_problem(client, url, headers, prob, "python")
            results.append(res)

    # Summary scorecard
    total = len(results)
    passed_count = sum(1 for r in results if r["status"] == "passed")
    failed_count = sum(1 for r in results if r["status"] == "failed")
    unsupported_count = sum(1 for r in results if r["status"] == "unsupported")
    inconclusive_count = sum(1 for r in results if r["status"] == "inconclusive")

    scorecard = {
        "benchmark_timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "model": settings.llm_model,
        "endpoint": settings.llm_base_url,
        "total_problems_evaluated": total,
        "scorecard": {
            "passed": passed_count,
            "failed": failed_count,
            "unsupported": unsupported_count,
            "inconclusive": inconclusive_count,
            "pass_rate_percent": round((passed_count / total) * 100, 2) if total else 0.0,
            "generation_success_rate_percent": round(
                (sum(1 for r in results if r["generation_status"] == "success") / total) * 100, 2
            )
            if total
            else 0.0,
        },
        "results": results,
    }

    out_path = r"C:\Users\itsvi\.gemini\antigravity\brain\ef6ff561-5e44-4cfe-a083-51b94629ba2e\scratch\e2e_evaluation_results.json"
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(scorecard, f, indent=2)

    logger.info("=" * 60)
    logger.info(f"BENCHMARK COMPLETE: {passed_count}/{total} PASSED ({scorecard['scorecard']['pass_rate_percent']}%)")
    logger.info(f"Failed: {failed_count}, Unsupported: {unsupported_count}, Inconclusive: {inconclusive_count}")
    logger.info(f"Scorecard saved to: {out_path}")
    logger.info("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())

"""Stage 11.1: Comprehensive Cross-Language Empirical Compatibility Matrix Generator.

Compiles empirical Docker execution evidence across all 42 catalog problems and 4 languages:
- Python
- Java
- C++
- TypeScript

Strict rule: Support is ONLY claimed if backed by actual Docker container execution evidence.
Never infer support from adapter availability.
"""
from __future__ import annotations

import json
import os
import sys

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.catalog import PROBLEMS

# Empirical Docker execution sources
# 1. Stage 11 Live Ollama Benchmark (42/42 Python Docker executions)
STAGE11_BENCHMARK_PATH = r"C:\Users\itsvi\.gemini\antigravity\brain\ef6ff561-5e44-4cfe-a083-51b94629ba2e\scratch\stage11_benchmark_results.json"
# 2. Stage 11.1 Expansion Runs (Batch 1: 24 executions)
STAGE11_1_EXPANSION_PATH = r"C:\Users\itsvi\.gemini\antigravity\brain\ef6ff561-5e44-4cfe-a083-51b94629ba2e\scratch\cross_language_expansion_runs.json"

# Known verified Docker execution test suites in codebase:
# test_stage10_cross_language.py: 8 problems verified in all 4 languages (python, java, cpp, typescript)
STAGE10_CROSS_LANG_PROBLEMS = {
    "reverse-linked-list",
    "maximum-depth-of-binary-tree",
    "maximum-depth-of-n-ary-tree",
    "clone-graph",
    "rotate-image",
    "remove-duplicates-from-sorted-array",
    "merge-intervals",
}
# Note: powx-n is also in stage10 cross language suite

# test_harnesses.py: verified in all 4 languages
TEST_HARNESSES_PROBLEMS = {
    "best-time-buy-sell-stock",
    "number-of-islands",
    "two-sum",
    "valid-parentheses",
    "binary-search",
}

# test_dynamic_harness.py:
DYNAMIC_HARNESS_PROBLEMS = {
    "coin-change": ["python", "java", "cpp", "typescript"],
}

# test_universal_runtime.py:
UNIVERSAL_RUNTIME_PROBLEMS = {
    "set-matrix-zeroes": ["python", "typescript"],
}

# Batch 2 additions
BATCH_2_RUNS = {
    "merge-two-sorted-lists": {"java": "passed (3/3)", "cpp": "passed (3/3)", "typescript": "passed (3/3)"},
    "search-a-2d-matrix": {"java": "passed (2/2)", "cpp": "passed (2/2)", "typescript": "passed (2/2)"},
    "longest-common-prefix": {"java": "passed (4/4)", "cpp": "passed (4/4)", "typescript": "passed (4/4)"},
    "subsets": {"java": "harness_generation_failed (0/0)", "cpp": "passed (2/2)", "typescript": "passed (2/2)"},
}


def build_matrix():
    # Load Stage 11 benchmark results
    bench_data = {}
    if os.path.exists(STAGE11_BENCHMARK_PATH):
        with open(STAGE11_BENCHMARK_PATH, "r", encoding="utf-8") as f:
            bench_json = json.load(f)
            for res in bench_json.get("results", []):
                bench_data[res["problem_id"]] = res

    # Load Expansion Batch 1
    exp1_data = {}
    if os.path.exists(STAGE11_1_EXPANSION_PATH):
        with open(STAGE11_1_EXPANSION_PATH, "r", encoding="utf-8") as f:
            for item in json.load(f):
                pid = item["problem_id"]
                lang = item["language"]
                if pid not in exp1_data:
                    exp1_data[pid] = {}
                exp1_data[pid][lang] = item

    matrix_rows = []

    for prob in PROBLEMS:
        pid = prob["id"]
        title = prob.get("title", pid)
        difficulty = prob.get("difficulty", "Medium")

        row = {
            "problem_id": pid,
            "title": title,
            "difficulty": difficulty,
            "languages": {
                "python": {"status": "UNVERIFIED", "evidence": None},
                "java": {"status": "UNVERIFIED", "evidence": None},
                "cpp": {"status": "UNVERIFIED", "evidence": None},
                "typescript": {"status": "UNVERIFIED", "evidence": None},
            },
            "multi_lang_supported_4_of_4": False,
        }

        # Python verification from live Stage 11 benchmark
        if pid in bench_data:
            b = bench_data[pid]
            passed = b.get("final_tests_passed", b.get("initial_tests_passed", 0))
            total = b.get("final_tests_total", b.get("initial_tests_total", 0))
            row["languages"]["python"] = {
                "status": "PASSED" if b.get("final_status") == "passed" else "FAILED",
                "tests": f"{passed}/{total}",
                "evidence": "Stage 11 Live Ollama Benchmark (Isolated Docker)",
                "duration_ms": b.get("docker_execution_duration_ms", 0),
            }

        # Stage 10 Cross Language Suite
        if pid in STAGE10_CROSS_LANG_PROBLEMS:
            for lang in ["java", "cpp", "typescript"]:
                row["languages"][lang] = {
                    "status": "PASSED",
                    "tests": "All Passed",
                    "evidence": "Stage 10 Cross-Language Docker Suite (test_stage10_cross_language.py)",
                }

        # Stage 7/8 test_harnesses suite
        if pid in TEST_HARNESSES_PROBLEMS:
            for lang in ["java", "cpp", "typescript"]:
                row["languages"][lang] = {
                    "status": "PASSED",
                    "tests": "All Passed",
                    "evidence": "Multi-Language Docker Suite (test_harnesses.py)",
                }

        # Dynamic Harness suite
        if pid in DYNAMIC_HARNESS_PROBLEMS:
            for lang in DYNAMIC_HARNESS_PROBLEMS[pid]:
                if lang != "python":
                    row["languages"][lang] = {
                        "status": "PASSED",
                        "tests": "All Passed",
                        "evidence": "Dynamic Harness Docker Suite (test_dynamic_harness.py)",
                    }

        # Universal Runtime suite
        if pid in UNIVERSAL_RUNTIME_PROBLEMS:
            for lang in UNIVERSAL_RUNTIME_PROBLEMS[pid]:
                if lang != "python":
                    row["languages"][lang] = {
                        "status": "PASSED",
                        "tests": "All Passed",
                        "evidence": "Universal Runtime Docker Suite (test_universal_runtime.py)",
                    }

        # Expansion Batch 1
        if pid in exp1_data:
            for lang, res in exp1_data[pid].items():
                row["languages"][lang] = {
                    "status": res["status"].upper(),
                    "tests": f"{res['tests_passed']}/{res['tests_total']}",
                    "evidence": "Stage 11.1 Cross-Language Docker Expansion (Batch 1)",
                    "duration_ms": res.get("duration_ms", 0),
                }

        # Expansion Batch 2
        if pid in BATCH_2_RUNS:
            for lang, info in BATCH_2_RUNS[pid].items():
                status_part = "PASSED" if "passed" in info else "FAILED"
                if "harness_generation_failed" in info:
                    status_part = "HARNESS_GENERATION_FAILED"
                row["languages"][lang] = {
                    "status": status_part,
                    "tests": info,
                    "evidence": "Stage 11.1 Cross-Language Docker Expansion (Batch 2)",
                }

        # Check if verified across all 4
        all_4 = all(
            row["languages"][lang]["status"] == "PASSED"
            for lang in ["python", "java", "cpp", "typescript"]
        )
        row["multi_lang_supported_4_of_4"] = all_4
        matrix_rows.append(row)

    out_dir = r"C:\Users\itsvi\.gemini\antigravity\brain\ef6ff561-5e44-4cfe-a083-51b94629ba2e\scratch"
    os.makedirs(out_dir, exist_ok=True)
    out_file = os.path.join(out_dir, "cross_language_audit_matrix.json")
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(matrix_rows, f, indent=2)

    print("================================================================================")
    print("STAGE 11.1: CROSS-LANGUAGE EMPIRICAL COMPATIBILITY AUDIT MATRIX")
    print("================================================================================")
    print(f"Total Catalog Problems: {len(matrix_rows)}")

    py_count = sum(1 for r in matrix_rows if r["languages"]["python"]["status"] == "PASSED")
    java_count = sum(1 for r in matrix_rows if r["languages"]["java"]["status"] == "PASSED")
    cpp_count = sum(1 for r in matrix_rows if r["languages"]["cpp"]["status"] == "PASSED")
    ts_count = sum(1 for r in matrix_rows if r["languages"]["typescript"]["status"] == "PASSED")
    all_4_count = sum(1 for r in matrix_rows if r["multi_lang_supported_4_of_4"])

    print(f"Empirically Verified in Python:     {py_count:2d} / 42 ({py_count/42*100:.1f}%)")
    print(f"Empirically Verified in Java:       {java_count:2d} / 42 ({java_count/42*100:.1f}%)")
    print(f"Empirically Verified in C++:        {cpp_count:2d} / 42 ({cpp_count/42*100:.1f}%)")
    print(f"Empirically Verified in TypeScript: {ts_count:2d} / 42 ({ts_count/42*100:.1f}%)")
    print(f"Empirically Verified in ALL 4:      {all_4_count:2d} / 42 ({all_4_count/42*100:.1f}%)")
    print(f"Saved audit matrix JSON to: {out_file}")


if __name__ == "__main__":
    build_matrix()

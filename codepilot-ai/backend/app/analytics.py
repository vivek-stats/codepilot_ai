"""Analytics, mastery scoring, and practice streak intelligence for CodePilot AI Stage 5."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from typing import Any

from .catalog import PROBLEMS
from .config import settings
from .adaptive_selector import calculate_topic_stats, get_weak_topics, get_revision_queue


def _parse_iso(timestamp_str: str | None) -> datetime | None:
    if not timestamp_str:
        return None
    try:
        clean_ts = timestamp_str.replace("Z", "+00:00")
        return datetime.fromisoformat(clean_ts)
    except Exception:
        return None


def compute_overall_summary(runs: list[dict[str, Any]], submissions: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute overall run counts, distinct problem metrics, and separated pass rates."""
    completed_runs = [r for r in runs if r.get("status") not in ("started", "running")]

    # Unique problem counts
    attempted_problem_ids = set()
    validated_problem_ids = set()
    for r in completed_runs:
        pid = r.get("problem", {}).get("id")
        if pid:
            attempted_problem_ids.add(pid)
            if r.get("validation_status") == "passed":
                validated_problem_ids.add(pid)

    # Unique accepted problems from submissions
    accepted_problem_ids = set()
    for s in submissions:
        if s.get("verdict") == "accepted":
            pid = s.get("problem_id") or s.get("leetcode_slug")
            if pid:
                accepted_problem_ids.add(pid)
    # Also check run submission_status
    for r in completed_runs:
        if r.get("submission_status") == "accepted":
            pid = r.get("problem", {}).get("id")
            if pid:
                accepted_problem_ids.add(pid)

    # Docker Validation Pass Rate (Separate denominator: runs where validation ran)
    val_runs = [r for r in completed_runs if r.get("validation_status") in ("passed", "partial", "failed")]
    val_passed = [r for r in val_runs if r.get("validation_status") == "passed"]
    val_pass_rate = round((len(val_passed) / len(val_runs) * 100.0), 1) if val_runs else 0.0

    # LeetCode Acceptance Rate (Separate denominator: submissions with verified platform verdicts)
    terminal_verdicts = ("accepted", "wrong_answer", "time_limit_exceeded", "memory_limit_exceeded", "compile_error", "runtime_error")
    evaluated_subs = [s for s in submissions if s.get("verdict") in terminal_verdicts]
    accepted_subs = [s for s in evaluated_subs if s.get("verdict") == "accepted"]
    lc_pass_rate = round((len(accepted_subs) / len(evaluated_subs) * 100.0), 1) if evaluated_subs else 0.0

    # Difficulty Distribution
    diff_stats: dict[str, dict[str, int]] = {
        "Easy": {"catalog": 0, "attempted": 0, "validated": 0, "accepted": 0},
        "Medium": {"catalog": 0, "attempted": 0, "validated": 0, "accepted": 0},
        "Hard": {"catalog": 0, "attempted": 0, "validated": 0, "accepted": 0},
    }
    for p in PROBLEMS:
        d = p.get("difficulty", "Easy")
        if d in diff_stats:
            diff_stats[d]["catalog"] += 1
            if p["id"] in attempted_problem_ids:
                diff_stats[d]["attempted"] += 1
            if p["id"] in validated_problem_ids:
                diff_stats[d]["validated"] += 1
            if p["id"] in accepted_problem_ids:
                diff_stats[d]["accepted"] += 1

    return {
        "total_runs": len(runs),
        "completed_runs": len(completed_runs),
        "unique_problems_catalog": len(PROBLEMS),
        "unique_problems_attempted": len(attempted_problem_ids),
        "unique_problems_validated": len(validated_problem_ids),
        "unique_problems_accepted": len(accepted_problem_ids),
        "docker_validation": {
            "attempts": len(val_runs),
            "passed": len(val_passed),
            "pass_rate_pct": val_pass_rate,
        },
        "leetcode_submissions": {
            "evaluated_count": len(evaluated_subs),
            "accepted_count": len(accepted_subs),
            "acceptance_rate_pct": lc_pass_rate,
        },
        "difficulty_distribution": diff_stats,
    }


def compute_topic_analytics(runs: list[dict[str, Any]], submissions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Compute detailed performance, mastery score, and status for every catalog topic."""
    # Collect all topics present across the catalog
    all_catalog_topics = sorted({t for p in PROBLEMS for t in p.get("topics", [])})
    topic_stats = calculate_topic_stats(runs)

    # Count LeetCode accepted per topic
    accepted_by_topic: dict[str, int] = {}
    for s in submissions:
        if s.get("verdict") == "accepted":
            pid = s.get("problem_id")
            for p in PROBLEMS:
                if p["id"] == pid:
                    for t in p.get("topics", []):
                        accepted_by_topic[t] = accepted_by_topic.get(t, 0) + 1

    results = []
    for topic in all_catalog_topics:
        s = topic_stats.get(topic)
        if s:
            attempts = s["attempts"]
            passed = s["passed"]
            pass_rate = s["pass_rate"]
            status = s["status"]
            last_ts = s["last_attempt_at"].isoformat() if s["last_attempt_at"] else None
        else:
            attempts = 0
            passed = 0
            pass_rate = 0.0
            status = "unattempted"
            last_ts = None

        # Distinct problems attempted in this topic
        topic_prob_ids = [p["id"] for p in PROBLEMS if topic in p.get("topics", [])]
        attempted_probs = set()
        for r in runs:
            if r.get("problem", {}).get("id") in topic_prob_ids and r.get("status") not in ("started", "running"):
                attempted_probs.add(r["problem"]["id"])

        results.append({
            "topic": topic,
            "status": status,
            "attempts": attempts,
            "unique_problems_attempted": len(attempted_probs),
            "total_problems_in_topic": len(topic_prob_ids),
            "passed_count": passed,
            "leetcode_accepted": accepted_by_topic.get(topic, 0),
            "pass_rate_pct": round(pass_rate * 100.0, 1),
            "last_practiced": last_ts,
        })

    # Sort: needs_focus first, then practicing, then mastered, then unattempted
    status_order = {"needs_focus": 1, "practicing": 2, "mastered": 3, "unattempted": 4}
    results.sort(key=lambda x: (status_order.get(x["status"], 9), -x["attempts"], x["topic"]))
    return results


def compute_language_analytics(runs: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute per-language test pass rates, error distributions, and average runtimes."""
    languages = ["python", "java", "cpp", "typescript"]
    lang_stats: dict[str, dict[str, Any]] = {
        lang: {
            "language": lang,
            "runs_evaluated": 0,
            "runs_passed": 0,
            "runs_failed": 0,
            "tests_passed": 0,
            "tests_total": 0,
            "compile_errors": 0,
            "runtime_errors": 0,
            "timeouts": 0,
            "total_duration_ms": 0,
            "duration_samples": 0,
        }
        for lang in languages
    }

    for run in runs:
        val_res = run.get("validation_result", {})
        l_res = val_res.get("languages", {})
        for lang, l_data in l_res.items():
            if lang not in lang_stats:
                continue
            item = lang_stats[lang]
            st = l_data.get("status")
            if not st or st == "not_run" or st == "unsupported":
                continue

            item["runs_evaluated"] += 1
            if st == "passed":
                item["runs_passed"] += 1
            elif st == "compile_error":
                item["runs_failed"] += 1
                item["compile_errors"] += 1
            elif st == "runtime_error":
                item["runs_failed"] += 1
                item["runtime_errors"] += 1
            elif st == "timeout":
                item["runs_failed"] += 1
                item["timeouts"] += 1
            else:
                item["runs_failed"] += 1

            if l_data.get("tests_passed") is not None:
                item["tests_passed"] += l_data["tests_passed"]
            if l_data.get("tests_total") is not None:
                item["tests_total"] += l_data["tests_total"]
            if l_data.get("duration_ms") is not None and l_data["duration_ms"] > 0:
                item["total_duration_ms"] += l_data["duration_ms"]
                item["duration_samples"] += 1

    summary = {}
    for lang, item in lang_stats.items():
        evaluated = item["runs_evaluated"]
        passed = item["runs_passed"]
        pass_rate = round((passed / evaluated * 100.0), 1) if evaluated > 0 else 0.0
        avg_dur = round(item["total_duration_ms"] / item["duration_samples"], 1) if item["duration_samples"] > 0 else 0.0

        summary[lang] = {
            "language": lang,
            "runs_evaluated": evaluated,
            "runs_passed": passed,
            "runs_failed": item["runs_failed"],
            "pass_rate_pct": pass_rate,
            "tests_passed": item["tests_passed"],
            "tests_total": item["tests_total"],
            "compile_errors": item["compile_errors"],
            "runtime_errors": item["runtime_errors"],
            "timeouts": item["timeouts"],
            "avg_duration_ms": avg_dur,
        }

    return summary


def compute_streak_analytics(runs: list[dict[str, Any]], timezone_str: str | None = None) -> dict[str, Any]:
    """Calculate practice streaks using exact calendar days in user's timezone without fabrication."""
    tz_name = timezone_str or settings.scheduler_timezone
    try:
        user_tz = ZoneInfo(tz_name)
    except Exception:
        user_tz = timezone.utc

    active_dates: set[str] = set()
    for run in runs:
        if run.get("status") in ("started", "running"):
            continue
        ts = _parse_iso(run.get("created_at"))
        if ts:
            local_dt = ts.astimezone(user_tz)
            active_dates.add(local_dt.strftime("%Y-%m-%d"))

    if not active_dates:
        return {
            "current_streak": 0,
            "best_streak": 0,
            "last_active_date": None,
            "active_days_count": 0,
            "timezone": tz_name,
            "recent_activity": [],
        }

    sorted_dates = sorted(active_dates)
    now_local = datetime.now(user_tz)
    today_str = now_local.strftime("%Y-%m-%d")
    yesterday_str = (now_local - timedelta(days=1)).strftime("%Y-%m-%d")

    # Current streak calculation
    current_streak = 0
    if today_str in active_dates:
        ref_date = now_local.date()
    elif yesterday_str in active_dates:
        ref_date = (now_local - timedelta(days=1)).date()
    else:
        ref_date = None

    if ref_date:
        check_date = ref_date
        while check_date.strftime("%Y-%m-%d") in active_dates:
            current_streak += 1
            check_date -= timedelta(days=1)

    # Best streak calculation
    best_streak = 0
    temp_streak = 0
    prev_date = None

    for d_str in sorted_dates:
        curr_d = datetime.strptime(d_str, "%Y-%m-%d").date()
        if prev_date is None:
            temp_streak = 1
        elif curr_d == prev_date + timedelta(days=1):
            temp_streak += 1
        else:
            temp_streak = 1
        prev_date = curr_d
        if temp_streak > best_streak:
            best_streak = temp_streak

    # Recent 14 days activity map
    recent_activity = []
    for i in range(13, -1, -1):
        day_date = (now_local - timedelta(days=i)).date()
        day_str = day_date.strftime("%Y-%m-%d")
        runs_on_day = sum(
            1 for r in runs
            if r.get("status") not in ("started", "running") and _parse_iso(r.get("created_at"))
            and _parse_iso(r.get("created_at")).astimezone(user_tz).strftime("%Y-%m-%d") == day_str
        )
        recent_activity.append({
            "date": day_str,
            "active": day_str in active_dates,
            "runs_count": runs_on_day,
        })

    return {
        "current_streak": current_streak,
        "best_streak": best_streak,
        "last_active_date": sorted_dates[-1] if sorted_dates else None,
        "active_days_count": len(active_dates),
        "timezone": tz_name,
        "recent_activity": recent_activity,
    }


def compute_weak_topic_recommendations(runs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Identify weak topics and provide specific problem recommendations."""
    weak_topic_names = get_weak_topics(runs, threshold=0.6)
    topic_stats = calculate_topic_stats(runs)

    recommendations = []
    for t_name in weak_topic_names[:3]:
        stat = topic_stats.get(t_name, {})
        # Find candidate problems for this topic
        candidate_probs = [
            {"id": p["id"], "title": p["title"], "difficulty": p["difficulty"]}
            for p in PROBLEMS if t_name in p.get("topics", [])
        ]
        recommendations.append({
            "topic": t_name,
            "pass_rate_pct": round(stat.get("pass_rate", 0.0) * 100.0, 1),
            "attempts": stat.get("attempts", 0),
            "status": stat.get("status", "needs_focus"),
            "suggested_problems": candidate_probs,
        })

    return recommendations


def build_full_analytics(
    runs: list[dict[str, Any]],
    submissions: list[dict[str, Any]],
    preferences: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Assemble unified dashboard analytics with clear definitions and separate denominators."""
    prefs = preferences or {}
    summary = compute_overall_summary(runs, submissions)
    topics = compute_topic_analytics(runs, submissions)
    languages = compute_language_analytics(runs)
    streaks = compute_streak_analytics(runs, settings.scheduler_timezone)
    weak_recommendations = compute_weak_topic_recommendations(runs)
    revision_queue = get_revision_queue(runs, prefs)

    return {
        "summary": summary,
        "topics": topics,
        "languages": languages,
        "streaks": streaks,
        "weak_recommendations": weak_recommendations,
        "revision_queue": revision_queue[:10],
    }

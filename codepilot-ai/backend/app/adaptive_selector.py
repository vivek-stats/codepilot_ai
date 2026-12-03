"""Adaptive problem selection engine and learning intelligence for CodePilot AI Stage 5."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from .catalog import PROBLEMS
from .compatibility import get_empirical_compatibility, is_empirically_verified, normalize_lang
from .selector import PROBLEM_ALIASES, DIFFICULTY_SCORE, normalize_problem_id


DEFAULT_PREFERENCES: dict[str, Any] = {
    "target_difficulty": "adaptive",  # "adaptive", "Easy", "Medium", "Hard"
    "selection_mode": "balanced",     # "balanced", "weak_topics", "new_problems", "spaced_revision"
    "revision_interval_days": 3,
    "focus_topics": [],               # Optional user-specified topic filter
    "daily_goal": 1,
}

WEIGHTS_BY_MODE: dict[str, dict[str, float]] = {
    "balanced": {
        "weak_topic": 30.0,
        "novelty": 25.0,
        "revision": 25.0,
        "difficulty": 20.0,
    },
    "weak_topics": {
        "weak_topic": 50.0,
        "novelty": 10.0,
        "revision": 20.0,
        "difficulty": 20.0,
    },
    "new_problems": {
        "weak_topic": 15.0,
        "novelty": 55.0,
        "revision": 10.0,
        "difficulty": 20.0,
    },
    "spaced_revision": {
        "weak_topic": 20.0,
        "novelty": 5.0,
        "revision": 55.0,
        "difficulty": 20.0,
    },
}


def _parse_iso(timestamp_str: str | None) -> datetime | None:
    if not timestamp_str:
        return None
    try:
        # Handles trailing Z or offset
        clean_ts = timestamp_str.replace("Z", "+00:00")
        return datetime.fromisoformat(clean_ts)
    except Exception:
        return None


def calculate_topic_stats(runs: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Aggregate attempts, passes, failures, and recency per topic."""
    stats: dict[str, dict[str, Any]] = {}

    for run in runs:
        if run.get("status") in ("started", "running"):
            continue
        prob = run.get("problem", {})
        topics = prob.get("topics", [])
        is_passed = run.get("validation_status") == "passed"
        ts = _parse_iso(run.get("created_at"))

        for topic in topics:
            if topic not in stats:
                stats[topic] = {
                    "topic": topic,
                    "attempts": 0,
                    "passed": 0,
                    "failed": 0,
                    "last_attempt_at": None,
                }
            item = stats[topic]
            item["attempts"] += 1
            if is_passed:
                item["passed"] += 1
            else:
                item["failed"] += 1

            if ts:
                if item["last_attempt_at"] is None or ts > item["last_attempt_at"]:
                    item["last_attempt_at"] = ts

    for topic, item in stats.items():
        total = item["attempts"]
        item["pass_rate"] = (item["passed"] / total) if total > 0 else 0.0
        # Determine topic health
        if total == 0:
            item["status"] = "unattempted"
        elif item["pass_rate"] >= 0.8 and total >= 2:
            item["status"] = "mastered"
        elif item["pass_rate"] < 0.5 or item["failed"] >= 2:
            item["status"] = "needs_focus"
        else:
            item["status"] = "practicing"

    return stats


def get_weak_topics(runs: list[dict[str, Any]], threshold: float = 0.6) -> list[str]:
    """Identify topics where success rate is below threshold or errors repeatedly occur."""
    stats = calculate_topic_stats(runs)
    weak: list[tuple[str, float]] = []

    for topic, s in stats.items():
        if s["attempts"] > 0 and (s["pass_rate"] < threshold or s["status"] == "needs_focus"):
            weak.append((topic, s["pass_rate"]))

    # Sort weakest first
    weak.sort(key=lambda x: (x[1], x[0]))
    return [t[0] for t in weak]


def get_problem_history_summary(runs: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Summarize attempts, outcomes, and timestamps per problem."""
    summary: dict[str, dict[str, Any]] = {}

    for run in runs:
        if run.get("status") in ("started", "running"):
            continue
        pid = run.get("problem", {}).get("id")
        if not pid:
            continue
        ts = _parse_iso(run.get("created_at"))
        is_passed = run.get("validation_status") == "passed"
        is_accepted = run.get("submission_status") == "accepted"

        if pid not in summary:
            summary[pid] = {
                "problem_id": pid,
                "attempts": 0,
                "passed_count": 0,
                "failed_count": 0,
                "accepted_count": 0,
                "last_run_status": run.get("validation_status", "unknown"),
                "last_run_at": ts,
                "consecutive_failures": 0,
            }
        item = summary[pid]
        item["attempts"] += 1
        if is_passed:
            item["passed_count"] += 1
        else:
            item["failed_count"] += 1
        if is_accepted:
            item["accepted_count"] += 1

        if ts and (item["last_run_at"] is None or ts > item["last_run_at"]):
            item["last_run_at"] = ts
            item["last_run_status"] = run.get("validation_status", "unknown")

    # Compute consecutive failures from recent runs
    for pid, item in summary.items():
        consec_fail = 0
        for run in runs:
            if run.get("problem", {}).get("id") == pid:
                if run.get("validation_status") == "passed":
                    break
                else:
                    consec_fail += 1
        item["consecutive_failures"] = consec_fail

    return summary


def determine_target_difficulty(runs: list[dict[str, Any]], user_pref: str) -> str:
    """Determine target difficulty based on user preference or adaptive mastery level."""
    if user_pref in ("Easy", "Medium", "Hard"):
        return user_pref

    # Adaptive computation
    passed_runs = [r for r in runs if r.get("validation_status") == "passed"]
    total_passed = len(passed_runs)

    if total_passed < 3:
        return "Easy"
    elif total_passed < 8:
        return "Medium"
    else:
        # Check pass rate of Medium problems
        medium_runs = [r for r in runs if r.get("problem", {}).get("difficulty") == "Medium"]
        medium_passed = [r for r in medium_runs if r.get("validation_status") == "passed"]
        if medium_runs and (len(medium_passed) / len(medium_runs)) >= 0.7:
            return "Hard"
        return "Medium"


def score_problem(
    problem: dict[str, Any],
    runs: list[dict[str, Any]],
    topic_stats: dict[str, dict[str, Any]],
    problem_history: dict[str, dict[str, Any]],
    preferences: dict[str, Any],
    now: datetime,
    language: str | None = None,
) -> dict[str, Any]:
    """Score a candidate problem deterministically with explainable factor breakdown."""
    pid = problem["id"]
    topics = problem.get("topics", [])
    difficulty = problem.get("difficulty", "Easy")
    mode = preferences.get("selection_mode", "balanced")
    weights = WEIGHTS_BY_MODE.get(mode, WEIGHTS_BY_MODE["balanced"])
    revision_interval_days = preferences.get("revision_interval_days", 3)
    target_diff = determine_target_difficulty(runs, preferences.get("target_difficulty", "adaptive"))

    history_item = problem_history.get(pid)
    reasons: list[str] = []

    # 1. Weak Topic Factor (0 to 100)
    weak_score = 0.0
    matching_weak_topics = []
    for t in topics:
        t_stat = topic_stats.get(t)
        if t_stat and t_stat["attempts"] > 0:
            if t_stat["pass_rate"] < 0.6 or t_stat["status"] == "needs_focus":
                weak_score += (1.0 - t_stat["pass_rate"]) * 50.0
                matching_weak_topics.append(f"{t} ({int(t_stat['pass_rate']*100)}% pass rate)")
            elif t_stat["status"] == "practicing":
                weak_score += 20.0
    weak_score = min(100.0, max(0.0, weak_score))
    if matching_weak_topics:
        reasons.append(f"Exercises weak topic: {', '.join(matching_weak_topics)}")

    # 2. Novelty Factor (0 or 100)
    is_unseen = history_item is None or history_item["attempts"] == 0
    novelty_score = 100.0 if is_unseen else 0.0
    if is_unseen:
        reasons.append("New unseen problem (broadens coverage)")

    # 3. Revision Factor (0 to 100)
    revision_score = 0.0
    days_since_last = None
    if history_item and history_item["last_run_at"]:
        delta = now - history_item["last_run_at"]
        days_since_last = max(0.0, delta.total_seconds() / 86400.0)

        # High revision score if previous attempt failed and at least 1 day has passed
        if history_item["last_run_status"] != "passed":
            revision_score = min(100.0, 60.0 + min(40.0, days_since_last * 10.0))
            reasons.append(f"Retry candidate (previous attempt was {history_item['last_run_status']})")
        # Spaced revision for previously passed problems
        elif days_since_last >= revision_interval_days:
            revision_score = min(100.0, 50.0 + min(50.0, (days_since_last - revision_interval_days) * 8.0))
            reasons.append(f"Spaced revision due ({int(days_since_last)} days since last practice)")
        else:
            revision_score = 10.0

    # 4. Difficulty Match Factor (0 to 100)
    diff_val = DIFFICULTY_SCORE.get(difficulty, 1)
    target_val = DIFFICULTY_SCORE.get(target_diff, 1)
    diff_diff = abs(diff_val - target_val)
    if diff_diff == 0:
        difficulty_score = 100.0
        reasons.append(f"Matches target difficulty ({target_diff})")
    elif diff_diff == 1:
        difficulty_score = 50.0
    else:
        difficulty_score = 15.0

    # 5. User Focus Topic Bonus
    focus_topics = preferences.get("focus_topics", [])
    focus_bonus = 0.0
    if focus_topics:
        matched_focus = [t for t in topics if t in focus_topics]
        if matched_focus:
            focus_bonus = 25.0
            reasons.append(f"Matches user focus topic: {', '.join(matched_focus)}")

    # 6. Recency and Repetition Penalties
    penalty = 0.0
    # Did this problem run in the last 3 runs?
    recent_run_ids = [r.get("problem", {}).get("id") for r in runs[:3]]
    if pid in recent_run_ids:
        penalty += 90.0
        reasons.append("Recency penalty: practiced within the last 3 runs")
    elif days_since_last is not None and days_since_last < 0.5:
        penalty += 75.0
        reasons.append("Recency penalty: practiced within the last 12 hours")
    elif days_since_last is not None and days_since_last < 1.0:
        penalty += 35.0

    # 7. Stage 12 Empirical Language Compatibility Factor
    target_lang = normalize_lang(language or preferences.get("preferred_language") or "python")
    is_verified = is_empirically_verified(pid, target_lang)
    compat_factor = 0.0
    if target_lang != "python":
        if is_verified:
            compat_factor = 15.0
            reasons.append(f"Empirically verified in Docker for {target_lang}")
        else:
            compat_factor = -40.0
            reasons.append(f"Compatibility warning: unverified in Docker for {target_lang}")

    # Calculate weighted total score
    weighted_total = (
        (weak_score * weights["weak_topic"] / 100.0)
        + (novelty_score * weights["novelty"] / 100.0)
        + (revision_score * weights["revision"] / 100.0)
        + (difficulty_score * weights["difficulty"] / 100.0)
        + focus_bonus
        + compat_factor
        - penalty
    )

    # Normalize to 0 - 100 scale
    final_score = round(max(0.0, min(100.0, weighted_total)), 2)

    return {
        "problem_id": pid,
        "title": problem.get("title", pid),
        "difficulty": difficulty,
        "topics": topics,
        "final_score": final_score,
        "factors": {
            "weak_topic": round(weak_score, 1),
            "novelty": round(novelty_score, 1),
            "revision": round(revision_score, 1),
            "difficulty": round(difficulty_score, 1),
            "focus_bonus": round(focus_bonus, 1),
            "recency_penalty": round(penalty, 1),
            "compatibility": round(compat_factor, 1),
        },
        "days_since_last": round(days_since_last, 1) if days_since_last is not None else None,
        "attempts": history_item["attempts"] if history_item else 0,
        "reasons": reasons,
        "is_empirically_verified": is_verified,
        "target_language": target_lang,
    }


def select_adaptive_problem(
    runs: list[dict[str, Any]],
    preferences: dict[str, Any] | None = None,
    problem_id_override: str | None = None,
    language: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Select next optimal problem deterministically and return (problem, selection_rationale)."""
    now = datetime.now(timezone.utc)
    prefs = {**DEFAULT_PREFERENCES, **(preferences or {})}
    target_lang = normalize_lang(language or prefs.get("preferred_language") or "python")

    # Check manual override
    if problem_id_override:
        target_id = normalize_problem_id(problem_id_override)
        for p in PROBLEMS:
            if p["id"] == target_id:
                compat = get_empirical_compatibility(p["id"], target_lang)
                reasons = ["Direct user selection via API or dropdown"]
                if compat.get("warning"):
                    reasons.insert(0, f"COMPATIBILITY WARNING: {compat['warning']}")
                rationale = {
                    "strategy": "manual_selection",
                    "mode": prefs.get("selection_mode", "balanced"),
                    "target_difficulty": p.get("difficulty", "Easy"),
                    "chosen_problem_id": p["id"],
                    "chosen_problem_title": p["title"],
                    "score": 100.0,
                    "factors": {},
                    "primary_reason": "Manually selected by user",
                    "all_reasons": reasons,
                    "selected_at": now.isoformat(),
                    "top_candidates": [],
                    "target_language": target_lang,
                    "empirical_compatibility": compat["status"],
                    "compatibility_warning": compat.get("warning"),
                }
                return p, rationale

    # Pre-compute aggregates
    topic_stats = calculate_topic_stats(runs)
    problem_history = get_problem_history_summary(runs)

    scored_candidates = []
    for p in PROBLEMS:
        s = score_problem(p, runs, topic_stats, problem_history, prefs, now, language=target_lang)
        scored_candidates.append((p, s))

    # Sort deterministically: highest score first, then lowest attempts, then catalog order (id)
    scored_candidates.sort(
        key=lambda item: (-item[1]["final_score"], item[1]["attempts"], item[0]["id"])
    )

    best_problem, best_score_meta = scored_candidates[0]
    compat = get_empirical_compatibility(best_problem["id"], target_lang)

    # Build top candidate alternatives for transparency
    alternatives = []
    for p, s in scored_candidates[1:4]:
        alternatives.append({
            "problem_id": p["id"],
            "title": p["title"],
            "difficulty": p["difficulty"],
            "score": s["final_score"],
            "primary_reason": s["reasons"][0] if s["reasons"] else "General candidate",
            "is_empirically_verified": s.get("is_empirically_verified", True),
        })

    primary_reason = best_score_meta["reasons"][0] if best_score_meta["reasons"] else "Optimal curriculum balance"
    reasons = list(best_score_meta["reasons"])
    if compat.get("warning"):
        reasons.insert(0, f"COMPATIBILITY WARNING: {compat['warning']}")

    rationale = {
        "strategy": "adaptive_curriculum",
        "mode": prefs.get("selection_mode", "balanced"),
        "target_difficulty": determine_target_difficulty(runs, prefs.get("target_difficulty", "adaptive")),
        "chosen_problem_id": best_problem["id"],
        "chosen_problem_title": best_problem["title"],
        "score": best_score_meta["final_score"],
        "factors": best_score_meta["factors"],
        "primary_reason": primary_reason,
        "all_reasons": reasons,
        "selected_at": now.isoformat(),
        "top_candidates": alternatives,
        "target_language": target_lang,
        "empirical_compatibility": compat["status"],
        "compatibility_warning": compat.get("warning"),
    }

    return best_problem, rationale


def get_selection_preview(
    runs: list[dict[str, Any]],
    preferences: dict[str, Any] | None = None,
    limit: int = 5,
    language: str | None = None,
) -> dict[str, Any]:
    """Preview candidate rankings and rationales without executing a run."""
    now = datetime.now(timezone.utc)
    prefs = {**DEFAULT_PREFERENCES, **(preferences or {})}
    target_lang = normalize_lang(language or prefs.get("preferred_language") or "python")
    topic_stats = calculate_topic_stats(runs)
    problem_history = get_problem_history_summary(runs)

    scored = []
    for p in PROBLEMS:
        s = score_problem(p, runs, topic_stats, problem_history, prefs, now, language=target_lang)
        scored.append(s)

    scored.sort(key=lambda s: (-s["final_score"], s["attempts"], s["problem_id"]))

    target_diff = determine_target_difficulty(runs, prefs.get("target_difficulty", "adaptive"))
    weak_topics = get_weak_topics(runs)

    top_pick = scored[0] if scored else None
    top_compat = get_empirical_compatibility(top_pick["problem_id"], target_lang) if top_pick else None

    return {
        "mode": prefs.get("selection_mode", "balanced"),
        "target_difficulty": target_diff,
        "target_language": target_lang,
        "weak_topics": weak_topics,
        "top_pick": top_pick,
        "top_pick_compatibility": top_compat,
        "candidates": scored[:limit],
    }


def get_revision_queue(
    runs: list[dict[str, Any]],
    preferences: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Build a prioritized revision queue from actual user run history."""
    now = datetime.now(timezone.utc)
    prefs = {**DEFAULT_PREFERENCES, **(preferences or {})}
    revision_interval_days = prefs.get("revision_interval_days", 3)
    history = get_problem_history_summary(runs)

    queue = []
    catalog_map = {p["id"]: p for p in PROBLEMS}

    for pid, item in history.items():
        prob = catalog_map.get(pid)
        if not prob:
            continue

        days_since = 0.0
        if item["last_run_at"]:
            days_since = max(0.0, (now - item["last_run_at"]).total_seconds() / 86400.0)

        # Categorize revision priority
        priority = None
        reason = ""

        # High priority: Last attempt failed or had error
        if item["last_run_status"] != "passed":
            priority = "high"
            reason = f"Previous attempt failed ({item['last_run_status']}) - requires re-validation"
        # Medium priority: Repeated failures in history
        elif item["consecutive_failures"] > 0:
            priority = "medium"
            reason = f"Experienced {item['consecutive_failures']} consecutive failure(s) previously"
        # Spaced revision: Passed, but not practiced in >= revision_interval_days
        elif days_since >= revision_interval_days:
            priority = "medium" if days_since >= (revision_interval_days * 2) else "low"
            reason = f"Spaced revision due ({int(days_since)} days since last practice)"

        if priority:
            queue.append({
                "problem_id": pid,
                "title": prob["title"],
                "difficulty": prob["difficulty"],
                "topics": prob["topics"],
                "priority": priority,
                "reason": reason,
                "last_run_status": item["last_run_status"],
                "attempts": item["attempts"],
                "passed_count": item["passed_count"],
                "days_since_last": round(days_since, 1),
            })

    priority_rank = {"high": 1, "medium": 2, "low": 3}
    queue.sort(key=lambda x: (priority_rank.get(x["priority"], 9), -x["days_since_last"], x["problem_id"]))
    return queue

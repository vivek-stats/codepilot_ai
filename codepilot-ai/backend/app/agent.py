import asyncio
import logging
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from typing import Any

import httpx

from .selector import choose_problem_with_rationale
from .llm import generate_solutions, _format_signature_hint
from .runner import validate_solutions
from .repair import (
    classify_failure,
    can_attempt_repair,
    execute_bounded_self_repair,
    FailureClassification,
)
from .store import (
    save_run,
    list_runs,
    update_state,
    get_github_config,
    get_leetcode_config,
    get_user_preferences,
    acquire_pipeline_lock,
    release_pipeline_lock,
    is_pipeline_locked,
)
from .github_service import sync_run_to_github
from .leetcode_service import submit_run_to_leetcode
from .config import settings

logger = logging.getLogger("codepilot.agent")

_agent_lock = asyncio.Lock()


def _is_duplicate_scheduled_run_today() -> bool:
    """Check if a scheduled run already executed successfully on today's calendar date."""
    try:
        user_tz = ZoneInfo(settings.scheduler_timezone)
    except Exception:
        user_tz = timezone.utc

    today_str = datetime.now(user_tz).strftime("%Y-%m-%d")
    recent = list_runs(20)

    for r in recent:
        if r.get("trigger") == "scheduled" and r.get("status") in ("validated", "partial", "accepted"):
            ts_str = r.get("created_at")
            if ts_str:
                try:
                    dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00")).astimezone(user_tz)
                    if dt.strftime("%Y-%m-%d") == today_str:
                        return True
                except Exception:
                    pass
    return False


async def run_daily_agent(
    trigger: str = "manual",
    problem_id: str | None = None,
    language: str | None = None,
    auto_approve: bool = False,
) -> dict[str, Any]:
    """Execute end-to-end adaptive daily coding practice cycle."""
    if _agent_lock.locked() or is_pipeline_locked():
        raise RuntimeError("A daily agent execution is already in progress.")

    lock_owner = f"daily-{trigger}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')}"
    if not acquire_pipeline_lock(owner_id=lock_owner, ttl_seconds=600):
        raise RuntimeError("A daily agent execution is already in progress.")

    try:
        async with _agent_lock:
            # Prevent duplicate scheduled runs on the same calendar day
            if trigger in ("scheduled", "scheduled_catchup") and _is_duplicate_scheduled_run_today():
                recent = [r for r in list_runs(5) if r.get("trigger") in ("scheduled", "scheduled_catchup")]
                if recent:
                    logger.info(f"Duplicate scheduled run prevented for today. Returning existing run {recent[0].get('id')}.")
                    return recent[0]

        # Load user practice preferences and past history for adaptive selection
        preferences = get_user_preferences()
        problem, rationale = choose_problem_with_rationale(
            preferences=preferences,
            problem_id_override=problem_id,
            language=language,
        )

        # Count prior attempts and compute recency for this problem
        history = list_runs(100)
        past_attempts = [
            r for r in history
            if r.get("problem", {}).get("id") == problem["id"] and r.get("status") not in ("started", "running")
        ]
        attempt_count = len(past_attempts) + 1

        days_since_last = None
        if past_attempts:
            last_ts = past_attempts[0].get("created_at")
            if last_ts:
                try:
                    dt = datetime.fromisoformat(last_ts.replace("Z", "+00:00"))
                    days_since_last = round((datetime.now(timezone.utc) - dt).total_seconds() / 86400.0, 1)
                except Exception:
                    pass

        target_lang = language or preferences.get("preferred_language") or "python"
        now_iso = datetime.now(timezone.utc).isoformat()
        run = {
            "id": f"{problem['id']}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}",
            "trigger": trigger,
            "problem": problem,
            "target_language": target_lang,
            "status": "running",
            "step": "generating",
            "validation_status": "not_run",
            "validation_result": {},
            "submission_status": "not_submitted",
            "solutions": {},
            "github_status": "not_attempted",
            "created_at": now_iso,
            # Stage 5 & 12 Learning Intelligence, Selection Rationale & Compatibility
            "selection_rationale": rationale,
            "attempt_count": attempt_count,
            "days_since_last_attempt": days_since_last,
            "repair_history": [],
            "repair_attempts": 0,
            "review_status": "pending",
        }
        save_run(run)

        try:
            # 1. AI Generation
            generated = await generate_solutions(problem)
            run["solutions"] = generated.get("solutions", {})
            run["generation_status"] = generated.get("status", "unknown")
            run["generation_errors"] = generated.get("errors", {})
            if "generation_provenance" in generated:
                run["generation_provenance"] = generated["generation_provenance"]
            if generated.get("reason"):
                run["generation_message"] = generated["reason"]

            # 2. Isolated Docker Sandbox Validation & Bounded Self-Repair
            if run["solutions"]:
                run["step"] = "validating"
                validation = validate_solutions(problem, run["solutions"])
                run["validation_result"] = validation
                run["validation_status"] = validation.get("status", "not_run")

                # If validation failed or partial, trigger Stage 11 bounded self-repair
                if validation.get("status") != "passed":
                    run["step"] = "repairing"
                    for lang, sol in list(run["solutions"].items()):
                        lang_res = validation.get("languages", {}).get(lang, {})
                        classification = classify_failure(lang_res)
                        if can_attempt_repair(classification):
                            logger.info(
                                f"Triggering bounded self-repair for '{problem['id']}' [{lang}] ({classification.value})..."
                            )
                            sig_hint = _format_signature_hint(problem, lang)
                            try:
                                async with httpx.AsyncClient(timeout=90.0) as client:
                                    repair_res = await execute_bounded_self_repair(
                                        client=client,
                                        url=f"{settings.llm_base_url.rstrip('/')}/chat/completions",
                                        headers={"Content-Type": "application/json"},
                                        problem=problem,
                                        language=lang,
                                        initial_code=sol.get("code", ""),
                                        initial_val_res=validation,
                                        signature_hint=sig_hint,
                                        max_repair_attempts=2,
                                    )
                                    sol["repair_history"] = repair_res.get("repair_history", [])
                                    sol["repair_attempts"] = repair_res.get("repair_attempts", 0)
                                    run["repair_history"] = repair_res.get("repair_history", [])
                                    run["repair_attempts"] = repair_res.get("repair_attempts", 0)

                                    if repair_res.get("repaired"):
                                        sol["code"] = repair_res["final_code"]
                                        validation = repair_res["final_validation"]
                                        run["validation_result"] = validation
                                        run["validation_status"] = "passed"
                                        logger.info(f"Self-repair succeeded for '{problem['id']}' [{lang}]!")
                                    else:
                                        logger.warning(f"Self-repair failed to resolve errors for '{problem['id']}' [{lang}].")
                            except Exception as rep_exc:
                                logger.error(f"Error during bounded self-repair: {type(rep_exc).__name__}: {rep_exc}")

                # Update provenance validation statuses
                if "generation_provenance" in run and isinstance(run["generation_provenance"], dict):
                    run["generation_provenance"]["validation_status"] = run["validation_status"]
                for lang, sol in run["solutions"].items():
                    if isinstance(sol, dict) and "provenance" in sol and isinstance(sol["provenance"], dict):
                        lang_res = validation.get("languages", {}).get(lang, {})
                        sol["provenance"]["validation_status"] = lang_res.get("status", "not_run")

                if validation.get("status") == "passed":
                    # Stage 12: Move to pending_review state for explicit user approval
                    run["status"] = "pending_review"
                    run["review_status"] = "approved" if auto_approve else "pending"
                    run["step"] = "awaiting_approval"
                    update_state(problem, "validated")
                elif validation.get("status") == "partial":
                    run["status"] = "partial"
                    run["review_status"] = "not_eligible"
                    run["step"] = "completed"
                    update_state(problem, "generated")
                else:
                    run["status"] = "failed"
                    run["review_status"] = "not_eligible"
                    run["step"] = "completed"
                    update_state(problem, "generated")
            else:
                run["status"] = "generation_unavailable"
                run["validation_status"] = "not_run"
                run["review_status"] = "not_eligible"
                run["step"] = "completed"
                run.setdefault("generation_message", "No solutions were generated. Check generation_errors.")

            save_run(run)

            # 3. Stage 3: GitHub Synchronization (Gated strictly on validation pass)
            if run.get("validation_status") == "passed":
                try:
                    cfg = get_github_config()
                    token = cfg.get("token") or settings.github_token
                    repo = cfg.get("repo") or settings.github_repo
                    if cfg.get("auto_sync", True) and token and repo:
                        github_result = await sync_run_to_github(run["id"])
                        run["github_status"] = github_result.get("status", "skipped")
                        run["github_result"] = github_result
                    else:
                        run["github_status"] = "skipped"
                        run["github_result"] = {
                            "status": "skipped",
                            "reason": "GitHub export is not configured or auto-sync is disabled",
                        }
                except Exception as exc:
                    run["github_status"] = "failed"
                    run["github_error"] = f"{type(exc).__name__}: {str(exc)[:300]}"
            else:
                run["github_status"] = "skipped"
                run["github_result"] = {
                    "status": "skipped",
                    "reason": f"Run validation was '{run.get('validation_status')}'; unvalidated solutions are not synced",
                }

            # 4. Stage 4 & 12: LeetCode Submission (Gated strictly on validation pass AND explicit user approval)
            lc_cfg = get_leetcode_config()
            if (
                run.get("validation_status") == "passed"
                and run.get("review_status") == "approved"
                and lc_cfg.get("auto_submit", False)
                and lc_cfg.get("session")
            ):
                try:
                    sub_result = await submit_run_to_leetcode(run["id"])
                    run["submission_status"] = sub_result.get("verdict", "failed")
                    run["submission_result"] = sub_result
                except Exception as exc:
                    run["submission_status"] = "failed"
                    run["submission_error"] = f"{type(exc).__name__}: {str(exc)[:300]}"
            else:
                run.setdefault("submission_status", "not_submitted")

        except Exception as exc:
            logger.exception("Daily agent pipeline failed")
            run["status"] = "failed"
            run["error"] = f"{type(exc).__name__}: {str(exc)[:500]}"

        return save_run(run)
    finally:
        release_pipeline_lock(owner_id=lock_owner)

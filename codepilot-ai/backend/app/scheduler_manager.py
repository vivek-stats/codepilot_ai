"""Stage 12: Autonomous Daily Scheduler Manager.

Manages persistent daily LeetCode practice execution at 09:00 Asia/Kolkata:
- Timezone-aware Cron scheduling (Asia/Kolkata, UTC+05:30)
- State persistence across restarts (scheduler_state.json)
- Pause, Resume, Manual Trigger, and Next-Run calculations
- Missed-run detection and safe restart recovery
- Strict single-pipeline concurrency gating
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from .config import settings
from .store import (
    cleanup_zombie_runs,
    get_scheduler_state,
    is_pipeline_locked,
    list_runs,
    record_missed_run,
    save_scheduler_state,
)

logger = logging.getLogger("codepilot.scheduler")

JOB_ID = "daily-leetcode-agent"


def get_user_tz(tz_name: str | None = None) -> ZoneInfo:
    name = tz_name or settings.scheduler_timezone
    try:
        return ZoneInfo(name)
    except Exception:
        logger.warning(f"Invalid timezone '{name}', falling back to Asia/Kolkata")
        return ZoneInfo("Asia/Kolkata")


def compute_next_run(hour: int, minute: int, tz_name: str) -> str:
    """Compute the next upcoming scheduled trigger time in ISO format with offset."""
    tz = get_user_tz(tz_name)
    now = datetime.now(tz)
    target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    return target.isoformat()


class DailySchedulerManager:
    """Persistent daily scheduler orchestrator."""

    def __init__(self) -> None:
        self._scheduler: AsyncIOScheduler | None = None
        self._lock = asyncio.Lock()

    def _ensure_scheduler(self) -> AsyncIOScheduler:
        if self._scheduler is None:
            tz = get_user_tz(settings.scheduler_timezone)
            self._scheduler = AsyncIOScheduler(timezone=tz)
        return self._scheduler

    @property
    def is_running(self) -> bool:
        return self._scheduler is not None and self._scheduler.running

    def get_status(self) -> dict[str, Any]:
        """Return the current scheduler execution state."""
        state = get_scheduler_state()
        hour = state.get("hour", settings.scheduler_hour)
        minute = state.get("minute", settings.scheduler_minute)
        tz_name = state.get("timezone", settings.scheduler_timezone)
        paused = bool(state.get("paused", False))
        enabled = bool(state.get("enabled", settings.scheduler_enabled))

        job = self._scheduler.get_job(JOB_ID) if self._scheduler else None
        next_run_iso = None
        if not paused and enabled:
            if job and job.next_run_time:
                next_run_iso = job.next_run_time.isoformat()
            else:
                next_run_iso = compute_next_run(hour, minute, tz_name)

        return {
            "status": "paused" if paused else ("running" if self.is_running else "idle"),
            "enabled": enabled,
            "running": self.is_running,
            "paused": paused,
            "is_paused": paused,
            "timezone": tz_name,
            "hour": hour,
            "minute": minute,
            "scheduled_time": f"{hour:02d}:{minute:02d} {tz_name}",
            "next_run_at": next_run_iso,
            "next_run_iso": next_run_iso,
            "last_run_at": state.get("last_run_at"),
            "last_run_id": state.get("last_run_id"),
            "last_run_status": state.get("last_run_status"),
            "catchup_policy": state.get("catchup_policy", "run_immediately"),
            "missed_runs_count": len(state.get("missed_runs", [])),
            "recent_missed_runs": state.get("missed_runs", [])[:5],
            "server_time_ist": datetime.now(get_user_tz(tz_name)).isoformat(),
        }

    async def initialize(self) -> None:
        """Initialize scheduler on server startup with crash recovery and missed-run checks."""
        # 1. Recover any runs interrupted by server restart/crash
        cleaned = cleanup_zombie_runs()
        if cleaned:
            logger.warning(f"Server restart recovery: cleaned up {len(cleaned)} interrupted runs: {cleaned}")

        # 2. Load persistent state
        state = get_scheduler_state()
        hour = state.get("hour", settings.scheduler_hour)
        minute = state.get("minute", settings.scheduler_minute)
        tz_name = state.get("timezone", settings.scheduler_timezone)
        enabled = bool(state.get("enabled", settings.scheduler_enabled))
        paused = bool(state.get("paused", False))

        scheduler = self._ensure_scheduler()

        if enabled:
            scheduler.add_job(
                self._scheduled_job_wrapper,
                CronTrigger(hour=hour, minute=minute, timezone=get_user_tz(tz_name)),
                id=JOB_ID,
                replace_existing=True,
                max_instances=1,
                coalesce=True,
            )

            if not scheduler.running:
                scheduler.start()
                logger.info(f"Daily scheduler active at {hour:02d}:{minute:02d} ({tz_name})")

            if paused:
                job = scheduler.get_job(JOB_ID)
                if job:
                    job.pause()
                logger.info("Daily scheduler started in paused state (as persisted).")

        # 3. Check for missed runs if server was offline during scheduled window
        await self.check_and_handle_missed_runs()

        # 4. Update next_run_at in store
        status = self.get_status()
        save_scheduler_state({"next_run_at": status["next_run_at"]})

    def shutdown(self) -> None:
        if self._scheduler and self._scheduler.running:
            self._scheduler.shutdown(wait=False)
            logger.info("Daily scheduler shut down.")

    def pause(self) -> dict[str, Any]:
        """Pause the scheduler job and persist state."""
        scheduler = self._ensure_scheduler()
        job = scheduler.get_job(JOB_ID)
        if job:
            job.pause()
        save_scheduler_state({"paused": True, "next_run_at": None})
        logger.info("Daily scheduler paused by user.")
        return self.get_status()

    def resume(self) -> dict[str, Any]:
        """Resume the scheduler job and persist state."""
        scheduler = self._ensure_scheduler()
        job = scheduler.get_job(JOB_ID)
        if job:
            job.resume()
        save_scheduler_state({"paused": False})
        status = self.get_status()
        save_scheduler_state({"next_run_at": status["next_run_at"]})
        logger.info("Daily scheduler resumed by user.")
        return status

    def update_config(
        self,
        hour: int | None = None,
        minute: int | None = None,
        timezone_str: str | None = None,
        catchup_policy: str | None = None,
        enabled: bool | None = None,
    ) -> dict[str, Any]:
        """Update scheduler timing, timezone, and policies."""
        updates: dict[str, Any] = {}
        if hour is not None:
            updates["hour"] = max(0, min(23, hour))
        if minute is not None:
            updates["minute"] = max(0, min(59, minute))
        if timezone_str is not None:
            get_user_tz(timezone_str)  # validates or falls back
            updates["timezone"] = timezone_str
        if catchup_policy in ("run_immediately", "skip_and_notify"):
            updates["catchup_policy"] = catchup_policy
        if enabled is not None:
            updates["enabled"] = bool(enabled)

        saved = save_scheduler_state(updates)

        # Re-register job with new trigger
        scheduler = self._ensure_scheduler()
        if scheduler.get_job(JOB_ID):
            scheduler.reschedule_job(
                JOB_ID,
                trigger=CronTrigger(
                    hour=saved["hour"],
                    minute=saved["minute"],
                    timezone=get_user_tz(saved["timezone"]),
                ),
            )
            if saved.get("paused"):
                job = scheduler.get_job(JOB_ID)
                if job:
                    job.pause()

        status = self.get_status()
        save_scheduler_state({"next_run_at": status["next_run_at"]})
        return status

    def get_next_run_time(self) -> datetime:
        """Calculate the next scheduled execution time in the user's timezone."""
        state = get_scheduler_state()
        hour = state.get("hour", settings.scheduler_hour)
        minute = state.get("minute", settings.scheduler_minute)
        tz_name = state.get("timezone", settings.scheduler_timezone)
        tz = get_user_tz(tz_name)
        now = datetime.now(tz)
        target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if target <= now:
            target += timedelta(days=1)
        return target

    async def run_scheduled_pipeline(self) -> dict[str, Any]:
        """Execute scheduled daily pipeline with same-calendar-day duplicate prevention in Asia/Kolkata."""
        if is_pipeline_locked():
            logger.info("Skipping scheduled run: A daily agent execution is already in progress.")
            return {
                "status": "skipped",
                "reason": "A daily agent execution is already in progress.",
            }

        state = get_scheduler_state()
        tz = get_user_tz(state.get("timezone", settings.scheduler_timezone))
        now_dt = datetime.now(tz)
        today_date_str = now_dt.strftime("%Y-%m-%d")

        last_run_date = state.get("last_run_date")
        if last_run_date == today_date_str:
            logger.info(f"Skipping scheduled run: Already executed today ({today_date_str}) in {tz}.")
            return {
                "status": "skipped",
                "reason": f"Already executed today ({today_date_str}) in {tz}.",
            }

        recent_runs = list_runs(20)
        for r in recent_runs:
            created_at = r.get("created_at")
            if not created_at:
                continue
            try:
                r_dt = datetime.fromisoformat(created_at.replace("Z", "+00:00")).astimezone(tz)
                if r_dt.strftime("%Y-%m-%d") == today_date_str and r.get("status") in ("validating", "passed", "pending_review", "approved"):
                    logger.info(f"Skipping scheduled run: Successful or in-progress run exists for today ({today_date_str}).")
                    return {
                        "status": "skipped",
                        "reason": f"Already executed today ({today_date_str}) in {tz}.",
                    }
            except Exception:
                pass

        from .agent import run_daily_agent

        try:
            run = await run_daily_agent(trigger="scheduled")
        except RuntimeError as exc:
            logger.warning(f"Scheduled pipeline skipped: {exc}")
            return {
                "status": "skipped",
                "reason": str(exc),
            }

        save_scheduler_state({
            "last_run_date": today_date_str,
            "last_run_at": datetime.now(timezone.utc).isoformat(),
            "last_run_id": run.get("id"),
            "last_run_status": run.get("status", "unknown"),
        })
        return run

    async def _scheduled_job_wrapper(self) -> None:
        """Internal execution wrapper invoked by APScheduler cron trigger."""
        logger.info("Autonomous Daily Scheduler triggered scheduled run.")
        try:
            await self.run_scheduled_pipeline()
        except Exception as exc:
            logger.exception("Scheduled daily run encountered an unhandled exception")
            save_scheduler_state({
                "last_run_at": datetime.now(timezone.utc).isoformat(),
                "last_run_status": "failed",
            })

    async def check_and_handle_missed_runs(self) -> dict[str, Any] | None:
        """Detect if today's scheduled 09:00 IST run was missed during server downtime."""
        state = get_scheduler_state()
        if state.get("paused") or not state.get("enabled", True):
            return None

        tz = get_user_tz(state.get("timezone", settings.scheduler_timezone))
        now = datetime.now(tz)
        hour = state.get("hour", settings.scheduler_hour)
        minute = state.get("minute", settings.scheduler_minute)

        today_scheduled = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        today_date_str = now.strftime("%Y-%m-%d")

        # Only evaluate if the scheduled time for today has already elapsed
        if now <= today_scheduled:
            return None

        # Check if there is already a successful or running run for today
        recent_runs = list_runs(20)
        has_run_today = False
        for r in recent_runs:
            created_at = r.get("created_at")
            if not created_at:
                continue
            try:
                r_dt = datetime.fromisoformat(created_at.replace("Z", "+00:00")).astimezone(tz)
                if r_dt.strftime("%Y-%m-%d") == today_date_str:
                    has_run_today = True
                    break
            except Exception:
                pass

        if has_run_today:
            return None

        # Record missed run
        missed_event = {
            "date": today_date_str,
            "scheduled_for": today_scheduled.isoformat(),
            "detected_at": now.isoformat(),
            "policy": state.get("catchup_policy", "run_immediately"),
        }
        logger.warning(
            f"Missed scheduled run detected for {today_date_str} at {hour:02d}:{minute:02d} {tz}. Policy: {missed_event['policy']}"
        )
        record_missed_run(missed_event)

        # Execute catch-up if policy specifies
        if state.get("catchup_policy", "run_immediately") == "run_immediately":
            logger.info("Triggering catch-up run for missed scheduled daily slot...")
            from .agent import run_daily_agent
            # Run catch-up as a background task to not block server startup
            asyncio.create_task(run_daily_agent(trigger="scheduled_catchup"))

        return missed_event

    async def trigger_manual(
        self,
        problem_id: str | None = None,
        language: str | None = None,
        auto_approve: bool = False,
    ) -> dict[str, Any]:
        """Manually trigger daily agent run on-demand with concurrency protection."""
        from .agent import run_daily_agent

        run = await run_daily_agent(
            trigger="manual",
            problem_id=problem_id,
            language=language,
            auto_approve=auto_approve,
        )
        save_scheduler_state({
            "last_run_at": datetime.now(timezone.utc).isoformat(),
            "last_run_id": run.get("id"),
            "last_run_status": run.get("status", "unknown"),
        })
        return run


# Global singleton instance
scheduler_manager = DailySchedulerManager()

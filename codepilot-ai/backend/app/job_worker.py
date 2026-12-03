"""Durable Background Job Worker for Stage 13A.2.

Executes asynchronous external integration jobs (GitHub sync, LeetCode submission)
independently, durably, and with crash recovery.
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any

from .store import (
    get_job,
    get_pending_jobs,
    update_job,
    get_run,
    update_run,
    get_github_config,
)
from .github_service import sync_run_to_github
from .leetcode_service import submit_run_to_leetcode, reconcile_leetcode_submission

logger = logging.getLogger("codepilot.job_worker")

_job_event = asyncio.Event()
_worker_task: asyncio.Task | None = None
_running: bool = False
_active_jobs: set[str] = set()
_active_jobs_lock = asyncio.Lock()


def notify_job_available() -> None:
    """Signal the background worker that a new job is available in the queue."""
    _job_event.set()


async def process_single_job(job_id: str) -> dict[str, Any] | None:
    """Process a single job by ID with error isolation and status updates."""
    async with _active_jobs_lock:
        if job_id in _active_jobs:
            return None
        _active_jobs.add(job_id)

    try:
        job = get_job(job_id)
        if not job or job.get("status") not in ("queued", "retry_wait"):
            return job

        now_iso = datetime.now(timezone.utc).isoformat()
        attempts = job.get("attempts", 0) + 1
        update_job(job_id, {
            "status": "running",
            "started_at": now_iso,
            "attempts": attempts,
        })

        run_id = job.get("run_id")
        itype = job.get("integration_type")
        payload = job.get("payload", {})

        if itype == "github_sync":
            # GitHub export job
            force_flag = bool(payload.get("force", False))
            try:
                result = await sync_run_to_github(run_id, force=force_flag)
                completed_iso = datetime.now(timezone.utc).isoformat()
                st = result.get("status")

                if st == "synced":
                    update_job(job_id, {
                        "status": "succeeded",
                        "completed_at": completed_iso,
                        "result": result,
                        "error": None,
                    })
                elif st in ("blocked", "reconnect_required") or "expired or revoked" in str(result.get("reason", "")).lower():
                    update_job(job_id, {
                        "status": "blocked",
                        "completed_at": completed_iso,
                        "error": result.get("reason", "GitHub authentication failed: reconnection required."),
                        "result": result,
                    })
                else:
                    # Failure
                    update_job(job_id, {
                        "status": "failed",
                        "completed_at": completed_iso,
                        "error": result.get("reason", "GitHub synchronization failed."),
                        "result": result,
                    })
            except Exception as exc:
                logger.error(f"Error executing GitHub sync job {job_id}: {exc}", exc_info=True)
                update_job(job_id, {
                    "status": "failed",
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                    "error": f"Internal execution error: {type(exc).__name__}: {str(exc)[:200]}",
                })

        elif itype == "leetcode_submit":
            # LeetCode submission job
            lang = payload.get("language")
            force_flag = bool(payload.get("force", False))
            try:
                # 1. If run has outcome_unknown, reconcile first before resubmitting!
                run = get_run(run_id)
                if run and run.get("submission_status") == "outcome_unknown":
                    reconciled = await reconcile_leetcode_submission(run_id)
                    if reconciled.get("reconciled"):
                        completed_iso = datetime.now(timezone.utc).isoformat()
                        update_job(job_id, {
                            "status": "succeeded",
                            "completed_at": completed_iso,
                            "result": run.get("submission_result"),
                            "error": None,
                        })
                        return get_job(job_id)

                # 2. Execute submission
                result = await submit_run_to_leetcode(run_id, language=lang, force=force_flag)
                completed_iso = datetime.now(timezone.utc).isoformat()
                st = result.get("status")
                verdict = result.get("verdict")

                if st in ("submitted", "accepted") or verdict in (
                    "accepted", "wrong_answer", "compile_error", "runtime_error",
                    "time_limit_exceeded", "memory_limit_exceeded", "pending_verdict",
                ):
                    update_job(job_id, {
                        "status": "succeeded",
                        "completed_at": completed_iso,
                        "result": result,
                        "error": None,
                    })
                elif st in ("session_expired", "blocked") or verdict == "session_expired":
                    update_job(job_id, {
                        "status": "blocked",
                        "completed_at": completed_iso,
                        "error": result.get("reason", "LeetCode session expired or verification required."),
                        "result": result,
                    })
                elif st == "outcome_unknown" or verdict == "outcome_unknown":
                    update_job(job_id, {
                        "status": "outcome_unknown",
                        "completed_at": completed_iso,
                        "error": result.get("reason", "Submission delivery outcome is uncertain; reconciliation required."),
                        "result": result,
                    })
                else:
                    # delivery_failed or rejected
                    update_job(job_id, {
                        "status": "failed",
                        "completed_at": completed_iso,
                        "error": result.get("reason", "LeetCode submission failed."),
                        "result": result,
                    })
            except Exception as exc:
                logger.error(f"Error executing LeetCode submission job {job_id}: {exc}", exc_info=True)
                update_job(job_id, {
                    "status": "failed",
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                    "error": f"Internal execution error: {type(exc).__name__}: {str(exc)[:200]}",
                })

        return get_job(job_id)
    finally:
        async with _active_jobs_lock:
            _active_jobs.discard(job_id)


async def _worker_loop() -> None:
    """Continuous background worker loop processing pending jobs reactively."""
    global _running
    logger.info("Durable background job worker started.")
    while _running:
        try:
            # Wait for signal or timeout (fallback periodic polling every 4 seconds)
            try:
                await asyncio.wait_for(_job_event.wait(), timeout=4.0)
            except asyncio.TimeoutError:
                pass
            _job_event.clear()

            if not _running:
                break

            pending = get_pending_jobs()
            if pending:
                logger.info(f"Background worker processing {len(pending)} pending job(s)...")
                # Execute pending jobs concurrently without blocking one another
                tasks = [
                    asyncio.create_task(process_single_job(job["id"]))
                    for job in pending
                ]
                await asyncio.gather(*tasks, return_exceptions=True)

        except asyncio.CancelledError:
            logger.info("Durable background job worker cancelled.")
            break
        except Exception as exc:
            logger.error(f"Unexpected error in background job worker loop: {exc}", exc_info=True)
            await asyncio.sleep(2.0)


def start_job_worker() -> None:
    """Start the background worker if not already running."""
    global _worker_task, _running
    if _running and _worker_task and not _worker_task.done():
        return
    _running = True
    try:
        loop = asyncio.get_running_loop()
        _worker_task = loop.create_task(_worker_loop())
    except RuntimeError:
        pass


def stop_job_worker() -> None:
    """Stop the background worker."""
    global _worker_task, _running
    _running = False
    _job_event.set()
    if _worker_task and not _worker_task.done():
        _worker_task.cancel()

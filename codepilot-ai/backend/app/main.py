import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
from typing import Any
from urllib.parse import quote
from fastapi import FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from .scheduler_manager import scheduler_manager
from .compatibility import get_problem_compatibility_matrix, get_empirical_compatibility
from .config import settings, validate_production_configuration
from .logging_config import setup_logging
from .agent import run_daily_agent
from .llm import check_llm_readiness
from .selector import get_catalog, get_problem
from .store import (
    list_runs,
    get_run,
    update_run,
    get_github_config,
    save_github_config,
    clear_github_config,
    list_sync_history,
    get_leetcode_config,
    save_leetcode_config,
    clear_leetcode_config,
    get_submission,
    list_submissions,
    get_user_preferences,
    save_user_preferences,
    _get_data_dir,
    get_active_run,
    get_pipeline_status,
    get_pipeline_lock_info,
    is_pipeline_locked,
    release_pipeline_lock,
    cleanup_zombie_runs,
    enqueue_job,
    get_job,
    get_jobs_for_run,
    get_pending_jobs,
    update_job,
    recover_interrupted_jobs,
    list_jobs,
)
from .runner import validate_solutions, _docker_available
from .job_worker import (
    notify_job_available,
    start_job_worker,
    stop_job_worker,
)
from .github_service import (
    verify_token,
    verify_repo_access,
    list_user_repos,
    get_current_github_status,
    sync_run_to_github,
    validate_repo_identifier,
    validate_branch_name,
)
from .github_oauth import (
    is_oauth_configured,
    generate_oauth_state,
    validate_oauth_state,
    build_authorization_url,
    exchange_code_for_token,
    sanitize_redirect_url,
)
from .leetcode_service import (
    verify_session,
    get_current_leetcode_status,
    submit_run_to_leetcode,
    poll_submission_verdict,
    parse_leetcode_cookies,
    has_cookie_header,
    verify_current_stored_session,
    reconcile_leetcode_submission,
)
from .adaptive_selector import (
    get_selection_preview,
    get_revision_queue,
    select_adaptive_problem,
)
from .analytics import (
    build_full_analytics,
    compute_overall_summary,
    compute_topic_analytics,
    compute_language_analytics,
    compute_streak_analytics,
)

# Initialize application logging with credential redaction
setup_logging(settings.app_env, settings.log_level)
logger = logging.getLogger("codepilot.main")

# Daily Scheduler Manager singleton
scheduler = scheduler_manager._ensure_scheduler()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Validate production configuration and log diagnostics
    config_warnings = validate_production_configuration()
    for w in config_warnings:
        logger.warning(f"Configuration Warning: {w}")

    # Recover interrupted background jobs on restart and start worker
    recovered_jobs = recover_interrupted_jobs()
    if recovered_jobs > 0:
        logger.info(f"Crash recovery: recovered {recovered_jobs} background jobs")
    start_job_worker()

    # Initialize persistent daily scheduler manager with crash recovery & missed-run checks
    await scheduler_manager.initialize()
    yield
    stop_job_worker()
    scheduler_manager.shutdown()

app = FastAPI(title="CodePilot AI API", version="0.3.0", lifespan=lifespan)

# Production request size limiting & safe error handling middleware
@app.middleware("http")
async def security_and_limit_middleware(request: Request, call_next):
    # Enforce request body size limit
    content_length = request.headers.get("content-length")
    if content_length:
        try:
            if int(content_length) > settings.max_request_body_bytes:
                return JSONResponse(
                    status_code=413,
                    content={"detail": f"Request entity too large. Limit is {settings.max_request_body_bytes} bytes."},
                )
        except ValueError:
            pass

    try:
        response = await call_next(request)
        return response
    except Exception as exc:
        logger.exception("Unhandled server exception processing request")
        if settings.app_env.lower() == "production":
            return JSONResponse(
                status_code=500,
                content={"detail": "Internal server error. Diagnostic logs recorded.", "status": "error"},
            )
        return JSONResponse(
            status_code=500,
            content={"detail": f"{type(exc).__name__}: {str(exc)}", "status": "error"},
        )

app.add_middleware(
    CORSMiddleware,
    allow_origins=[x.strip() for x in settings.cors_origins.split(",") if x.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class RunRequest(BaseModel):
    problem_id: str | None = None
    language: str | None = None
    auto_approve: bool | None = False

class SchedulerConfigRequest(BaseModel):
    hour: int | None = None
    minute: int | None = None
    timezone: str | None = None
    catchup_policy: str | None = None
    enabled: bool | None = None

class SchedulerTriggerRequest(BaseModel):
    problem_id: str | None = None
    language: str | None = None
    auto_approve: bool | None = False

class RunApprovalRequest(BaseModel):
    submit: bool = False
    sync: bool = False
    language: str | None = None
    force: bool = False
    wait: bool = False
    async_mode: bool = False

class RunRejectionRequest(BaseModel):
    reason: str | None = None

class ValidateRequest(BaseModel):
    problem_id: str
    solutions: dict[str, Any]

class GitHubConnectRequest(BaseModel):
    token: str
    repository: str | None = None
    branch: str | None = "main"
    auto_sync: bool | None = True

class GitHubConfigRequest(BaseModel):
    repository: str
    branch: str | None = "main"
    auto_sync: bool | None = True

class SyncRunRequest(BaseModel):
    force: bool = False
    async_mode: bool = False
    wait: bool = False

class LeetCodeConnectRequest(BaseModel):
    raw_cookie: str | None = None
    session: str | None = None
    leetcode_session: str | None = None
    csrftoken: str | None = ""
    csrf_token: str | None = ""
    auto_submit: bool | None = False
    preferred_language: str | None = "python"

class LeetCodeConfigRequest(BaseModel):
    auto_submit: bool | None = False
    preferred_language: str | None = "python"

class RunSubmitRequest(BaseModel):
    language: str | None = None
    force: bool = False
    approve: bool = False
    async_mode: bool = False
    wait: bool = False

class UserPreferencesRequest(BaseModel):
    target_difficulty: str | None = None
    selection_mode: str | None = None
    revision_interval_days: int | None = None
    focus_topics: list[str] | None = None
    daily_goal: int | None = None

def require_agent_key(key: str | None):
    if settings.app_env.lower() == "production" and (not key or key != settings.agent_api_key):
        raise HTTPException(status_code=401, detail="Invalid agent API key")

@app.get("/health")
async def health():
    gh_status = get_current_github_status()
    lc_status = get_current_leetcode_status()
    return {
        "status": "ok",
        "service": "codepilot-ai",
        "stage": 6,
        "env": settings.app_env,
        "storage": "mongodb" if settings.mongodb_uri else "json_files",
        "docker_available": _docker_available(),
        "github_configured": gh_status["configured"],
        "github_connected": gh_status["connected"],
        "leetcode_configured": lc_status["configured"],
        "leetcode_connected": lc_status["connected"],
        "leetcode_auto_submit": lc_status["auto_submit"],
        "time": datetime.now(ZoneInfo(settings.scheduler_timezone)).isoformat(),
    }

@app.get("/ready")
async def readiness():
    """Production readiness probe checking persistent volume, docker sandbox, and model availability."""
    # Check data directory writability
    storage_ok = False
    storage_detail = ""
    try:
        data_path = _get_data_dir()
        test_file = data_path / ".readiness_probe"
        test_file.write_text("ready", encoding="utf-8")
        test_file.unlink(missing_ok=True)
        storage_ok = True
        storage_detail = f"Writable path: {data_path}"
    except Exception as exc:
        storage_detail = f"Storage write error: {exc}"

    docker_ok = _docker_available()
    llm_diag = await check_llm_readiness()

    all_ready = storage_ok
    status_code = 200 if all_ready else 503

    return JSONResponse(
        status_code=status_code,
        content={
            "status": "ready" if all_ready else "not_ready",
            "storage": {
                "status": "ok" if storage_ok else "error",
                "backend": "mongodb" if settings.mongodb_uri else "json_files",
                "detail": storage_detail,
            },
            "docker": {
                "available": docker_ok,
                "status": "connected" if docker_ok else "unavailable_on_host",
                "detail": "Sandbox container execution ready" if docker_ok else "Docker engine unreachable; validations will be marked skipped",
            },
            "llm": llm_diag,
            "scheduler": scheduler_manager.get_status(),
            "time": datetime.now(ZoneInfo(settings.scheduler_timezone)).isoformat(),
        },
    )

@app.get("/api/diagnostics")
async def diagnostics():
    """Comprehensive environment diagnostics for deployment validation and troubleshooting."""
    llm_diag = await check_llm_readiness()
    return {
        "service": "codepilot-ai",
        "stage": 6,
        "current_stage": 12,
        "app_env": settings.app_env,
        "storage": {
            "backend": "mongodb" if settings.mongodb_uri else "json_files",
            "data_dir": settings.data_dir,
            "runs_count": len(list_runs(500)),
            "submissions_count": len(list_submissions(500)),
        },
        "docker_sandbox": {
            "available": _docker_available(),
            "timeout_seconds": settings.sandbox_timeout_seconds,
            "memory_limit": settings.sandbox_memory_limit,
            "cpus_limit": settings.sandbox_cpus_limit,
            "pids_limit": settings.sandbox_pids_limit,
            "temp_dir": settings.sandbox_temp_dir or "system_default",
        },
        "llm_service": llm_diag,
        "scheduler": scheduler_manager.get_status(),
        "github": get_current_github_status(),
        "leetcode": get_current_leetcode_status(),
    }

@app.get("/api/problems")
async def problems():
    return {"items": get_catalog(), "count": len(get_catalog())}

@app.get("/api/runs")
async def runs(limit: int = 30):
    return {"items": list_runs(max(1, min(limit, 100)))}

@app.get("/api/runs/{run_id}")
async def get_run_by_id(run_id: str):
    run = get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return run

@app.get("/api/dashboard")
async def dashboard():
    items = list_runs(100)
    subs = list_submissions(100)
    prefs = get_user_preferences()

    analytics = build_full_analytics(items, subs, prefs)
    preview = get_selection_preview(items, prefs, limit=3)

    statuses = {}
    for item in items:
        status = item.get("status", "unknown")
        statuses[status] = statuses.get(status, 0) + 1
    topics = {}
    for item in items:
        for topic in item.get("problem", {}).get("topics", []):
            topics[topic] = topics.get(topic, 0) + 1

    pending_reviews = [
        r for r in items
        if r.get("status") == "pending_review" or r.get("review_status") == "pending"
    ]

    return {
        "total_runs": len(items),
        "generated": sum(1 for x in items if x.get("generation_status") == "generated"),
        "validated": sum(1 for x in items if x.get("validation_status") == "passed"),
        "accepted": sum(1 for x in items if x.get("submission_status") == "accepted"),
        "status_counts": statuses,
        "topic_counts": topics,
        "recent_runs": items[:10],
        "pending_reviews": pending_reviews[:10],
        "schedule": f"Daily at {settings.scheduler_hour:02d}:{settings.scheduler_minute:02d} {settings.scheduler_timezone}",
        "scheduler": scheduler_manager.get_status(),
        "sandbox": {
            "enabled": True,
            "stage": 12,
            "docker_available": _docker_available(),
            "timeout_seconds": settings.sandbox_timeout_seconds,
            "memory_limit": settings.sandbox_memory_limit,
            "supported_languages": ["python", "java", "cpp", "typescript"],
        },
        "github": get_current_github_status(),
        "leetcode": get_current_leetcode_status(),
        "stage": 12,
        "preferences": prefs,
        "selection_preview": preview,
        "analytics": analytics,
        "streaks": analytics.get("streaks"),
        "revision_queue": analytics.get("revision_queue", []),
        "agent_status": get_pipeline_status(),
        "active_run": get_active_run(),
        "pipeline_busy": is_pipeline_locked(),
    }

@app.get("/api/agent/status")
async def get_pipeline_agent_status():
    """Retrieve current pipeline lock and active execution status."""
    return get_pipeline_status()

@app.post("/api/agent/recover")
async def recover_agent_lock(x_agent_key: str | None = Header(default=None)):
    """Force release lingering or stale pipeline lock and mark any interrupted runs failed."""
    require_agent_key(x_agent_key)
    cleaned = cleanup_zombie_runs()
    released = release_pipeline_lock(force=True)
    return {
        "status": "recovered",
        "released": released,
        "cleaned_runs": cleaned,
    }

@app.post("/api/run")
async def run_now(
    request: RunRequest | None = None,
    problem_id: str | None = None,
    x_agent_key: str | None = Header(default=None),
):
    require_agent_key(x_agent_key)
    target_problem = (request.problem_id if request else None) or problem_id
    if target_problem:
        problem = get_problem(target_problem)
        if not problem:
            valid_ids = [p["id"] for p in get_catalog()]
            raise HTTPException(
                status_code=400,
                detail=f"Unknown problem_id '{target_problem}'. Valid options: {', '.join(valid_ids)}",
            )
        target_problem = problem["id"]

    target_lang = request.language if request else None
    auto_approve = bool(request.auto_approve) if request else False
    try:
        return await run_daily_agent(
            trigger="manual",
            problem_id=target_problem,
            language=target_lang,
            auto_approve=auto_approve,
        )
    except RuntimeError as exc:
        active = get_active_run()
        lock_info = get_pipeline_lock_info()
        return JSONResponse(
            status_code=409,
            content={
                "detail": str(exc),
                "active_run": active,
                "lock": lock_info,
            },
        )

@app.post("/api/validate")
async def validate_custom(
    request: ValidateRequest,
    x_agent_key: str | None = Header(default=None),
):
    require_agent_key(x_agent_key)
    problem = get_problem(request.problem_id)
    if not problem:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown problem_id '{request.problem_id}'. Check /api/problems.",
        )
    return validate_solutions(problem, request.solutions)

# Stage 3 & Stage 7A: GitHub Integration & OAuth Endpoints

@app.get("/api/github/status")
async def github_status():
    return get_current_github_status()

@app.get("/api/github/oauth/authorize")
async def github_oauth_authorize(redirect: bool = False, redirect_url: str | None = None):
    """Initiate GitHub OAuth authorization flow.
    
    Generates a cryptographically secure, unpredictable, single-use state parameter
    and returns or redirects to the GitHub authorization URL.
    """
    if not is_oauth_configured():
        raise HTTPException(
            status_code=400,
            detail="GitHub OAuth is not configured. Set GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET in backend configuration.",
        )

    state = generate_oauth_state(redirect_url=redirect_url)
    auth_url = build_authorization_url(state)

    if redirect:
        return RedirectResponse(url=auth_url, status_code=307)

    return {
        "authorization_url": auth_url,
        "state": state,
    }

@app.get("/api/github/oauth/callback")
async def github_oauth_callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    error_description: str | None = None,
):
    """Handle the GitHub OAuth authorization redirect callback.
    
    Validates single-use CSRF state, exchanges authorization code for user access token,
    retrieves user profile identity, stores credentials encrypted at rest, and redirects
    safely back to the frontend without disclosing tokens.
    """
    accept_header = request.headers.get("accept", "")
    is_browser = "text/html" in accept_header or "application/xhtml+xml" in accept_header or not ("application/json" in accept_header)

    logger.info(
        "event=oauth_callback_received has_code=%s has_state=%s is_browser=%s",
        bool(code),
        bool(state),
        is_browser,
    )

    def handle_error(status_code: int, error_msg: str, target_url: str | None = None):
        if is_browser:
            safe_target = sanitize_redirect_url(target_url)
            delim = "&" if "?" in safe_target else "?"
            return RedirectResponse(
                url=f"{safe_target}{delim}github_error={quote(error_msg)}",
                status_code=302,
            )
        raise HTTPException(status_code=status_code, detail=error_msg)

    # 1. Handle user cancellation or GitHub errors
    if error:
        err_detail = error_description or error
        logger.warning(f"GitHub OAuth callback received error: {error} - {err_detail}")
        return handle_error(400, f"GitHub authorization denied: {err_detail}")

    # 2. Validate single-use state
    is_valid, safe_redirect_url, state_err = validate_oauth_state(state)
    if not is_valid:
        logger.warning(f"GitHub OAuth invalid state rejection: {state_err}")
        return handle_error(400, state_err or "Invalid or expired OAuth state.")

    logger.info("event=oauth_state_validated status=success")

    # 3. Exchange code for access token
    if not code:
        return handle_error(400, "Missing authorization code from GitHub callback.", safe_redirect_url)

    token_result = await exchange_code_for_token(code)
    if not token_result.get("success"):
        err_msg = token_result.get("error", "Failed to exchange authorization code for access token.")
        return handle_error(400, err_msg, safe_redirect_url)

    logger.info("event=oauth_token_exchange_success token_type=bearer has_token=True")
    access_token = token_result["access_token"]

    # 4. Fetch authenticated user profile
    user_info = await verify_token(access_token)
    if not user_info.get("valid"):
        err_msg = user_info.get("error", "Failed to verify authenticated GitHub user profile.")
        return handle_error(400, err_msg, safe_redirect_url)

    logger.info(
        "event=oauth_profile_retrieved user=%s scopes_count=%d",
        user_info.get("login", ""),
        len(user_info.get("scopes", [])),
    )

    # 5. Persist credentials encrypted at rest
    existing_cfg = get_github_config()
    save_github_config({
        "token": access_token,
        "auth_type": "oauth",
        "repo": existing_cfg.get("repo", ""),
        "branch": existing_cfg.get("branch", "main"),
        "auto_sync": existing_cfg.get("auto_sync", True),
        "user_login": user_info.get("login", ""),
        "user_name": user_info.get("name", ""),
        "user_avatar": user_info.get("avatar_url", ""),
        "reconnect_required": False,
    })

    # Verify persistence before reporting success
    verified_cfg = get_github_config()
    if not verified_cfg.get("token") or verified_cfg.get("user_login") != user_info.get("login"):
        logger.error("OAuth persistence verification failed for user: %s", user_info.get("login"))
        return handle_error(500, "Failed to securely persist OAuth credentials. Please try connecting again.", safe_redirect_url)

    logger.info(f"GitHub OAuth connected for user: {user_info.get('login')}")

    # 6. Response or browser redirect
    if is_browser:
        safe_target = sanitize_redirect_url(safe_redirect_url)
        delim = "&" if "?" in safe_target else "?"
        return RedirectResponse(
            url=f"{safe_target}{delim}github_connected=true",
            status_code=302,
        )

    return {
        "status": "connected",
        "auth_type": "oauth",
        "user": {
            "login": user_info.get("login"),
            "name": user_info.get("name"),
            "avatar_url": user_info.get("avatar_url"),
        },
    }

@app.post("/api/github/connect")
async def github_connect(request: GitHubConnectRequest, x_agent_key: str | None = Header(default=None)):
    require_agent_key(x_agent_key)
    token = request.token.strip() if request.token else ""
    if not token:
        raise HTTPException(status_code=400, detail="Personal access token or OAuth token is required.")

    user_info = await verify_token(token)
    if not user_info.get("valid"):
        raise HTTPException(status_code=400, detail=user_info.get("error", "Invalid GitHub credentials."))

    repo = (request.repository or "").strip()
    branch = (request.branch or "main").strip()
    if repo:
        if not validate_repo_identifier(repo):
            raise HTTPException(status_code=400, detail=f"Invalid repository format '{repo}'. Expected 'owner/repo'.")
        repo_info = await verify_repo_access(token, repo, branch)
        if not repo_info.get("valid"):
            raise HTTPException(status_code=400, detail=repo_info.get("error", f"Cannot access repository '{repo}'."))

    save_github_config({
        "token": token,
        "auth_type": "pat",
        "repo": repo,
        "branch": branch,
        "auto_sync": bool(request.auto_sync if request.auto_sync is not None else True),
        "user_login": user_info.get("login", ""),
        "user_name": user_info.get("name", ""),
        "user_avatar": user_info.get("avatar_url", ""),
        "reconnect_required": False,
    })
    return get_current_github_status()

@app.post("/api/github/disconnect")
async def github_disconnect(x_agent_key: str | None = Header(default=None)):
    require_agent_key(x_agent_key)
    clear_github_config()
    return {
        "status": "disconnected",
        "revocation_guidance": "https://github.com/settings/applications",
    }

@app.get("/api/github/repos")
async def github_repos(x_agent_key: str | None = Header(default=None)):
    require_agent_key(x_agent_key)
    cfg = get_github_config()
    token = cfg.get("token") or settings.github_token
    if not token:
        return {"items": [], "count": 0}
    repos = await list_user_repos(token)
    return {"items": repos, "count": len(repos)}

@app.post("/api/github/config")
async def github_configure(request: GitHubConfigRequest, x_agent_key: str | None = Header(default=None)):
    require_agent_key(x_agent_key)
    cfg = get_github_config()
    token = cfg.get("token") or settings.github_token
    if not token:
        raise HTTPException(status_code=400, detail="GitHub is not connected. Connect a token first.")

    repo = request.repository.strip() if request.repository else ""
    branch = (request.branch or "main").strip()
    if not validate_repo_identifier(repo):
        raise HTTPException(status_code=400, detail=f"Invalid repository format '{repo}'. Expected 'owner/repo'.")
    if not validate_branch_name(branch):
        raise HTTPException(status_code=400, detail=f"Invalid branch name '{branch}'.")

    repo_info = await verify_repo_access(token, repo, branch)
    if not repo_info.get("valid"):
        raise HTTPException(status_code=400, detail=repo_info.get("error", "Could not verify repository access."))

    save_github_config({
        "repo": repo,
        "branch": branch,
        "auto_sync": bool(request.auto_sync if request.auto_sync is not None else True),
    })
    return get_current_github_status()

@app.post("/api/runs/{run_id}/sync")
async def sync_run(run_id: str, request: SyncRunRequest | None = None, x_agent_key: str | None = Header(default=None)):
    require_agent_key(x_agent_key)
    run = get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found.")

    force = request.force if request else False
    # Idempotency: If already synced, don't duplicate commits unless force=True
    if run.get("github_status") == "synced" and not force:
        return run.get("github_result") or {"status": "synced"}

    job = enqueue_job(run_id, "github_sync", payload={"force": force})

    if request and getattr(request, "async_mode", False):
        update_run(run_id, {"github_status": "queued"})
        notify_job_available()
        return {"status": "queued", "job_id": job["id"], "run_id": run_id}

    update_job(job["id"], {"status": "running", "started_at": datetime.now(timezone.utc).isoformat()})
    result = await sync_run_to_github(run_id, force=force)
    completed_iso = datetime.now(timezone.utc).isoformat()
    if result.get("status") == "synced":
        update_job(job["id"], {"status": "succeeded", "completed_at": completed_iso, "result": result})
    elif result.get("status") in ("blocked", "reconnect_required"):
        update_job(job["id"], {"status": "blocked", "completed_at": completed_iso, "error": result.get("reason"), "result": result})
    else:
        update_job(job["id"], {"status": "failed", "completed_at": completed_iso, "error": result.get("reason"), "result": result})

    if result.get("status") in ("failed", "blocked"):
        detail_msg = result.get("reason")
        if not detail_msg and result.get("files"):
            for f in result["files"]:
                if f.get("detail"):
                    detail_msg = f["detail"]
                    break
        raise HTTPException(status_code=400, detail=detail_msg or "Synchronization failed.")
    return result

@app.post("/api/runs/{run_id}/approve")
async def approve_run(run_id: str, request: RunApprovalRequest | None = None, x_agent_key: str | None = Header(default=None)):
    """Approve a Docker-validated run immediately (< 50ms) and enqueue requested external actions."""
    require_agent_key(x_agent_key)
    run = get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found.")

    run_status = run.get("status")
    val_status = run.get("validation_status")
    if val_status != "passed" or run_status in ("failed", "partial", "generation_unavailable", "unsupported"):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot approve run with validation status '{val_status}' and run status '{run_status}'. Only Docker-validated solutions can be approved.",
        )

    # If run was rejected, prevent approval unless explicitly forced
    force_flag = bool(getattr(request, "force", False))
    if run.get("review_status") == "rejected" and not force_flag:
        raise HTTPException(
            status_code=400,
            detail="Cannot approve a rejected run. Explicit force confirmation is required to overturn a rejection.",
        )

    # 1. Persist local approval immediately (< 15ms)
    now_iso = datetime.now(timezone.utc).isoformat()
    updates = {
        "review_status": "approved",
        "status": "approved",
        "reviewed_at": now_iso,
    }
    update_run(run_id, updates)
    run.update(updates)

    submission_result = None
    sync_result = None

    submit_flag = bool(request and request.submit)
    sync_flag = bool(request and request.sync)
    wait_flag = bool(request and getattr(request, "wait", False))

    # 2. Queue external actions independently
    if submit_flag:
        # Idempotent: return existing submission if already accepted or submitted unless force_flag is True
        if run.get("submission_status") in ("accepted", "submitted") and not force_flag:
            submission_result = run.get("submission_result") or {"status": "submitted", "verdict": run.get("submission_status")}
        else:
            sub_job = enqueue_job(
                run_id,
                "leetcode_submit",
                payload={"force": force_flag, "language": request.language if request else None},
            )
            update_run(run_id, {"submission_status": "queued"})
            submission_result = {"status": "queued", "verdict": "queued", "job_id": sub_job["id"]}

    if sync_flag:
        # Idempotent: return existing sync result if already synced unless force_flag is True
        if run.get("github_status") == "synced" and not force_flag:
            sync_result = run.get("github_result") or {"status": "synced"}
        else:
            sync_job = enqueue_job(
                run_id,
                "github_sync",
                payload={"force": force_flag},
            )
            update_run(run_id, {"github_status": "queued"})
            sync_result = {"status": "queued", "job_id": sync_job["id"]}

    notify_job_available()

    # Synchronous wait only if explicitly requested by wait=True
    if wait_flag:
        if submit_flag and submission_result and submission_result.get("job_id"):
            res = await submit_run_to_leetcode(run_id, language=request.language if request else None, force=force_flag)
            update_job(submission_result["job_id"], {"status": "succeeded", "result": res})
            submission_result = res
        if sync_flag and sync_result and sync_result.get("job_id"):
            res = await sync_run_to_github(run_id, force=force_flag)
            update_job(sync_result["job_id"], {"status": "succeeded", "result": res})
            sync_result = res

    fresh_run = get_run(run_id) or run
    return {
        "status": "approved",
        "run_id": run_id,
        "review_status": "approved",
        "message": "Solution approved. External actions queued.",
        "run": fresh_run,
        "submission": submission_result,
        "sync": sync_result,
        "github_status": fresh_run.get("github_status", "not_attempted"),
        "leetcode_status": fresh_run.get("submission_status", "not_submitted"),
    }

@app.post("/api/runs/{run_id}/reject")
async def reject_run(run_id: str, request: RunRejectionRequest | None = None, x_agent_key: str | None = Header(default=None)):
    """Reject a run to prevent submission or automated processing."""
    require_agent_key(x_agent_key)
    run = get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found.")

    reason = (request.reason if request and request.reason else "User rejected").strip()
    now_iso = datetime.now(timezone.utc).isoformat()
    updates = {
        "review_status": "rejected",
        "status": "rejected",
        "rejection_reason": reason,
        "reviewed_at": now_iso,
    }
    update_run(run_id, updates)
    return {
        "status": "rejected",
        "run_id": run_id,
        "reason": reason,
        "run": get_run(run_id),
    }

@app.get("/api/github/sync-history")
async def sync_history(limit: int = 20):
    return {"items": list_sync_history(limit=max(1, min(limit, 50)))}

# Stage 4: LeetCode Account Integration & Submission Endpoints

@app.get("/api/leetcode/status")
async def leetcode_status():
    return get_current_leetcode_status()

@app.post("/api/leetcode/connect")
async def leetcode_connect(request: LeetCodeConnectRequest, x_agent_key: str | None = Header(default=None)):
    require_agent_key(x_agent_key)
    
    # Auto-extract session and csrf tokens from raw cookie / cURL / separate inputs
    combined_input = (request.raw_cookie or "").strip()
    session_val = (request.session or request.leetcode_session or "").strip()
    csrf_val = (request.csrftoken or request.csrf_token or "").strip()

    if combined_input:
        extracted_session, extracted_csrf = parse_leetcode_cookies(combined_input)
        session = extracted_session or session_val
        csrftoken = extracted_csrf or csrf_val
    else:
        # If session_val contains key=value or cookie string, parse it too
        extracted_session, extracted_csrf = parse_leetcode_cookies(session_val)
        session = extracted_session or session_val
        csrftoken = extracted_csrf or csrf_val

    if not session:
        if (combined_input and has_cookie_header(combined_input)) or (session_val and has_cookie_header(session_val)):
            raise HTTPException(
                status_code=400,
                detail="Cookie header detected, but required 'LEETCODE_SESSION' cookie is missing.",
            )
        raise HTTPException(
            status_code=400,
            detail="LEETCODE_SESSION cookie is required. Paste your Cookie header or LEETCODE_SESSION value.",
        )

    user_info = await verify_session(session, csrftoken)
    if not user_info.get("valid"):
        raise HTTPException(status_code=400, detail=user_info.get("error", "Invalid or expired LeetCode session."))

    now_iso = datetime.now(timezone.utc).isoformat()
    save_leetcode_config({
        "session": session,
        "csrftoken": csrftoken,
        "username": user_info.get("username", ""),
        "user_slug": user_info.get("user_slug", user_info.get("username", "")),
        "is_premium": user_info.get("is_premium", False),
        "last_verified_at": now_iso,
        "session_valid": True,
        "reconnect_required": False,
        "auto_submit": bool(request.auto_submit if request.auto_submit is not None else False),
        "preferred_language": request.preferred_language or "python",
    })
    return get_current_leetcode_status()

@app.post("/api/leetcode/verify")
async def leetcode_verify(x_agent_key: str | None = Header(default=None)):
    """Re-verify the active stored LeetCode session against LeetCode's GraphQL user status API."""
    require_agent_key(x_agent_key)
    result = await verify_current_stored_session()
    if not result.get("valid"):
        raise HTTPException(status_code=400, detail=result.get("error", "Session is invalid or expired."))
    return result

@app.post("/api/leetcode/disconnect")
async def leetcode_disconnect(x_agent_key: str | None = Header(default=None)):
    require_agent_key(x_agent_key)
    clear_leetcode_config()
    return {"status": "disconnected"}

@app.post("/api/leetcode/config")
async def leetcode_configure(request: LeetCodeConfigRequest, x_agent_key: str | None = Header(default=None)):
    require_agent_key(x_agent_key)
    cfg = get_leetcode_config()
    session = cfg.get("session") or settings.leetcode_session
    if not session:
        raise HTTPException(status_code=400, detail="LeetCode is not connected. Add session cookie first.")

    save_leetcode_config({
        "auto_submit": bool(request.auto_submit if request.auto_submit is not None else False),
        "preferred_language": request.preferred_language or cfg.get("preferred_language", "python"),
    })
    return get_current_leetcode_status()

@app.post("/api/runs/{run_id}/submit")
async def submit_run(run_id: str, request: RunSubmitRequest | None = None, x_agent_key: str | None = Header(default=None)):
    require_agent_key(x_agent_key)
    run = get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found.")

    review_status = run.get("review_status")
    if review_status == "rejected":
        raise HTTPException(status_code=400, detail="Cannot submit a rejected run.")

    val_status = run.get("validation_status")
    if val_status != "passed":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot submit run with validation status '{val_status}'. Only Docker-validated solutions can be submitted.",
        )

    should_approve = bool(request and request.approve)
    force = bool(request and request.force)

    # Stage 12: Require explicit user approval before LeetCode submission
    if review_status == "pending" and not (should_approve or force):
        raise HTTPException(
            status_code=400,
            detail="Explicit user approval required before submission. Approve the run via POST /api/runs/{run_id}/approve or pass approve=True.",
        )

    if should_approve and review_status != "approved":
        update_run(run_id, {"review_status": "approved", "status": "approved"})

    # Idempotency: return existing submission if already accepted or submitted unless force is True
    if run.get("submission_status") in ("accepted", "submitted") and not force:
        return run.get("submission_result") or {"status": "submitted", "verdict": run.get("submission_status")}

    lang = request.language if request else None
    job = enqueue_job(run_id, "leetcode_submit", payload={"force": force, "language": lang})

    if request and getattr(request, "async_mode", False):
        update_run(run_id, {"submission_status": "queued"})
        notify_job_available()
        return {"status": "queued", "job_id": job["id"], "run_id": run_id}

    update_job(job["id"], {"status": "running", "started_at": datetime.now(timezone.utc).isoformat()})
    result = await submit_run_to_leetcode(run_id, language=lang, force=force)
    completed_iso = datetime.now(timezone.utc).isoformat()
    st = result.get("status")
    verdict = result.get("verdict")

    if st in ("submitted", "accepted") or verdict in (
        "accepted", "wrong_answer", "compile_error", "runtime_error",
        "time_limit_exceeded", "memory_limit_exceeded", "pending_verdict",
    ):
        update_job(job["id"], {"status": "succeeded", "completed_at": completed_iso, "result": result})
    elif st in ("session_expired", "blocked") or verdict == "session_expired":
        update_job(job["id"], {"status": "blocked", "completed_at": completed_iso, "error": result.get("reason"), "result": result})
    elif st == "outcome_unknown" or verdict == "outcome_unknown":
        update_job(job["id"], {"status": "outcome_unknown", "completed_at": completed_iso, "error": result.get("reason"), "result": result})
    else:
        update_job(job["id"], {"status": "failed", "completed_at": completed_iso, "error": result.get("reason"), "result": result})

    if result.get("status") == "rejected":
        raise HTTPException(status_code=400, detail=result.get("reason", "Submission rejected."))
    if result.get("status") == "session_expired":
        raise HTTPException(status_code=401, detail=result.get("reason", "LeetCode session has expired."))
    if result.get("status") in ("failed", "delivery_failed"):
        raise HTTPException(status_code=500, detail=result.get("reason", "Submission failed."))

    return result

@app.post("/api/runs/{run_id}/reconcile")
async def reconcile_run_submission(run_id: str, x_agent_key: str | None = Header(default=None)):
    """Reconcile pending or unknown submission state for a run against LeetCode platform."""
    require_agent_key(x_agent_key)
    run = get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found.")

    res = await reconcile_leetcode_submission(run_id)
    res["run"] = get_run(run_id) or run
    return res

# -------------------------------------------------------------
# Background Job Queue Endpoints (Stage 13A.2)
# -------------------------------------------------------------

@app.get("/api/runs/{run_id}/jobs")
async def get_run_jobs(run_id: str, x_agent_key: str | None = Header(default=None)):
    """Retrieve all background integration jobs for a specific run."""
    require_agent_key(x_agent_key)
    jobs = get_jobs_for_run(run_id)
    return {"run_id": run_id, "jobs": jobs, "count": len(jobs)}

@app.get("/api/jobs")
async def list_background_jobs(limit: int = 50, x_agent_key: str | None = Header(default=None)):
    """List recent background jobs and pending queue size."""
    require_agent_key(x_agent_key)
    jobs = list_jobs(limit)
    pending = get_pending_jobs()
    return {"jobs": jobs, "count": len(jobs), "pending_count": len(pending)}

@app.get("/api/jobs/{job_id}")
async def get_background_job(job_id: str, x_agent_key: str | None = Header(default=None)):
    """Get details of a specific background job."""
    require_agent_key(x_agent_key)
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    return job

@app.post("/api/jobs/{job_id}/retry")
async def retry_background_job(job_id: str, x_agent_key: str | None = Header(default=None)):
    """Retry a failed or blocked background job independently."""
    require_agent_key(x_agent_key)
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")

    updated = update_job(job_id, {
        "status": "queued",
        "next_retry_at": None,
        "error": None,
    })
    notify_job_available()
    return {"status": "queued", "job": updated}

@app.get("/api/leetcode/submissions/{submission_id}")
async def get_submission_by_id(submission_id: str, x_agent_key: str | None = Header(default=None)):
    require_agent_key(x_agent_key)
    sub = get_submission(submission_id)
    if not sub:
        raise HTTPException(status_code=404, detail=f"Submission '{submission_id}' not found.")

    # If pending, poll check endpoint to refresh verdict
    if sub.get("verdict") in ("pending_verdict", "submitted"):
        cfg = get_leetcode_config()
        session = cfg.get("session") or settings.leetcode_session
        csrftoken = cfg.get("csrftoken") or settings.leetcode_csrftoken
        if session:
            refreshed = await poll_submission_verdict(submission_id, session, csrftoken)
            if refreshed.get("verdict") and refreshed["verdict"] != "pending_verdict":
                from .store import update_submission
                update_submission(submission_id, {
                    "verdict": refreshed["verdict"],
                    "runtime": refreshed.get("runtime", ""),
                    "memory": refreshed.get("memory", ""),
                    "runtime_percentile": refreshed.get("runtime_percentile"),
                    "memory_percentile": refreshed.get("memory_percentile"),
                })
                sub = get_submission(submission_id)
    return sub

@app.get("/api/leetcode/submissions")
async def leetcode_submissions(limit: int = 20):
    return {"items": list_submissions(limit=max(1, min(limit, 50)))}

# Stage 5: Adaptive Selection, Analytics & Learning Intelligence Endpoints

@app.get("/api/adaptive/preview")
async def adaptive_preview(limit: int = 5):
    """Preview candidate problem rankings and rationales using current user history."""
    runs_history = list_runs(50)
    prefs = get_user_preferences()
    return get_selection_preview(runs_history, prefs, limit=max(1, min(limit, 10)))

@app.get("/api/adaptive/explanation")
async def adaptive_explanation():
    """Retrieve explanation for the most recent run's selection or upcoming adaptive pick."""
    runs_history = list_runs(20)
    if runs_history and runs_history[0].get("selection_rationale"):
        return {
            "source": "last_run",
            "run_id": runs_history[0]["id"],
            "rationale": runs_history[0]["selection_rationale"],
        }
    prefs = get_user_preferences()
    _, rationale = select_adaptive_problem(runs_history, prefs)
    return {
        "source": "next_selection",
        "rationale": rationale,
    }

@app.get("/api/analytics/summary")
async def analytics_summary():
    """Summary metrics with distinct denominators for Docker pass rate and LeetCode acceptance rate."""
    runs_history = list_runs(100)
    subs = list_submissions(100)
    return compute_overall_summary(runs_history, subs)

@app.get("/api/analytics/topics")
async def analytics_topics():
    """Topic performance breakdown with mastery statuses."""
    runs_history = list_runs(100)
    subs = list_submissions(100)
    return {"items": compute_topic_analytics(runs_history, subs)}

@app.get("/api/analytics/languages")
async def analytics_languages():
    """Language execution comparison and test pass rates."""
    runs_history = list_runs(100)
    return compute_language_analytics(runs_history)

@app.get("/api/analytics/streaks")
async def analytics_streaks():
    """Practice streaks and activity history based on actual user timezone dates."""
    runs_history = list_runs(100)
    return compute_streak_analytics(runs_history, settings.scheduler_timezone)

@app.get("/api/analytics/revision-queue")
async def analytics_revision_queue(limit: int = 20):
    """Prioritized revision candidates based on failures, stale topics, and spaced repetition."""
    runs_history = list_runs(100)
    prefs = get_user_preferences()
    queue = get_revision_queue(runs_history, prefs)
    return {"items": queue[:max(1, min(limit, 50))]}

@app.get("/api/preferences")
async def get_preferences():
    """Retrieve user practice preferences."""
    return get_user_preferences()

@app.post("/api/preferences")
async def update_preferences(req: UserPreferencesRequest, x_agent_key: str | None = Header(default=None)):
    """Update practice preferences with input validation."""
    require_agent_key(x_agent_key)
    updates: dict[str, Any] = {}

    if req.target_difficulty is not None:
        if req.target_difficulty not in ("adaptive", "Easy", "Medium", "Hard"):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid target_difficulty '{req.target_difficulty}'. Must be 'adaptive', 'Easy', 'Medium', or 'Hard'.",
            )
        updates["target_difficulty"] = req.target_difficulty

    if req.selection_mode is not None:
        if req.selection_mode not in ("balanced", "weak_topics", "new_problems", "spaced_revision"):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid selection_mode '{req.selection_mode}'. Must be 'balanced', 'weak_topics', 'new_problems', or 'spaced_revision'.",
            )
        updates["selection_mode"] = req.selection_mode

    if req.revision_interval_days is not None:
        if req.revision_interval_days < 1 or req.revision_interval_days > 30:
            raise HTTPException(status_code=400, detail="revision_interval_days must be between 1 and 30.")
        updates["revision_interval_days"] = req.revision_interval_days

    if req.focus_topics is not None:
        valid_topics = {t for p in get_catalog() for t in p.get("topics", [])}
        for t in req.focus_topics:
            if t not in valid_topics:
                raise HTTPException(status_code=400, detail=f"Unknown topic '{t}'. Valid catalog topics: {', '.join(sorted(valid_topics))}")
        updates["focus_topics"] = req.focus_topics

    if req.daily_goal is not None:
        if req.daily_goal < 1 or req.daily_goal > 10:
            raise HTTPException(status_code=400, detail="daily_goal must be between 1 and 10.")
        updates["daily_goal"] = req.daily_goal

    return save_user_preferences(updates)

# =============================================================
# Stage 12: Autonomous Daily Scheduler & Compatibility Endpoints
# =============================================================

@app.get("/api/scheduler/status")
async def get_scheduler_status():
    """Retrieve full operational status of the autonomous daily scheduler."""
    return scheduler_manager.get_status()

@app.post("/api/scheduler/pause")
async def pause_scheduler(x_agent_key: str | None = Header(default=None)):
    """Pause the autonomous daily scheduler."""
    require_agent_key(x_agent_key)
    return scheduler_manager.pause()

@app.post("/api/scheduler/resume")
async def resume_scheduler(x_agent_key: str | None = Header(default=None)):
    """Resume the autonomous daily scheduler."""
    require_agent_key(x_agent_key)
    return scheduler_manager.resume()

@app.post("/api/scheduler/trigger")
async def trigger_scheduler_manual(
    request: SchedulerTriggerRequest | None = None,
    x_agent_key: str | None = Header(default=None),
):
    """Manually trigger the daily agent pipeline immediately with optional target problem and language."""
    require_agent_key(x_agent_key)
    problem_id = request.problem_id if request else None
    language = request.language if request else None
    auto_approve = bool(request.auto_approve) if request else False
    try:
        return await scheduler_manager.trigger_manual(
            problem_id=problem_id,
            language=language,
            auto_approve=auto_approve,
        )
    except RuntimeError as exc:
        active = get_active_run()
        lock_info = get_pipeline_lock_info()
        return JSONResponse(
            status_code=409,
            content={
                "detail": str(exc),
                "active_run": active,
                "lock": lock_info,
            },
        )

@app.post("/api/scheduler/config")
async def configure_scheduler(
    request: SchedulerConfigRequest,
    x_agent_key: str | None = Header(default=None),
):
    """Update scheduler timing, timezone, catchup policy, and active state."""
    require_agent_key(x_agent_key)
    try:
        return scheduler_manager.update_config(
            hour=request.hour,
            minute=request.minute,
            timezone_str=request.timezone,
            catchup_policy=request.catchup_policy,
            enabled=request.enabled,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))

@app.get("/api/compatibility/{problem_id}")
async def get_problem_compatibility(problem_id: str):
    """Retrieve empirical cross-language compatibility status and warnings for a problem."""
    matrix = get_problem_compatibility_matrix(problem_id)
    return {
        "problem_id": problem_id,
        "languages": matrix,
    }

@app.get("/api/compatibility")
async def list_compatibility():
    """Retrieve full empirical cross-language compatibility audit summary."""
    from .compatibility import VERIFIED_COMPATIBILITY_AUDIT
    return {
        "catalog_size": len(get_catalog()),
        "verified_counts": {
            lang: len(problems)
            for lang, problems in VERIFIED_COMPATIBILITY_AUDIT.items()
        },
        "verified_problems": {
            lang: sorted(list(problems))
            for lang, problems in VERIFIED_COMPATIBILITY_AUDIT.items()
        },
    }

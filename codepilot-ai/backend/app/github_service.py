"""Secure GitHub REST API client and solution synchronization service for CodePilot AI Stage 3."""
from __future__ import annotations

import asyncio
import base64
import logging
import re
from datetime import datetime, timezone
from typing import Any

import httpx

logger = logging.getLogger("codepilot.github")

from .config import settings
from .store import (
    get_run,
    update_run,
    get_github_config,
    save_github_config,
    clear_github_config,
    record_sync_event,
    list_sync_history,
)

GITHUB_API_BASE = "https://api.github.com"
GITHUB_API_VERSION = "2022-11-28"

REPO_PATTERN = re.compile(r"^[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+$")
BRANCH_PATTERN = re.compile(r"^[a-zA-Z0-9/_.-]+$")

_sync_mutex = asyncio.Lock()
_active_sync_runs: set[str] = set()


def _get_headers(token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token.strip()}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": GITHUB_API_VERSION,
        "User-Agent": "CodePilot-AI-Agent",
    }


def validate_repo_identifier(repo: str) -> bool:
    return bool(repo and REPO_PATTERN.match(repo.strip()))


def validate_branch_name(branch: str) -> bool:
    return bool(branch and BRANCH_PATTERN.match(branch.strip()))


async def verify_token(token: str) -> dict[str, Any]:
    """Verify that a GitHub Personal Access Token or OAuth token is valid."""
    if not token or not token.strip():
        return {"valid": False, "error": "Token cannot be empty"}

    headers = _get_headers(token)
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(f"{GITHUB_API_BASE}/user", headers=headers)
            if resp.status_code == 200:
                data = resp.json()
                scopes_header = resp.headers.get("x-oauth-scopes", "")
                scopes = [s.strip() for s in scopes_header.split(",") if s.strip()]
                return {
                    "valid": True,
                    "login": data.get("login", ""),
                    "name": data.get("name", ""),
                    "avatar_url": data.get("avatar_url", ""),
                    "scopes": scopes,
                }
            elif resp.status_code == 401:
                return {"valid": False, "error": "Invalid or expired GitHub token"}
            elif resp.status_code == 403:
                return {"valid": False, "error": "GitHub API rate limit exceeded or access forbidden"}
            else:
                return {"valid": False, "error": f"GitHub API error ({resp.status_code})"}
    except Exception as exc:
        return {"valid": False, "error": f"Failed to connect to GitHub: {type(exc).__name__}"}


async def verify_repo_access(token: str, repo: str, branch: str = "main") -> dict[str, Any]:
    """Verify that the token has push permissions to the target repository."""
    if not validate_repo_identifier(repo):
        return {"valid": False, "error": f"Invalid repository format '{repo}'. Expected 'owner/repo'."}
    if not validate_branch_name(branch):
        return {"valid": False, "error": f"Invalid branch name '{branch}'."}

    headers = _get_headers(token)
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            resp = await client.get(f"{GITHUB_API_BASE}/repos/{repo.strip()}", headers=headers)
            if resp.status_code == 200:
                data = resp.json()
                permissions = data.get("permissions", {})
                can_push = permissions.get("push", True)  # Fine-grained tokens might omit permissions dict
                default_branch = data.get("default_branch", "main")

                # Verify or resolve branch
                branch_resp = await client.get(
                    f"{GITHUB_API_BASE}/repos/{repo.strip()}/branches/{branch.strip()}",
                    headers=headers,
                )
                branch_exists = branch_resp.status_code == 200

                return {
                    "valid": True,
                    "repo": data.get("full_name", repo),
                    "default_branch": default_branch,
                    "target_branch": branch,
                    "branch_exists": branch_exists,
                    "private": data.get("private", False),
                    "can_push": can_push,
                }
            elif resp.status_code == 404:
                return {
                    "valid": False,
                    "error": f"Repository '{repo}' was not found or the token does not have access.",
                }
            elif resp.status_code == 401:
                return {"valid": False, "error": "Invalid or expired GitHub credentials."}
            elif resp.status_code == 403:
                return {
                    "valid": False,
                    "error": "Access forbidden. Ensure the token has 'Contents: Read and Write' permission.",
                }
            else:
                return {"valid": False, "error": f"GitHub API returned HTTP {resp.status_code}"}
    except Exception as exc:
        return {"valid": False, "error": f"Network error checking repository: {type(exc).__name__}"}


async def list_user_repos(token: str) -> list[dict[str, Any]]:
    """List accessible repositories for the authenticated user."""
    if not token or not token.strip():
        return []

    headers = _get_headers(token)
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                f"{GITHUB_API_BASE}/user/repos?sort=updated&per_page=50&affiliation=owner,collaborator",
                headers=headers,
            )
            if resp.status_code == 200:
                items = resp.json()
                return [
                    {
                        "full_name": item["full_name"],
                        "name": item["name"],
                        "default_branch": item.get("default_branch", "main"),
                        "private": item.get("private", False),
                    }
                    for item in items
                    if "full_name" in item
                ]
            return []
    except Exception:
        return []


def get_current_github_status() -> dict[str, Any]:
    """Retrieve the current sanitized GitHub integration status."""
    cfg = get_github_config()
    token = cfg.get("token", "")
    is_disconnected = bool(cfg.get("disconnected"))
    has_token = bool(token and token.strip() and not is_disconnected)
    auth_type = cfg.get("auth_type")
    if not auth_type and has_token:
        auth_type = "pat"

    last_sync = None
    if has_token:
        history = list_sync_history(limit=1)
        if history:
            h = history[0]
            last_sync = {
                "run_id": h.get("run_id"),
                "problem_title": h.get("problem_title"),
                "status": h.get("status"),
                "timestamp": h.get("timestamp"),
                "repository": h.get("repository"),
                "commit_sha": h.get("commit_sha"),
            }

    is_connected = bool(has_token and (cfg.get("user_login") or token))
    user_data = None
    if is_connected and cfg.get("user_login"):
        user_data = {
            "login": cfg.get("user_login", ""),
            "name": cfg.get("user_name", ""),
            "avatar_url": cfg.get("user_avatar", ""),
        }
    elif is_connected:
        user_data = {
            "login": "github-user",
            "name": "",
            "avatar_url": "",
        }

    status_data = {
        "configured": has_token,
        "connected": is_connected,
        "auth_type": auth_type if has_token else None,
        "oauth_configured": bool(settings.github_client_id and settings.github_client_secret),
        "user": user_data,
        "repository": cfg.get("repo", ""),
        "branch": cfg.get("branch", "main"),
        "auto_sync": cfg.get("auto_sync", True),
        "last_sync": last_sync,
        "reconnect_required": bool(cfg.get("reconnect_required", False)),
    }

    if is_connected:
        logger.info(
            "event=github_status_connected auth_type=%s user=%s",
            auth_type,
            (user_data or {}).get("login", ""),
        )
    else:
        logger.info(
            "event=github_status_disconnected reason=%s",
            "explicit_disconnect" if is_disconnected else "no_credentials",
        )

    return status_data


def _format_solution_text(problem: dict[str, Any], lang: str, item: dict[str, Any]) -> str:
    comment = "#" if lang == "python" else "//"
    title = problem.get("title", "Problem")
    diff = problem.get("difficulty", "Unknown")
    approach = item.get("approach", "Standard algorithmic solution")
    tc = item.get("time_complexity", "O(n)")
    sc = item.get("space_complexity", "O(1)")
    code = (item.get("code") or "").strip()

    header = (
        f"{comment} Problem: {title}\n"
        f"{comment} Difficulty: {diff}\n"
        f"{comment} Language: {lang}\n"
        f"{comment} Approach: {approach}\n"
        f"{comment} Time Complexity: {tc}\n"
        f"{comment} Space Complexity: {sc}\n\n"
    )
    return header + code + "\n"


def _format_readme_text(run: dict[str, Any]) -> str:
    prob = run.get("problem", {})
    val_res = run.get("validation_result", {})
    langs = val_res.get("languages", {})
    title = prob.get("title", "Problem")
    pid = prob.get("id", "problem")
    diff = prob.get("difficulty", "Unknown")
    topics = ", ".join(prob.get("topics", [])) or "Algorithms"
    
    # Use deterministic run timestamp so repeated sync is strictly idempotent
    validated_at = run.get("created_at") or "Deterministic"
    if "T" in str(validated_at):
        try:
            dt = datetime.fromisoformat(str(validated_at).replace("Z", "+00:00"))
            validated_at = dt.strftime("%Y-%m-%d %H:%M:%S UTC")
        except Exception:
            pass

    lines = [
        f"# {title}",
        "",
        f"- **Problem ID:** `{pid}`",
        f"- **Difficulty:** {diff}",
        f"- **Topics:** {topics}",
        f"- **Validated:** {validated_at}",
        "",
        "## Sandboxed Validation Summary",
        "Solutions were executed and verified in an isolated Docker sandbox with zero network access.",
        "",
    ]

    for lang in ["python", "java", "cpp", "typescript"]:
        if lang in langs:
            res = langs[lang]
            st = res.get("status", "unknown")
            passed = res.get("tests_passed", 0)
            total = res.get("tests_total", 0)
            dur = res.get("duration_ms", 0)
            lines.append(f"- **{lang.upper()}:** Status `{st}` — {passed}/{total} test cases passed ({dur} ms)")

    lines.append("")
    lines.append("## Solution Implementations")
    solutions = run.get("solutions", {})
    for lang, sol in solutions.items():
        if lang in langs and langs[lang].get("status") == "passed":
            approach = sol.get("approach", "Implementation")
            tc = sol.get("time_complexity", "N/A")
            sc = sol.get("space_complexity", "N/A")
            lines.append(f"### {lang.capitalize()}")
            lines.append(f"- **Approach:** {approach}")
            lines.append(f"- **Time Complexity:** `{tc}`")
            lines.append(f"- **Space Complexity:** `{sc}`")
            lines.append("")

    return "\n".join(lines) + "\n"


async def _put_file_content(
    client: httpx.AsyncClient,
    headers: dict[str, str],
    repo: str,
    branch: str,
    path: str,
    content: str,
    commit_message: str,
) -> dict[str, Any]:
    """Put a file into GitHub Contents API, skipping redundant commits if content is identical."""
    url = f"{GITHUB_API_BASE}/repos/{repo}/contents/{path}"
    new_bytes = content.encode("utf-8")
    new_b64 = base64.b64encode(new_bytes).decode("ascii")

    try:
        # 1. Check existing remote file
        existing_sha = None
        try:
            existing_resp = await client.get(url, headers=headers, params={"ref": branch})
            if getattr(existing_resp, "status_code", None) == 200:
                data = existing_resp.json()
                existing_sha = data.get("sha")
                remote_b64 = data.get("content", "").replace("\n", "")
                try:
                    remote_text = base64.b64decode(remote_b64).decode("utf-8")
                    if remote_text.strip() == content.strip():
                        return {
                            "path": path,
                            "status": "unchanged",
                            "sha": existing_sha,
                            "detail": "Content identical to remote; skipped redundant commit.",
                        }
                except Exception:
                    pass
        except httpx.TimeoutException:
            return {
                "path": path,
                "status": "failed",
                "detail": "GitHub request timed out while checking existing file.",
            }
        except Exception:
            pass

        # 2. Put file to remote
        payload: dict[str, Any] = {
            "message": commit_message,
            "content": new_b64,
            "branch": branch,
        }
        if existing_sha:
            payload["sha"] = existing_sha

        put_resp = await client.put(url, headers=headers, json=payload)
        code = getattr(put_resp, "status_code", 500)
        if isinstance(code, int) and code in (200, 201):
            res_data = put_resp.json()
            commit_sha = res_data.get("commit", {}).get("sha", "")
            html_url = res_data.get("content", {}).get("html_url", "")
            return {
                "path": path,
                "status": "synced",
                "sha": res_data.get("content", {}).get("sha"),
                "commit_sha": commit_sha,
                "html_url": html_url,
            }
        elif isinstance(code, int) and code == 401:
            return {
                "path": path,
                "status": "failed",
                "detail": "GitHub authentication failed: OAuth token is expired or revoked. Reconnect your GitHub account.",
            }
        elif isinstance(code, int) and code == 403:
            return {
                "path": path,
                "status": "failed",
                "detail": "GitHub permission denied: insufficient repository push permissions or rate limit exceeded.",
            }
        elif isinstance(code, int) and code == 429:
            return {
                "path": path,
                "status": "rate_limited",
                "detail": "GitHub rate limit exceeded (HTTP 429).",
            }
        elif isinstance(code, int) and code == 409:
            return {
                "path": path,
                "status": "conflict",
                "detail": "Branch conflict or concurrent update detected.",
            }
        elif isinstance(code, int) and code >= 500:
            return {
                "path": path,
                "status": "failed",
                "detail": f"GitHub server error (HTTP {code}).",
            }
        else:
            err_msg = getattr(put_resp, "text", "")[:300]
            return {
                "path": path,
                "status": "failed",
                "detail": f"HTTP {code}: {err_msg}",
            }
    except httpx.TimeoutException:
        return {
            "path": path,
            "status": "failed",
            "detail": "GitHub connection timed out.",
        }
    except Exception as exc:
        return {
            "path": path,
            "status": "failed",
            "detail": f"GitHub error: {type(exc).__name__}: {str(exc)[:200]}",
        }


async def sync_run_to_github(run_id: str, force: bool = False) -> dict[str, Any]:
    """Synchronize an exact validated run to GitHub with rigorous eligibility checks."""
    run = get_run(run_id)
    if not run:
        return {"status": "failed", "reason": f"Run '{run_id}' not found"}

    # Concurrency control: prevent simultaneous sync of the same run
    async with _sync_mutex:
        if run_id in _active_sync_runs:
            return {"status": "syncing", "reason": "Synchronization is already in progress for this run"}
        _active_sync_runs.add(run_id)

    try:
        # Check eligibility:
        # 1. Run must not be in running/started state
        if run.get("status") in ("started", "running"):
            return {"status": "skipped", "reason": "Cannot synchronize an incomplete or running run."}

        # Idempotency check: If already synced and not forcing, return existing result
        if run.get("github_status") == "synced" and not force:
            return run.get("github_result") or {
                "status": "synced",
                "reason": "Run already synchronized to GitHub.",
            }

        # 2. Docker validation must have passed
        val_status = run.get("validation_status")
        if val_status != "passed" and not force:
            return {
                "status": "skipped",
                "reason": f"Run validation status is '{val_status}'. Only passed solutions are eligible for GitHub sync.",
            }

        # 3. Filter languages that passed testing
        val_result = run.get("validation_result", {})
        lang_results = val_result.get("languages", {})
        solutions = run.get("solutions", {})

        eligible_langs = [
            lang
            for lang, sol in solutions.items()
            if lang in lang_results and lang_results[lang].get("status") == "passed" and sol.get("code")
        ]

        if not eligible_langs:
            return {
                "status": "skipped",
                "reason": "No validated solution passed all Docker sandbox test cases.",
            }

        # 4. Resolve destination credentials & repository
        cfg = get_github_config()
        token = cfg.get("token") or settings.github_token
        repo = cfg.get("repo") or settings.github_repo
        branch = cfg.get("branch") or settings.github_branch or "main"

        if not (token and repo):
            update_run(
                run_id,
                {
                    "github_status": "skipped",
                    "github_result": {
                        "status": "skipped",
                        "reason": "GitHub export is not configured (missing token or repository)",
                    },
                },
            )
            return {"status": "skipped", "reason": "GitHub synchronization is not configured."}

        if not validate_repo_identifier(repo):
            return {
                "status": "failed",
                "reason": f"Configured destination repository '{repo}' is invalid. Must be 'owner/repo'.",
            }

        headers = _get_headers(token)
        slug = run.get("problem", {}).get("id", "problem")
        title = run.get("problem", {}).get("title", "Problem")
        now_iso = datetime.now(timezone.utc).isoformat()

        # Update run to syncing state
        update_run(run_id, {"github_status": "syncing"})

        ext_map = {
            "python": ("solution.py", "python"),
            "java": ("Solution.java", "java"),
            "cpp": ("solution.cpp", "cpp"),
            "typescript": ("solution.ts", "typescript"),
        }

        files_synced = []
        latest_commit_sha = None

        async with httpx.AsyncClient(timeout=25) as client:
            # First, sync each validated solution file
            for lang in eligible_langs:
                file_name, lang_dir = ext_map.get(lang, (f"solution.{lang}", lang))
                path = f"solutions/{slug}/{lang_dir}/{file_name}"
                content = _format_solution_text(run["problem"], lang, solutions[lang])
                msg = f"Add {title} {lang.capitalize()} solution [CodePilot AI]"

                res = await _put_file_content(client, headers, repo, branch, path, content, msg)
                files_synced.append(res)
                if res.get("commit_sha"):
                    latest_commit_sha = res["commit_sha"]

            # Next, create/update problem-level README.md
            readme_path = f"solutions/{slug}/README.md"
            readme_content = _format_readme_text(run)
            readme_msg = f"Update README for {title} [CodePilot AI]"
            readme_res = await _put_file_content(client, headers, repo, branch, readme_path, readme_content, readme_msg)
            files_synced.append(readme_res)
            if readme_res.get("commit_sha"):
                latest_commit_sha = readme_res["commit_sha"]

        all_ok = all(f["status"] in ("synced", "unchanged") for f in files_synced)
        overall_status = "synced" if all_ok else "failed"

        failure_reason = None
        if not all_ok:
            for f in files_synced:
                if f.get("detail"):
                    failure_reason = f["detail"]
                    break
            if not failure_reason:
                failure_reason = "One or more files failed to synchronize to GitHub."

            is_401 = any(
                "expired or revoked" in (f.get("detail") or "").lower() or "401" in (f.get("detail") or "")
                for f in files_synced
            )
            if is_401:
                save_github_config({"reconnect_required": True})

        sync_result = {
            "status": overall_status,
            "reason": failure_reason,
            "repository": repo,
            "branch": branch,
            "synced_at": now_iso,
            "commit_sha": latest_commit_sha,
            "commit_url": f"https://github.com/{repo}/commit/{latest_commit_sha}" if latest_commit_sha else None,
            "files": files_synced,
            "eligible_languages": eligible_langs,
        }

        # Persist to run store
        update_run(
            run_id,
            {
                "github_status": overall_status,
                "github_result": sync_result,
            },
        )

        # Record in sync history
        record_sync_event(
            {
                "run_id": run_id,
                "problem_id": slug,
                "problem_title": title,
                "status": overall_status,
                "repository": repo,
                "branch": branch,
                "commit_sha": latest_commit_sha,
                "files_count": len(files_synced),
            }
        )

        return sync_result

    finally:
        async with _sync_mutex:
            _active_sync_runs.discard(run_id)

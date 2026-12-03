"""Secure LeetCode account integration and submission tracking service for CodePilot AI Stage 4."""
from __future__ import annotations

import asyncio
import re
from datetime import datetime, timezone
from typing import Any

import httpx

from .config import settings
from .store import (
    get_run,
    update_run,
    get_leetcode_config,
    save_leetcode_config,
    clear_leetcode_config,
    record_submission,
    update_submission,
    get_submission,
    list_submissions,
    update_state,
)

LEETCODE_BASE = "https://leetcode.com"
LEETCODE_GRAPHQL = "https://leetcode.com/graphql"

LEETCODE_SLUG_MAP: dict[str, str] = {
    "two-sum": "two-sum",
    "valid-parentheses": "valid-parentheses",
    "best-time-buy-sell-stock": "best-time-to-buy-and-sell-stock",
    "best-time-to-buy-and-sell-stock": "best-time-to-buy-and-sell-stock",
    "binary-search": "binary-search",
    "product-except-self": "product-of-array-except-self",
    "longest-substring-without-repeating": "longest-substring-without-repeating-characters",
    "number-of-islands": "number-of-islands",
    "coin-change": "coin-change",
    "merge-k-sorted-lists": "merge-k-sorted-lists",
    "word-ladder": "word-ladder",
}

# Known question ID fallback cache (LeetCode frontend ID to GraphQL question ID)
QUESTION_ID_CACHE: dict[str, str] = {
    "two-sum": "1",
    "valid-parentheses": "20",
    "best-time-to-buy-and-sell-stock": "121",
    "binary-search": "704",
    "product-of-array-except-self": "238",
    "longest-substring-without-repeating-characters": "3",
    "number-of-islands": "200",
    "coin-change": "322",
    "merge-k-sorted-lists": "23",
    "word-ladder": "127",
}

LANGUAGE_LEETCODE_MAP: dict[str, str] = {
    "python": "python3",
    "java": "java",
    "cpp": "cpp",
    "typescript": "typescript",
}

_submission_mutex = asyncio.Lock()
_active_submissions: set[str] = set()


def clean_cookie_value(val: str) -> str:
    """Clean a cookie value by stripping quotes, escapes, carets, and backticks."""
    if not val:
        return ""
    v = val.strip()

    # Repeatedly strip wrapping quotes, escapes, carets, backticks
    changed = True
    while changed and v:
        prev = v
        # Strip trailing/leading shell escape artifacts
        v = re.sub(r'[\^`\\]+$', '', v)
        v = re.sub(r'^[\^`\\]+', '', v)
        # Strip wrapping matching single or double quotes
        if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
            v = v[1:-1]
        # Strip wrapping escaped quotes: \"val\" or ""val""
        if v.startswith(r'\"') and v.endswith(r'\"'):
            v = v[2:-2]
        if v.startswith('""') and v.endswith('""'):
            v = v[2:-2]
        v = v.strip()
        changed = (v != prev)

    # Remove any stray internal escaped quotes or backticks if surrounding quotes were unbalanced
    v = v.replace(r'\"', '').replace('""', '').replace('"', '').replace("'", "")
    v = v.strip(" ^`\\")
    return v


def extract_cookie_section(text: str) -> str:
    """Isolate the cookie header or flag argument if present."""
    # First normalize line continuations: \ or ^ or ` followed by newline
    norm = re.sub(r'[\^`\\]\r?\n\s*', ' ', text)

    # 1. Header flag: -H or --header with cookie: (case-insensitive)
    header_patterns = [
        # Single-quoted: -H 'cookie: ...'
        r"(?:-H|--header)\s+'([^']*(?:cookie|Cookie)[^']*)'",
        # Caret / backtick double quotes: -H ^"cookie: ...^" or -H `"cookie: ...`"
        r'(?:-H|--header)\s+[\^`]+"((?:[^"\\]|\\.|(?:\^")|(?:\`")|"")*(?:cookie|Cookie)(?:[^"\\]|\\.|(?:\^")|(?:\`")|"")*)[\^`]+"',
        # Double-quoted: -H "cookie: ..." with possible \" or "" inside
        r'(?:-H|--header)\s+"((?:[^"\\]|\\.|(?:\^")|(?:\`")|"")*(?:cookie|Cookie)(?:[^"\\]|\\.|(?:\^")|(?:\`")|"")*)"',
    ]
    for pat in header_patterns:
        m = re.search(pat, norm, re.IGNORECASE)
        if m:
            content = m.group(1)
            # Remove leading "cookie:" or "Cookie:"
            return re.sub(r'^\s*cookie\s*:\s*', '', content, flags=re.IGNORECASE)

    # 2. Flag: -b or --cookie
    cookie_flag_patterns = [
        # Single-quoted: -b '...'
        r"(?:-b|--cookie)\s+'([^']+)'",
        # Caret / backtick double quotes: -b ^"...^" or --cookie `"..."`
        r'(?:-b|--cookie)\s+[\^`]+"((?:[^"\\]|\\.|(?:\^")|(?:\`")|"")+)[\^`]+"',
        # Double-quoted: -b "..." with possible \" or "" inside
        r'(?:-b|--cookie)\s+"((?:[^"\\]|\\.|(?:\^")|(?:\`")|"")+)"',
        # Unquoted: -b LEETCODE_SESSION=...
        r"(?:-b|--cookie)\s+([^\s'\"]+)",
    ]
    for pat in cookie_flag_patterns:
        m = re.search(pat, norm, re.IGNORECASE)
        if m:
            return m.group(1)

    # 3. Direct Cookie header line: Cookie: ...
    cookie_line = re.search(r'(?:^|\r?\n)\s*cookie\s*:\s*([^\r\n]+)', norm, re.IGNORECASE)
    if cookie_line:
        return cookie_line.group(1)

    # Fallback to normalized text
    return norm


def has_cookie_header(raw_input: str) -> bool:
    """Return True if the input appears to contain an HTTP Cookie header or cURL cookie flag."""
    if not raw_input:
        return False
    # Check for -H or --header with cookie:
    if re.search(r'(?:-H|--header)\s+[\^`\'"]*(?:cookie\s*:)', raw_input, re.IGNORECASE):
        return True
    # Check for -b or --cookie
    if re.search(r'(?:-b|--cookie)\b', raw_input, re.IGNORECASE):
        return True
    # Check for Cookie: header line
    if re.search(r'(?:^|\r?\n)\s*cookie\s*:', raw_input, re.IGNORECASE):
        return True
    # Check for standard cookie-like key-value pairs
    if re.search(r'(?:^|[;\s])(?:csrftoken|cf_clearance|_ga|sessionid)\s*=', raw_input, re.IGNORECASE):
        return True
    return False


def parse_leetcode_cookies(raw_input: str) -> tuple[str, str]:
    """Extract LEETCODE_SESSION and csrftoken from diverse user inputs.
    
    Supports:
    - Raw session JWT / token string
    - Standard cookie string: 'LEETCODE_SESSION=...; csrftoken=...'
    - HTTP header format: 'Cookie: LEETCODE_SESSION=...; csrftoken=...'
    - cURL command strings copied from browser DevTools (bash, Windows CMD, PowerShell)
    - Fallback extraction of csrftoken from 'x-csrftoken' header if present in cURL
    """
    if not raw_input:
        return "", ""

    text = raw_input.strip()
    norm = re.sub(r'[\^`\\]\r?\n\s*', ' ', text)
    cookie_section = extract_cookie_section(norm)

    def extract_val(key: str, src: str) -> str:
        pattern = rf'(?:^|[;\s]){key}\s*=\s*([^;]+)'
        m = re.search(pattern, src, re.IGNORECASE)
        if m:
            raw_val = m.group(1)
            # If the raw_val is followed by next cURL flag (e.g. -H, --data, etc.)
            flag_split = re.split(r'\s+-(?:H|-header|b|-cookie|-d|-data|-X|-o|-u|\-)\b', raw_val, maxsplit=1)
            val = flag_split[0]
            return clean_cookie_value(val)
        return ""

    session = extract_val("LEETCODE_SESSION", cookie_section)
    if not session and cookie_section != norm:
        session = extract_val("LEETCODE_SESSION", norm)

    csrftoken = extract_val("csrftoken", cookie_section)
    if not csrftoken and cookie_section != norm:
        csrftoken = extract_val("csrftoken", norm)

    # Fallback for csrf in x-csrftoken header
    if not csrftoken:
        csrf_header = re.search(r"(?:-H|--header)\s+[\"']?x-csrftoken\s*:\s*([^\"'\s]+)", norm, re.IGNORECASE)
        if not csrf_header:
            csrf_header = re.search(r"x-csrftoken\s*:\s*([^\"'\s\r\n;]+)", norm, re.IGNORECASE)
        if csrf_header:
            csrftoken = clean_cookie_value(csrf_header.group(1))

    # If no key=value match was found and text doesn't look like curl/headers,
    # treat the input as a direct raw session token
    if not session and not text.lower().startswith("curl") and "cookie" not in text.lower() and "=" not in text:
        session = clean_cookie_value(text)

    return session, csrftoken


def _get_last_submission_summary() -> dict[str, Any] | None:
    subs = list_submissions(limit=1)
    if subs:
        s = subs[0]
        return {
            "id": s.get("id"),
            "problem_id": s.get("problem_id"),
            "problem_title": s.get("problem_title"),
            "language": s.get("language"),
            "verdict": s.get("verdict"),
            "runtime": s.get("runtime"),
            "memory": s.get("memory"),
            "timestamp": s.get("created_at"),
        }
    return None


def _get_headers(session: str, csrftoken: str, referer: str = LEETCODE_BASE) -> dict[str, str]:
    cookie_parts = []
    if session:
        cookie_parts.append(f"LEETCODE_SESSION={session.strip()}")
    if csrftoken:
        cookie_parts.append(f"csrftoken={csrftoken.strip()}")

    headers = {
        "Cookie": "; ".join(cookie_parts),
        "Referer": referer,
        "Origin": LEETCODE_BASE,
        "Content-Type": "application/json",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ),
    }
    if csrftoken:
        headers["x-csrftoken"] = csrftoken.strip()
    return headers


def get_current_leetcode_status() -> dict[str, Any]:
    """Retrieve sanitized LeetCode connection status without leaking session secrets."""
    cfg = get_leetcode_config()
    has_session = bool(cfg.get("session") and not cfg.get("disconnected"))
    username = cfg.get("username", "")
    session_valid = bool(cfg.get("session_valid", True if (has_session and username) else False)) if has_session else False
    reconnect_required = bool(
        cfg.get("reconnect_required", False)
        or (has_session and not session_valid)
    )

    return {
        "configured": has_session,
        "connected": bool(has_session and username),
        "username": username if has_session else "",
        "user_slug": cfg.get("user_slug", username if has_session else ""),
        "is_premium": bool(cfg.get("is_premium", False)) if has_session else False,
        "last_verified_at": cfg.get("last_verified_at") if has_session else None,
        "session_valid": session_valid,
        "auto_submit": bool(cfg.get("auto_submit", False)),
        "preferred_language": cfg.get("preferred_language", "python"),
        "last_submission": _get_last_submission_summary(),
        "reconnect_required": reconnect_required,
    }


async def verify_session(session: str, csrftoken: str = "") -> dict[str, Any]:
    """Verify LeetCode session validity via LeetCode's GraphQL user status query."""
    if not session or not session.strip():
        return {"valid": False, "error": "LEETCODE_SESSION cookie is required"}

    headers = _get_headers(session, csrftoken, referer="https://leetcode.com")
    query = """
    query userStatus {
        userStatus {
            isSignedIn
            username
            userSlug
            isPremium
        }
    }
    """
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            resp = await client.post(
                LEETCODE_GRAPHQL,
                headers=headers,
                json={"query": query, "variables": {}},
            )
            if resp.status_code == 200:
                data = resp.json().get("data", {}).get("userStatus", {})
                is_signed_in = data.get("isSignedIn", False)
                username = data.get("username", "")
                if is_signed_in and username:
                    return {
                        "valid": True,
                        "username": username,
                        "user_slug": data.get("userSlug", username),
                        "is_premium": data.get("isPremium", False),
                    }
                else:
                    return {
                        "valid": False,
                        "error": "Session cookie is expired or not authenticated. Please log into leetcode.com and copy fresh cookies.",
                    }
            elif resp.status_code in (401, 403):
                return {"valid": False, "error": "LeetCode authentication rejected (HTTP 401/403). Session may be expired or blocked by Cloudflare."}
            else:
                return {"valid": False, "error": f"LeetCode GraphQL returned HTTP {resp.status_code}"}
    except httpx.TimeoutException:
        return {"valid": False, "error": "Connection to LeetCode timed out. Please check your internet connection."}
    except Exception as exc:
        return {"valid": False, "error": f"Failed to connect to LeetCode: {type(exc).__name__}"}


async def verify_current_stored_session() -> dict[str, Any]:
    """Re-verify the currently stored LeetCode session against LeetCode GraphQL API."""
    cfg = get_leetcode_config()
    session = cfg.get("session")
    csrftoken = cfg.get("csrftoken", "")
    if not session or cfg.get("disconnected"):
        return {
            "valid": False,
            "error": "No LeetCode session is configured. Please connect your account.",
            "status": get_current_leetcode_status(),
        }

    user_info = await verify_session(session, csrftoken)
    now_iso = datetime.now(timezone.utc).isoformat()
    if user_info.get("valid"):
        save_leetcode_config({
            "username": user_info.get("username", ""),
            "user_slug": user_info.get("user_slug", ""),
            "is_premium": user_info.get("is_premium", False),
            "last_verified_at": now_iso,
            "session_valid": True,
            "reconnect_required": False,
        })
        return {
            "valid": True,
            "username": user_info.get("username"),
            "user_slug": user_info.get("user_slug"),
            "is_premium": user_info.get("is_premium"),
            "last_verified_at": now_iso,
            "status": get_current_leetcode_status(),
        }
    else:
        save_leetcode_config({
            "last_verified_at": now_iso,
            "session_valid": False,
            "reconnect_required": True,
        })
        return {
            "valid": False,
            "error": user_info.get("error", "LeetCode session verification failed."),
            "last_verified_at": now_iso,
            "status": get_current_leetcode_status(),
        }


async def get_question_id(slug: str, session: str = "", csrftoken: str = "") -> str:
    """Resolve LeetCode internal questionId for a problem slug."""
    mapped_slug = LEETCODE_SLUG_MAP.get(slug, slug)
    if mapped_slug in QUESTION_ID_CACHE:
        return QUESTION_ID_CACHE[mapped_slug]

    headers = _get_headers(session, csrftoken, referer=f"https://leetcode.com/problems/{mapped_slug}/")
    query = """
    query questionData($titleSlug: String!) {
        question(titleSlug: $titleSlug) {
            questionId
            questionFrontendId
            title
        }
    }
    """
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                LEETCODE_GRAPHQL,
                headers=headers,
                json={"query": query, "variables": {"titleSlug": mapped_slug}},
            )
            if resp.status_code == 200:
                qid = resp.json().get("data", {}).get("question", {}).get("questionId")
                if qid:
                    QUESTION_ID_CACHE[mapped_slug] = str(qid)
                    return str(qid)
    except Exception:
        pass

    return QUESTION_ID_CACHE.get(mapped_slug, "1")


async def poll_submission_verdict(submission_id: str | int, session: str, csrftoken: str = "") -> dict[str, Any]:
    """Poll LeetCode check endpoint to retrieve the actual platform verdict."""
    url = f"{LEETCODE_BASE}/submissions/detail/{submission_id}/check/"
    headers = _get_headers(session, csrftoken, referer=f"{LEETCODE_BASE}/submissions/detail/{submission_id}/")

    # State translation mapping
    status_map = {
        "Accepted": "accepted",
        "Wrong Answer": "wrong_answer",
        "Compile Error": "compile_error",
        "Runtime Error": "runtime_error",
        "Time Limit Exceeded": "time_limit_exceeded",
        "Memory Limit Exceeded": "memory_limit_exceeded",
        "Output Limit Exceeded": "time_limit_exceeded",
    }

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            for attempt in range(4):
                if attempt > 0:
                    await asyncio.sleep(1.5)

                resp = await client.get(url, headers=headers)
                if resp.status_code == 200:
                    data = resp.json()
                    state = data.get("state", "").upper()

                    if state in ("PENDING", "STARTED"):
                        continue

                    if state == "SUCCESS":
                        status_msg = data.get("status_msg", "unknown")
                        verdict = status_map.get(status_msg, status_msg.lower().replace(" ", "_"))

                        return {
                            "verdict": verdict,
                            "status_msg": status_msg,
                            "runtime": data.get("status_runtime", ""),
                            "runtime_percentile": data.get("runtime_percentile"),
                            "memory": data.get("status_memory", ""),
                            "memory_percentile": data.get("memory_percentile"),
                            "total_correct": data.get("total_correct"),
                            "total_testcases": data.get("total_testcases"),
                            "compile_error": data.get("compile_error", ""),
                            "error_detail": data.get("full_runtime_error", "") or data.get("std_output", ""),
                            "state": "completed",
                        }
                elif resp.status_code in (401, 403):
                    return {"verdict": "session_expired", "error_detail": "LeetCode session expired during polling."}

            return {"verdict": "pending_verdict", "state": "pending"}
    except Exception as exc:
        return {"verdict": "unknown", "error_detail": f"Polling error: {type(exc).__name__}"}


async def submit_run_to_leetcode(
    run_id: str,
    language: str | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """Execute authenticated LeetCode submission for a completed, Docker-validated run."""
    run = get_run(run_id)
    if not run:
        return {"status": "failed", "verdict": "failed", "reason": f"Run '{run_id}' not found"}

    # Concurrency control
    async with _submission_mutex:
        if run_id in _active_submissions:
            return {"status": "submitting", "verdict": "submitting", "reason": "Submission already in progress."}
        _active_submissions.add(run_id)

    try:
        # Eligibility Checks
        # 1. Run must be complete
        if run.get("status") in ("started", "running"):
            return {"status": "skipped", "verdict": "not_submitted", "reason": "Cannot submit an incomplete run."}

        # 2. Local Docker validation must have passed (mandatory: force cannot bypass)
        val_status = run.get("validation_status")
        if val_status != "passed":
            return {
                "status": "rejected",
                "verdict": "rejected",
                "reason": f"Run validation status is '{val_status}'. Only Docker-validated solutions can be submitted.",
            }

        # Idempotency check: If already submitted and accepted or submitted, don't duplicate submission unless force=True
        if run.get("submission_status") in ("accepted", "submitted") and not force:
            return run.get("submission_result") or {
                "status": "submitted",
                "verdict": run.get("submission_status"),
                "reason": "Run already submitted to LeetCode.",
            }

        cfg = get_leetcode_config()
        session = cfg.get("session") or settings.leetcode_session
        csrftoken = cfg.get("csrftoken") or settings.leetcode_csrftoken

        # Idempotency & Reconciliation: If submission_id exists and verdict was pending or unknown, reconcile first
        existing_sub_id = run.get("submission_id") or (run.get("submission_result") or {}).get("id")
        if existing_sub_id and not force and session:
            try:
                refreshed = await poll_submission_verdict(existing_sub_id, session, csrftoken)
                actual_v = refreshed.get("verdict", "unknown")
                if actual_v not in ("unknown", "pending_verdict", "session_expired"):
                    sub_record = run.get("submission_result") or {}
                    sub_record.update({
                        "id": str(existing_sub_id),
                        "run_id": run_id,
                        "status": "submitted",
                        "verdict": actual_v,
                        "runtime": refreshed.get("runtime", sub_record.get("runtime", "")),
                        "memory": refreshed.get("memory", sub_record.get("memory", "")),
                        "runtime_percentile": refreshed.get("runtime_percentile"),
                        "memory_percentile": refreshed.get("memory_percentile"),
                        "total_correct": refreshed.get("total_correct"),
                        "total_testcases": refreshed.get("total_testcases"),
                    })
                    record_submission(sub_record)
                    run_updates: dict[str, Any] = {
                        "submission_status": actual_v,
                        "submission_result": sub_record,
                    }
                    if actual_v == "accepted":
                        run_updates["status"] = "accepted"
                        update_state(run["problem"], "accepted")
                    update_run(run_id, run_updates)
                    return sub_record
            except Exception:
                pass

        # 3. Determine target language and verify solution source
        target_lang = (language or run.get("target_language") or cfg.get("preferred_language") or "python").lower()

        val_result = run.get("validation_result", {})
        lang_res = val_result.get("languages", {}).get(target_lang, {})
        if lang_res.get("status") != "passed":
            return {
                "status": "rejected",
                "verdict": "rejected",
                "reason": f"Language '{target_lang}' did not pass local Docker tests (status: {lang_res.get('status')}).",
            }

        solution_obj = run.get("solutions", {}).get(target_lang)
        code = solution_obj.get("code") if solution_obj else None
        if not code or not code.strip():
            return {
                "status": "failed",
                "verdict": "failed",
                "reason": f"No solution code found for language '{target_lang}'.",
            }

        # 4. Verify LeetCode session
        session = cfg.get("session") or settings.leetcode_session
        csrftoken = cfg.get("csrftoken") or settings.leetcode_csrftoken
        if not session:
            return {
                "status": "skipped",
                "verdict": "not_submitted",
                "reason": "LeetCode account is not connected. Add LEETCODE_SESSION in settings.",
            }

        # 5. Resolve problem slug and question ID
        problem_id = run.get("problem", {}).get("id", "two-sum")
        leetcode_slug = LEETCODE_SLUG_MAP.get(problem_id, problem_id)
        leetcode_lang = LANGUAGE_LEETCODE_MAP.get(target_lang, "python3")
        question_id = await get_question_id(leetcode_slug, session, csrftoken)

        # 6. Submit to LeetCode REST API
        submit_url = f"{LEETCODE_BASE}/problems/{leetcode_slug}/submit/"
        headers = _get_headers(session, csrftoken, referer=f"{LEETCODE_BASE}/problems/{leetcode_slug}/")
        payload = {
            "lang": leetcode_lang,
            "question_id": question_id,
            "typed_code": code,
        }

        update_run(run_id, {"submission_status": "submitting"})
        now_iso = datetime.now(timezone.utc).isoformat()

        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.post(submit_url, headers=headers, json=payload)
            if resp.status_code == 200:
                data = resp.json()
                submission_id = data.get("submission_id")
                if not submission_id:
                    err_msg = data.get("error") or "No submission_id returned by LeetCode."
                    return {"status": "failed", "verdict": "failed", "reason": err_msg}

                # Poll initial verdict
                verdict_data = await poll_submission_verdict(submission_id, session, csrftoken)
                actual_verdict = verdict_data.get("verdict", "pending_verdict")

                submission_record = {
                    "id": str(submission_id),
                    "run_id": run_id,
                    "problem_id": problem_id,
                    "leetcode_slug": leetcode_slug,
                    "language": target_lang,
                    "status": "submitted",
                    "verdict": actual_verdict,
                    "runtime": verdict_data.get("runtime", ""),
                    "runtime_percentile": verdict_data.get("runtime_percentile"),
                    "memory": verdict_data.get("memory", ""),
                    "memory_percentile": verdict_data.get("memory_percentile"),
                    "total_correct": verdict_data.get("total_correct"),
                    "total_testcases": verdict_data.get("total_testcases"),
                    "timestamp": now_iso,
                    "submission_url": f"{LEETCODE_BASE}/submissions/detail/{submission_id}/",
                    "error_detail": verdict_data.get("error_detail", ""),
                }
                record_submission(submission_record)

                run_updates: dict[str, Any] = {
                    "submission_status": actual_verdict,
                    "submission_id": str(submission_id),
                    "submission_result": submission_record,
                }
                if actual_verdict == "accepted":
                    run_updates["status"] = "accepted"
                    update_state(run["problem"], "accepted")

                update_run(run_id, run_updates)
                return submission_record

            elif resp.status_code in (401, 403):
                reason = "LeetCode session expired or Cloudflare verification required."
                save_leetcode_config({"session_valid": False, "reconnect_required": True})
                update_run(run_id, {"submission_status": "session_expired", "submission_error": reason})
                return {"status": "session_expired", "verdict": "session_expired", "reason": reason}
            elif resp.status_code == 429:
                reason = "LeetCode rate limit reached (HTTP 429). Please wait before submitting again."
                update_run(run_id, {"submission_status": "rate_limited", "submission_error": reason})
                return {"status": "rate_limited", "verdict": "rate_limited", "reason": reason}
            elif resp.status_code == 499:
                reason = "LeetCode Cloudflare edge closed connection (HTTP 499) - session cookie may be invalid, expired, or challenge-blocked."
                save_leetcode_config({"session_valid": False, "reconnect_required": True})
                update_run(run_id, {"submission_status": "delivery_failed", "submission_error": reason})
                return {"status": "delivery_failed", "verdict": "delivery_failed", "reason": reason}
            else:
                reason = f"LeetCode submission endpoint returned HTTP {resp.status_code}."
                update_run(run_id, {"submission_status": "delivery_failed", "submission_error": reason})
                return {"status": "delivery_failed", "verdict": "delivery_failed", "reason": reason}

    except (httpx.TimeoutException, httpx.ConnectError) as exc:
        reason = f"LeetCode connection timeout/error ({type(exc).__name__}). Delivery not confirmed."
        update_run(run_id, {"submission_status": "delivery_failed", "submission_error": reason})
        return {"status": "delivery_failed", "verdict": "delivery_failed", "reason": reason}
    except Exception as exc:
        reason = f"Submission error: {type(exc).__name__}: {str(exc)[:300]}"
        update_run(run_id, {"submission_status": "delivery_failed", "submission_error": reason})
        return {"status": "delivery_failed", "verdict": "delivery_failed", "reason": reason}

    finally:
        async with _submission_mutex:
            _active_submissions.discard(run_id)


async def reconcile_leetcode_submission(run_id: str) -> dict[str, Any]:
    """Reconcile the actual LeetCode submission status for a run before retrying."""
    run = get_run(run_id)
    if not run:
        return {"reconciled": False, "reason": f"Run '{run_id}' not found"}

    cfg = get_leetcode_config()
    session = cfg.get("session") or settings.leetcode_session
    csrftoken = cfg.get("csrftoken") or settings.leetcode_csrftoken

    existing_sub_id = run.get("submission_id") or (run.get("submission_result") or {}).get("id")
    if existing_sub_id and session:
        try:
            verdict_data = await poll_submission_verdict(existing_sub_id, session, csrftoken)
            actual_v = verdict_data.get("verdict", "unknown")
            if actual_v not in ("unknown", "pending_verdict", "session_expired"):
                sub_record = run.get("submission_result") or {}
                sub_record.update({
                    "id": str(existing_sub_id),
                    "run_id": run_id,
                    "status": "submitted",
                    "verdict": actual_v,
                    "runtime": verdict_data.get("runtime", sub_record.get("runtime", "")),
                    "memory": verdict_data.get("memory", sub_record.get("memory", "")),
                    "runtime_percentile": verdict_data.get("runtime_percentile"),
                    "memory_percentile": verdict_data.get("memory_percentile"),
                })
                record_submission(sub_record)
                run_updates: dict[str, Any] = {
                    "submission_status": actual_v,
                    "submission_result": sub_record,
                }
                if actual_v == "accepted":
                    run_updates["status"] = "accepted"
                    update_state(run["problem"], "accepted")
                update_run(run_id, run_updates)
                return {"reconciled": True, "verdict": actual_v, "submission": sub_record}
        except Exception:
            pass

    # If status was outcome_unknown and no submission can be matched:
    if run.get("submission_status") == "outcome_unknown":
        update_run(run_id, {
            "submission_status": "delivery_failed",
            "submission_error": "No platform submission record was confirmed. Safe to retry.",
        })
        return {
            "reconciled": True,
            "verdict": "delivery_failed",
            "reason": "No submission record confirmed on LeetCode.",
        }

    return {
        "reconciled": False,
        "verdict": run.get("submission_status", "not_submitted"),
        "reason": "Could not confirm submission verdict on LeetCode.",
    }

"""GitHub OAuth Web Application Authorization Service for CodePilot AI Stage 7A.

Implements the official GitHub OAuth Web Application flow with:
- Cryptographically secure single-use CSRF state generation and validation
- State expiration (TTL: 10 minutes)
- Server-side authorization code exchange
- Open redirect protection
- Sanitized, token-safe error handling and diagnostics
"""
from __future__ import annotations

import logging
import secrets
import threading
import time
from typing import Any
from urllib.parse import urlencode, urlparse

import httpx

from .config import settings

logger = logging.getLogger("codepilot.github_oauth")

GITHUB_OAUTH_AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
GITHUB_OAUTH_TOKEN_URL = "https://github.com/login/oauth/access_token"

# State cache: state_token -> {"created_at": float, "redirect_url": str}
_oauth_states: dict[str, dict[str, Any]] = {}
_state_lock = threading.Lock()
STATE_TTL_SECONDS = 600  # 10 minutes


def _prune_expired_states() -> None:
    """Remove expired state values from memory."""
    now = time.time()
    expired = [k for k, v in _oauth_states.items() if now - v.get("created_at", 0) > STATE_TTL_SECONDS]
    for k in expired:
        _oauth_states.pop(k, None)


def sanitize_redirect_url(url: str | None, default: str | None = None) -> str:
    """Validate and sanitize redirect URL to prevent open redirect vulnerabilities.
    
    Only allows redirects to the configured frontend origin or allowed CORS origins.
    """
    default_origin = (default or settings.frontend_url or "http://localhost:3000").rstrip("/")
    if not url or not url.strip():
        return default_origin

    candidate = url.strip()
    try:
        parsed_candidate = urlparse(candidate)
        # Require http or https scheme
        if parsed_candidate.scheme not in ("http", "https"):
            return default_origin

        candidate_origin = f"{parsed_candidate.scheme}://{parsed_candidate.netloc}".rstrip("/").lower()
        
        # Check against allowed origins
        allowed_origins = {
            urlparse(default_origin).netloc.lower(): default_origin,
        }
        for origin in settings.cors_origins.split(","):
            orig = origin.strip()
            if orig:
                parsed_allowed = urlparse(orig)
                if parsed_allowed.netloc:
                    allowed_origins[parsed_allowed.netloc.lower()] = orig.rstrip("/")

        if parsed_candidate.netloc.lower() in allowed_origins:
            # Preserve path and safe query params if on the same host
            path = parsed_candidate.path or "/"
            query = f"?{parsed_candidate.query}" if parsed_candidate.query else ""
            return f"{parsed_candidate.scheme}://{parsed_candidate.netloc}{path}{query}"

        return default_origin
    except Exception:
        return default_origin


def generate_oauth_state(redirect_url: str | None = None) -> str:
    """Generate a cryptographically secure, unpredictable, single-use state value."""
    with _state_lock:
        _prune_expired_states()
        state = secrets.token_urlsafe(32)
        safe_redirect = sanitize_redirect_url(redirect_url)
        _oauth_states[state] = {
            "created_at": time.time(),
            "redirect_url": safe_redirect,
        }
        return state


def validate_oauth_state(state: str | None) -> tuple[bool, str | None, str | None]:
    """Validate a returned state value.
    
    Enforces:
    - Non-empty presence
    - Exists in cache
    - Not expired
    - Single-use (immediately deleted on lookup)

    Returns:
        tuple[is_valid, redirect_url, error_message]
    """
    if not state or not state.strip():
        return False, None, "Missing OAuth state parameter."

    with _state_lock:
        _prune_expired_states()
        data = _oauth_states.pop(state.strip(), None)
        if data is None:
            return False, None, "Invalid, expired, or already used OAuth state. Please retry login."

        now = time.time()
        if now - data.get("created_at", 0) > STATE_TTL_SECONDS:
            return False, None, "OAuth state has expired. Please retry login."

        return True, data.get("redirect_url"), None


def is_oauth_configured() -> bool:
    """Return True if GitHub OAuth client ID and secret are configured."""
    return bool(settings.github_client_id and settings.github_client_secret)


def build_authorization_url(state: str) -> str:
    """Build the GitHub OAuth authorization URL with required parameters."""
    client_id = settings.github_client_id.strip() if settings.github_client_id else ""
    callback_url = settings.github_oauth_callback_url.strip() if settings.github_oauth_callback_url else ""
    scope = settings.github_oauth_scope.strip() if settings.github_oauth_scope else "repo"

    params = {
        "client_id": client_id,
        "redirect_uri": callback_url,
        "scope": scope,
        "state": state,
        "allow_signup": "true",
    }
    return f"{GITHUB_OAUTH_AUTHORIZE_URL}?{urlencode(params)}"


async def exchange_code_for_token(code: str) -> dict[str, Any]:
    """Exchange a GitHub authorization code for an OAuth user access token.
    
    Safe implementation:
    - Never logs secrets or tokens
    - Uses strict HTTP timeouts
    - Returns structured outcome
    """
    if not code or not code.strip():
        return {"success": False, "error": "Authorization code is required."}

    if not is_oauth_configured():
        return {
            "success": False,
            "error": "GitHub OAuth is not configured on this server (GITHUB_CLIENT_ID / GITHUB_CLIENT_SECRET missing).",
        }

    client_id = settings.github_client_id.strip()
    client_secret = settings.github_client_secret.strip()
    callback_url = settings.github_oauth_callback_url.strip()

    payload = {
        "client_id": client_id,
        "client_secret": client_secret,
        "code": code.strip(),
        "redirect_uri": callback_url,
    }
    headers = {
        "Accept": "application/json",
        "User-Agent": "CodePilot-AI-Agent",
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(GITHUB_OAUTH_TOKEN_URL, json=payload, headers=headers)
            if resp.status_code != 200:
                logger.error(f"GitHub token exchange returned HTTP status {resp.status_code}")
                return {
                    "success": False,
                    "error": f"GitHub token endpoint returned HTTP {resp.status_code}.",
                }

            data = resp.json()

            # Check for GitHub OAuth error response: {"error": "...", "error_description": "..."}
            if "error" in data:
                err = data.get("error")
                desc = data.get("error_description", "Token exchange failed.")
                logger.warning(f"GitHub token exchange failed: {err} - {desc}")
                return {
                    "success": False,
                    "error": desc or err,
                    "error_code": err,
                }

            access_token = data.get("access_token")
            if not access_token:
                return {
                    "success": False,
                    "error": "No access token returned in GitHub response.",
                }

            token_type = data.get("token_type", "bearer")
            scope = data.get("scope", "")

            return {
                "success": True,
                "access_token": access_token,
                "token_type": token_type,
                "scope": scope,
            }
    except httpx.TimeoutException:
        logger.error("Timeout connecting to GitHub OAuth token endpoint.")
        return {"success": False, "error": "Connection to GitHub timed out during token exchange."}
    except Exception as exc:
        logger.error(f"Unexpected error during token exchange: {type(exc).__name__}: {exc}")
        return {"success": False, "error": f"Failed to exchange code: {type(exc).__name__}"}

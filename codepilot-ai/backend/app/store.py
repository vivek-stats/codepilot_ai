import json
import logging
import os
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any
import uuid
from pymongo import MongoClient, DESCENDING
from .config import settings
from .crypto import encrypt_secret, decrypt_secret

logger = logging.getLogger("codepilot.store")

_lock = Lock()

# In-memory working caches
_memory_runs: list[dict[str, Any]] = []
_memory_state: dict[str, Any] = {"completed_topics": {}, "last_problem_ids": []}
_memory_github_config: dict[str, Any] = {}
_memory_sync_history: list[dict[str, Any]] = []
_memory_leetcode_config: dict[str, Any] = {}
_memory_submissions: list[dict[str, Any]] = []
_memory_preferences: dict[str, Any] = {}
_memory_scheduler_state: dict[str, Any] = {}
_memory_jobs: list[dict[str, Any]] = []

_client = None
_db = None
_mongo_unreachable_until: float = 0.0
_initialized_from_disk = False


def _get_data_dir() -> Path:
    p = Path(settings.data_dir)
    if not p.is_absolute():
        p = (Path(__file__).resolve().parent.parent / p).resolve()
    p.mkdir(parents=True, exist_ok=True)
    return p


def _atomic_write_json(filename: str, data: Any) -> None:
    """Atomically write JSON data to disk using a temporary file and atomic rename."""
    try:
        data_dir = _get_data_dir()
        target_path = data_dir / filename
        # Create temp file in same directory to ensure same filesystem for atomic rename
        with tempfile.NamedTemporaryFile("w", dir=data_dir, delete=False, encoding="utf-8", prefix=f"{filename}.tmp-") as tf:
            json.dump(data, tf, indent=2, ensure_ascii=False)
            tf.flush()
            os.fsync(tf.fileno())
            temp_name = tf.name
        os.replace(temp_name, target_path)
    except Exception as exc:
        logger.error(f"Failed atomic write to {filename}: {type(exc).__name__}: {exc}")


def _read_json_file(filename: str, default: Any) -> Any:
    """Safely read and parse a JSON file from the data directory with fallback."""
    try:
        target_path = _get_data_dir() / filename
        if not target_path.exists():
            return default
        content = target_path.read_text(encoding="utf-8").strip()
        if not content:
            return default
        return json.loads(content)
    except Exception as exc:
        logger.warning(f"Error reading {filename}, using default: {type(exc).__name__}: {exc}")
        return default


def _init_from_disk() -> None:
    """Load persistent JSON data from disk into memory caches on initial start."""
    global _initialized_from_disk
    with _lock:
        if _initialized_from_disk:
            return

        loaded_runs = _read_json_file("runs.json", [])
        if isinstance(loaded_runs, list):
            _memory_runs.clear()
            _memory_runs.extend(loaded_runs)

        loaded_state = _read_json_file("state.json", {})
        if isinstance(loaded_state, dict):
            _memory_state.clear()
            _memory_state.update({"completed_topics": {}, "last_problem_ids": [], **loaded_state})

        loaded_gh = _read_json_file("github_config.json", {})
        if isinstance(loaded_gh, dict):
            _memory_github_config.clear()
            _memory_github_config.update(loaded_gh)

        loaded_sync = _read_json_file("sync_history.json", [])
        if isinstance(loaded_sync, list):
            _memory_sync_history.clear()
            _memory_sync_history.extend(loaded_sync)

        loaded_lc = _read_json_file("leetcode_config.json", {})
        if isinstance(loaded_lc, dict):
            _memory_leetcode_config.clear()
            _memory_leetcode_config.update(loaded_lc)

        loaded_subs = _read_json_file("submissions.json", [])
        if isinstance(loaded_subs, list):
            _memory_submissions.clear()
            _memory_submissions.extend(loaded_subs)

        loaded_pref = _read_json_file("preferences.json", {})
        if isinstance(loaded_pref, dict):
            _memory_preferences.clear()
            _memory_preferences.update(loaded_pref)

        loaded_scheduler = _read_json_file("scheduler_state.json", {})
        if isinstance(loaded_scheduler, dict):
            _memory_scheduler_state.clear()
            _memory_scheduler_state.update(loaded_scheduler)

        loaded_jobs = _read_json_file("jobs.json", [])
        if isinstance(loaded_jobs, list):
            _memory_jobs.clear()
            _memory_jobs.extend(loaded_jobs)

        _initialized_from_disk = True


# Initialize on import
_init_from_disk()


def _collection(name: str):
    global _client, _db, _mongo_unreachable_until
    if not settings.mongodb_uri:
        return None
    now = time.time()
    if now < _mongo_unreachable_until:
        return None
    client = None
    try:
        if _client is None:
            client = MongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=1200)
            client.admin.command("ping")
            _client = client
            _db = _client[settings.mongodb_database]
        return _db[name]
    except Exception as exc:
        if client is not None:
            try:
                client.close()
            except Exception:
                pass
        _client = None
        _db = None
        _mongo_unreachable_until = now + 30.0
        logger.warning(f"MongoDB unavailable, falling back to local persistent store for 30s: {exc}")
        return None


# -------------------------------------------------------------
# Run History Persistence
# -------------------------------------------------------------

def save_run(run: dict[str, Any]) -> dict[str, Any]:
    run.setdefault("created_at", datetime.now(timezone.utc).isoformat())
    col = _collection("runs")
    if col is not None:
        try:
            col.insert_one(run.copy())
        except Exception:
            pass

    with _lock:
        # Avoid duplicate run IDs in memory
        _memory_runs[:] = [r for r in _memory_runs if r.get("id") != run.get("id")]
        _memory_runs.insert(0, run.copy())
        del _memory_runs[500:]
        _atomic_write_json("runs.json", _memory_runs)
    return run


def list_runs(limit: int = 30) -> list[dict[str, Any]]:
    col = _collection("runs")
    if col is not None:
        try:
            docs = list(col.find({}, {"_id": 0}).sort("created_at", DESCENDING).limit(limit))
            if docs:
                return docs
        except Exception:
            pass

    with _lock:
        return [r.copy() for r in _memory_runs[:limit]]


def get_run(run_id: str) -> dict[str, Any] | None:
    col = _collection("runs")
    if col is not None:
        try:
            doc = col.find_one({"id": run_id}, {"_id": 0})
            if doc:
                return doc
        except Exception:
            pass

    with _lock:
        found = next((r.copy() for r in _memory_runs if r.get("id") == run_id), None)
        if found:
            return found
        # Fallback to reading disk if written by an external tool or script
        disk_runs = _read_json_file("runs.json", [])
        if isinstance(disk_runs, list):
            found_disk = next((r.copy() for r in disk_runs if r.get("id") == run_id), None)
            if found_disk:
                _memory_runs[:] = [r for r in _memory_runs if r.get("id") != run_id]
                _memory_runs.insert(0, found_disk)
                return found_disk
        return None


def update_run(run_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
    col = _collection("runs")
    if col is not None:
        try:
            col.update_one({"id": run_id}, {"$set": updates})
        except Exception:
            pass

    with _lock:
        for r in _memory_runs:
            if r.get("id") == run_id:
                r.update(updates)
                _atomic_write_json("runs.json", _memory_runs)
                return r.copy()
        return None


# -------------------------------------------------------------
# Adaptive State Persistence
# -------------------------------------------------------------

def get_state() -> dict[str, Any]:
    col = _collection("state")
    if col is not None:
        try:
            doc = col.find_one({"_id": "adaptive"}, {"_id": 0})
            if doc:
                return doc
        except Exception:
            pass

    with _lock:
        return {
            **_memory_state,
            "completed_topics": dict(_memory_state.get("completed_topics", {})),
            "last_problem_ids": list(_memory_state.get("last_problem_ids", [])),
        }


def update_state(problem: dict[str, Any], status: str) -> None:
    if status not in ("generated", "validated", "accepted"):
        return
    state = get_state()
    state["last_problem_ids"] = ([problem["id"]] + state.get("last_problem_ids", []))[:20]
    for topic in problem.get("topics", []):
        state.setdefault("completed_topics", {})[topic] = state.get("completed_topics", {}).get(topic, 0) + 1

    col = _collection("state")
    if col is not None:
        try:
            col.replace_one({"_id": "adaptive"}, {"_id": "adaptive", **state}, upsert=True)
        except Exception:
            pass

    with _lock:
        _memory_state.update(state)
        _atomic_write_json("state.json", _memory_state)


# -------------------------------------------------------------
# GitHub Configuration & Sync History Persistence
# -------------------------------------------------------------

def get_github_config() -> dict[str, Any]:
    col = _collection("state")
    cfg = None
    if col is not None:
        try:
            doc = col.find_one({"_id": "github_config"}, {"_id": 0})
            if doc:
                cfg = doc
        except Exception:
            pass

    if cfg is None:
        with _lock:
            disk_cfg = _read_json_file("github_config.json", {})
            if isinstance(disk_cfg, dict) and disk_cfg:
                _memory_github_config.clear()
                _memory_github_config.update(disk_cfg)
                cfg = dict(disk_cfg)
            else:
                cfg = dict(_memory_github_config)

    # Check if user explicitly disconnected
    if cfg.get("disconnected"):
        return {
            "token": "",
            "repo": "",
            "branch": "main",
            "auto_sync": False,
            "user_login": "",
            "user_avatar": "",
            "user_name": "",
            "auth_type": None,
            "disconnected": True,
        }

    raw_token = cfg.get("token") or settings.github_token or ""
    # Transparently decrypt token if encrypted at rest
    decrypted_token = decrypt_secret(raw_token)
    stored_auth_type = cfg.get("auth_type")
    if not stored_auth_type and decrypted_token:
        stored_auth_type = "pat"

    merged = {
        "token": decrypted_token,
        "repo": cfg.get("repo") or settings.github_repo or "",
        "branch": cfg.get("branch") or settings.github_branch or "main",
        "auto_sync": cfg.get("auto_sync", True),
        "user_login": cfg.get("user_login", ""),
        "user_avatar": cfg.get("user_avatar", ""),
        "user_name": cfg.get("user_name", ""),
        "auth_type": stored_auth_type if decrypted_token else None,
        "disconnected": False,
        "reconnect_required": bool(cfg.get("reconnect_required", False)),
    }
    logger.debug(
        "event=oauth_credential_read_success auth_type=%s has_token=%s user=%s",
        merged["auth_type"],
        bool(decrypted_token),
        merged["user_login"],
    )
    return merged


def save_github_config(config: dict[str, Any]) -> dict[str, Any]:
    current = get_github_config()

    # Preserve existing credentials if new config doesn't supply them (e.g. repo/branch updates)
    for key in ("token", "auth_type", "user_login", "user_name", "user_avatar"):
        if key not in config and key in current and current[key]:
            config[key] = current[key]

    # If new valid credentials provided, clear reconnect_required unless explicitly specified
    if config.get("token") and config.get("token") != current.get("token") and "reconnect_required" not in config:
        config["reconnect_required"] = False

    current.update(config)
    current["disconnected"] = False

    # Encrypt token before persisting to disk or database
    to_persist = current.copy()
    if to_persist.get("token"):
        to_persist["token"] = encrypt_secret(to_persist["token"])

    col = _collection("state")
    if col is not None:
        try:
            col.replace_one({"_id": "github_config"}, {"_id": "github_config", **to_persist}, upsert=True)
        except Exception:
            pass

    with _lock:
        _memory_github_config.clear()
        _memory_github_config.update(to_persist)
        _atomic_write_json("github_config.json", _memory_github_config)

    logger.info(
        "event=oauth_credential_persisted auth_type=%s user=%s destination=disk_and_memory",
        to_persist.get("auth_type", "pat"),
        to_persist.get("user_login", ""),
    )
    return current


def clear_github_config() -> None:
    cleared = {
        "token": "",
        "repo": "",
        "branch": "main",
        "auto_sync": False,
        "user_login": "",
        "user_avatar": "",
        "user_name": "",
        "auth_type": None,
        "disconnected": True,
    }
    col = _collection("state")
    if col is not None:
        try:
            col.replace_one({"_id": "github_config"}, {"_id": "github_config", **cleared}, upsert=True)
        except Exception:
            pass

    with _lock:
        _memory_github_config.clear()
        _memory_github_config.update(cleared)
        _atomic_write_json("github_config.json", _memory_github_config)


def record_sync_event(event: dict[str, Any]) -> None:
    event.setdefault("timestamp", datetime.now(timezone.utc).isoformat())
    col = _collection("sync_history")
    if col is not None:
        try:
            col.insert_one(event.copy())
        except Exception:
            pass

    with _lock:
        _memory_sync_history.insert(0, event.copy())
        del _memory_sync_history[200:]
        _atomic_write_json("sync_history.json", _memory_sync_history)


def list_sync_history(limit: int = 20) -> list[dict[str, Any]]:
    col = _collection("sync_history")
    if col is not None:
        try:
            docs = list(col.find({}, {"_id": 0}).sort("timestamp", DESCENDING).limit(limit))
            if docs:
                return docs
        except Exception:
            pass

    with _lock:
        return [e.copy() for e in _memory_sync_history[:limit]]


# -------------------------------------------------------------
# LeetCode Configuration & Submission Persistence
# -------------------------------------------------------------

def get_leetcode_config() -> dict[str, Any]:
    col = _collection("state")
    cfg = None
    if col is not None:
        try:
            doc = col.find_one({"_id": "leetcode_config"}, {"_id": 0})
            if doc:
                cfg = doc
        except Exception:
            pass

    if cfg is None:
        with _lock:
            cfg = dict(_memory_leetcode_config)

    if cfg.get("disconnected"):
        return {
            "session": "",
            "csrftoken": "",
            "username": "",
            "user_slug": "",
            "is_premium": False,
            "last_verified_at": None,
            "session_valid": False,
            "auto_submit": False,
            "preferred_language": "python",
            "reconnect_required": False,
            "disconnected": True,
        }

    raw_session = cfg.get("session") or settings.leetcode_session or ""
    raw_csrf = cfg.get("csrftoken") or settings.leetcode_csrftoken or ""

    # Transparently decrypt session and csrf tokens if encrypted at rest
    decrypted_session = decrypt_secret(raw_session)
    decrypted_csrf = decrypt_secret(raw_csrf)

    merged = {
        "session": decrypted_session,
        "csrftoken": decrypted_csrf,
        "username": cfg.get("username", ""),
        "user_slug": cfg.get("user_slug", cfg.get("username", "")),
        "is_premium": cfg.get("is_premium", False),
        "last_verified_at": cfg.get("last_verified_at"),
        "session_valid": cfg.get("session_valid", True if decrypted_session else False),
        "auto_submit": cfg.get("auto_submit", False),  # Disabled by default
        "preferred_language": cfg.get("preferred_language") or settings.leetcode_preferred_language or "python",
        "reconnect_required": bool(cfg.get("reconnect_required", False)),
        "disconnected": False,
    }
    return merged


def save_leetcode_config(config: dict[str, Any]) -> dict[str, Any]:
    current = get_leetcode_config()

    # Clear reconnect_required when a new session is provided unless explicitly specified
    if config.get("session") and config.get("session") != current.get("session") and "reconnect_required" not in config:
        config["reconnect_required"] = False

    current.update(config)
    current["disconnected"] = False

    # Encrypt sensitive cookies and tokens before persisting
    to_persist = current.copy()
    if to_persist.get("session"):
        to_persist["session"] = encrypt_secret(to_persist["session"])
    if to_persist.get("csrftoken"):
        to_persist["csrftoken"] = encrypt_secret(to_persist["csrftoken"])

    col = _collection("state")
    if col is not None:
        try:
            col.replace_one({"_id": "leetcode_config"}, {"_id": "leetcode_config", **to_persist}, upsert=True)
        except Exception:
            pass

    with _lock:
        _memory_leetcode_config.clear()
        _memory_leetcode_config.update(to_persist)
        _atomic_write_json("leetcode_config.json", _memory_leetcode_config)

    return current


def clear_leetcode_config() -> None:
    cleared = {
        "session": "",
        "csrftoken": "",
        "username": "",
        "user_slug": "",
        "is_premium": False,
        "last_verified_at": None,
        "session_valid": False,
        "auto_submit": False,
        "preferred_language": "python",
        "disconnected": True,
    }
    col = _collection("state")
    if col is not None:
        try:
            col.replace_one({"_id": "leetcode_config"}, {"_id": "leetcode_config", **cleared}, upsert=True)
        except Exception:
            pass

    with _lock:
        _memory_leetcode_config.clear()
        _memory_leetcode_config.update(cleared)
        _atomic_write_json("leetcode_config.json", _memory_leetcode_config)


def record_submission(sub: dict[str, Any]) -> dict[str, Any]:
    sub.setdefault("timestamp", datetime.now(timezone.utc).isoformat())
    col = _collection("submissions")
    if col is not None:
        try:
            col.insert_one(sub.copy())
        except Exception:
            pass

    with _lock:
        _memory_submissions[:] = [s for s in _memory_submissions if s.get("id") != sub.get("id")]
        _memory_submissions.insert(0, sub.copy())
        del _memory_submissions[500:]
        _atomic_write_json("submissions.json", _memory_submissions)
    return sub


def update_submission(sub_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
    col = _collection("submissions")
    if col is not None:
        try:
            col.update_one({"id": sub_id}, {"$set": updates})
        except Exception:
            pass

    with _lock:
        for s in _memory_submissions:
            if s.get("id") == sub_id:
                s.update(updates)
                _atomic_write_json("submissions.json", _memory_submissions)
                return s.copy()
        return None


def get_submission(sub_id: str) -> dict[str, Any] | None:
    col = _collection("submissions")
    if col is not None:
        try:
            doc = col.find_one({"id": sub_id}, {"_id": 0})
            if doc:
                return doc
        except Exception:
            pass

    with _lock:
        return next((s.copy() for s in _memory_submissions if s.get("id") == sub_id), None)


def list_submissions(limit: int = 20) -> list[dict[str, Any]]:
    col = _collection("submissions")
    if col is not None:
        try:
            docs = list(col.find({}, {"_id": 0}).sort("timestamp", DESCENDING).limit(limit))
            if docs:
                return docs
        except Exception:
            pass

    with _lock:
        return [s.copy() for s in _memory_submissions[:limit]]


# -------------------------------------------------------------
# User Practice Preferences Persistence
# -------------------------------------------------------------

def get_user_preferences() -> dict[str, Any]:
    col = _collection("state")
    pref = None
    if col is not None:
        try:
            doc = col.find_one({"_id": "user_preferences"}, {"_id": 0})
            if doc:
                pref = doc
        except Exception:
            pass

    if pref is None:
        with _lock:
            pref = dict(_memory_preferences)

    from .adaptive_selector import DEFAULT_PREFERENCES
    merged = {**DEFAULT_PREFERENCES, **pref}
    return merged


def save_user_preferences(prefs: dict[str, Any]) -> dict[str, Any]:
    current = get_user_preferences()
    current.update(prefs)

    col = _collection("state")
    if col is not None:
        try:
            col.replace_one({"_id": "user_preferences"}, {"_id": "user_preferences", **current}, upsert=True)
        except Exception:
            pass

    with _lock:
        _memory_preferences.clear()
        _memory_preferences.update(current)
        _atomic_write_json("preferences.json", _memory_preferences)

    return current


def clear_user_preferences() -> None:
    from .adaptive_selector import DEFAULT_PREFERENCES
    col = _collection("state")
    if col is not None:
        try:
            col.replace_one({"_id": "user_preferences"}, {"_id": "user_preferences", **DEFAULT_PREFERENCES}, upsert=True)
        except Exception:
            pass

    with _lock:
        _memory_preferences.clear()
        _memory_preferences.update(DEFAULT_PREFERENCES)
        _atomic_write_json("preferences.json", _memory_preferences)


# -------------------------------------------------------------
# Stage 12: Autonomous Daily Scheduler State Persistence
# -------------------------------------------------------------

DEFAULT_SCHEDULER_STATE: dict[str, Any] = {
    "enabled": True,
    "paused": False,
    "timezone": "Asia/Kolkata",
    "hour": 9,
    "minute": 0,
    "catchup_policy": "run_immediately",  # "run_immediately" or "skip_and_notify"
    "last_run_at": None,
    "last_run_id": None,
    "last_run_status": None,
    "next_run_at": None,
    "missed_runs": [],
}


def get_scheduler_state() -> dict[str, Any]:
    col = _collection("state")
    saved = None
    if col is not None:
        try:
            doc = col.find_one({"_id": "scheduler_state"}, {"_id": 0})
            if doc and isinstance(doc, dict):
                saved = doc
        except Exception:
            pass

    if saved is None:
        with _lock:
            saved = dict(_memory_scheduler_state) if isinstance(_memory_scheduler_state, dict) else {}

    if not isinstance(saved, dict):
        saved = {}

    merged = {**DEFAULT_SCHEDULER_STATE, **saved}
    # Sync with settings defaults if not explicitly set
    if "timezone" not in saved or not isinstance(merged.get("timezone"), str):
        merged["timezone"] = settings.scheduler_timezone
    if "hour" not in saved or not isinstance(merged.get("hour"), int):
        try:
            merged["hour"] = int(merged.get("hour", settings.scheduler_hour))
        except Exception:
            merged["hour"] = settings.scheduler_hour
    if "minute" not in saved or not isinstance(merged.get("minute"), int):
        try:
            merged["minute"] = int(merged.get("minute", settings.scheduler_minute))
        except Exception:
            merged["minute"] = settings.scheduler_minute
    if "enabled" not in saved:
        merged["enabled"] = settings.scheduler_enabled
    if not isinstance(merged.get("missed_runs"), list):
        merged["missed_runs"] = []

    return merged


def save_scheduler_state(updates: dict[str, Any]) -> dict[str, Any]:
    current = get_scheduler_state()
    current.update(updates)

    col = _collection("state")
    if col is not None:
        try:
            col.replace_one({"_id": "scheduler_state"}, {"_id": "scheduler_state", **current}, upsert=True)
        except Exception:
            pass

    with _lock:
        _memory_scheduler_state.clear()
        _memory_scheduler_state.update(current)
        _atomic_write_json("scheduler_state.json", _memory_scheduler_state)

    return current


def record_missed_run(missed_info: dict[str, Any]) -> None:
    current = get_scheduler_state()
    missed_list = list(current.get("missed_runs", []))
    missed_list.insert(0, missed_info)
    del missed_list[50:]  # Keep latest 50 missed run records
    save_scheduler_state({"missed_runs": missed_list})


def cleanup_zombie_runs() -> list[str]:
    """Find and recover runs that were left incomplete due to a server restart/crash."""
    cleaned_ids: list[str] = []
    with _lock:
        dirty = False
        for r in _memory_runs:
            status = r.get("status", "")
            if status in ("started", "running", "generating", "validating", "repairing"):
                r["status"] = "failed"
                r["error"] = "Run interrupted by server restart/crash"
                if r.get("validation_status") in ("in_progress", "pending", "started"):
                    r["validation_status"] = "failed"
                if r.get("generation_status") in ("in_progress", "pending", "started"):
                    r["generation_status"] = "failed"
                cleaned_ids.append(r["id"])
                dirty = True
        if dirty:
            _atomic_write_json("runs.json", _memory_runs)

    col = _collection("runs")
    if col is not None and cleaned_ids:
        try:
            col.update_many(
                {"id": {"$in": cleaned_ids}},
                {
                    "$set": {
                        "status": "failed",
                        "validation_status": "failed",
                        "error": "Run interrupted by server restart/crash",
                    }
                }
            )
        except Exception:
            pass

    # Clean up any lingering durable pipeline execution lock on server restart
    release_pipeline_lock(force=True)

    return cleaned_ids


# -------------------------------------------------------------
# Durable Pipeline Concurrency Lock
# -------------------------------------------------------------

_PIPELINE_LOCK_FILE = "pipeline_lock.json"
_DEFAULT_LOCK_TTL = 600  # 10 minutes max execution time before stale lock recovery


def get_pipeline_lock_info() -> dict[str, Any]:
    """Retrieve current durable pipeline lock status."""
    col = _collection("state")
    saved = None
    if col is not None:
        try:
            doc = col.find_one({"_id": "pipeline_lock"}, {"_id": 0})
            if doc and isinstance(doc, dict):
                saved = doc
        except Exception:
            pass

    if saved is None:
        with _lock:
            saved = _read_json_file(_PIPELINE_LOCK_FILE, {})

    if not isinstance(saved, dict):
        saved = {}

    return {
        "locked": bool(saved.get("locked", False)),
        "owner_id": saved.get("owner_id"),
        "acquired_at": saved.get("acquired_at"),
        "ttl_seconds": saved.get("ttl_seconds", _DEFAULT_LOCK_TTL),
        "expires_at": saved.get("expires_at"),
    }


def get_active_run() -> dict[str, Any] | None:
    """Find the currently active/running agent execution, if any."""
    with _lock:
        for r in _memory_runs:
            if isinstance(r, dict) and r.get("status") in ("started", "running", "generating", "validating", "repairing"):
                return r.copy()
        # Fallback to persistent disk file
        disk_runs = _read_json_file("runs.json", [])
        if isinstance(disk_runs, list):
            for r in disk_runs:
                if isinstance(r, dict) and r.get("status") in ("started", "running", "generating", "validating", "repairing"):
                    return r.copy()
    return None


def is_pipeline_locked() -> bool:
    """Check if an active, non-expired pipeline lock is currently held."""
    info = get_pipeline_lock_info()
    if not info["locked"]:
        return False
    now = time.time()
    expires_at = info.get("expires_at")
    if expires_at and now > float(expires_at):
        logger.warning(f"Pipeline lock for owner '{info.get('owner_id')}' expired at {expires_at}. Stale lock recovered.")
        release_pipeline_lock(force=True)
        return False

    # Check for orphan lock: marked locked, but no active running execution in memory and lock acquired > 15s ago
    acquired_at = info.get("acquired_at")
    if acquired_at:
        try:
            dt = datetime.fromisoformat(acquired_at.replace("Z", "+00:00"))
            age = (datetime.now(timezone.utc) - dt).total_seconds()
            if age > 15.0:
                active_run = get_active_run()
                if active_run is None:
                    logger.warning(
                        f"Orphan pipeline lock detected (owner '{info.get('owner_id')}', age {age:.1f}s) "
                        f"with no active running execution. Auto-recovering lock."
                    )
                    release_pipeline_lock(force=True)
                    return False
        except Exception:
            pass

    return True


def get_pipeline_status() -> dict[str, Any]:
    """Retrieve comprehensive lock and active execution status."""
    locked = is_pipeline_locked()
    lock_info = get_pipeline_lock_info()
    active = get_active_run() if locked else None
    return {
        "locked": locked,
        "is_busy": locked or (active is not None),
        "lock": lock_info,
        "active_run": active,
    }


def acquire_pipeline_lock(owner_id: str, ttl_seconds: int = _DEFAULT_LOCK_TTL) -> bool:
    """Atomically acquire durable pipeline execution lock.
    
    Returns True if successfully acquired; False if already held by another active run.
    """
    now = time.time()
    now_iso = datetime.now(timezone.utc).isoformat()
    expires_at = now + ttl_seconds

    with _lock:
        current = _read_json_file(_PIPELINE_LOCK_FILE, {})
        if isinstance(current, dict) and current.get("locked"):
            lock_exp = current.get("expires_at", 0)
            if now <= lock_exp and current.get("owner_id") != owner_id:
                # Active lock held by another owner
                return False

        # Acquire lock
        lock_data = {
            "locked": True,
            "owner_id": owner_id,
            "acquired_at": now_iso,
            "ttl_seconds": ttl_seconds,
            "expires_at": expires_at,
        }
        _atomic_write_json(_PIPELINE_LOCK_FILE, lock_data)

    col = _collection("state")
    if col is not None:
        try:
            col.replace_one(
                {"_id": "pipeline_lock"},
                {"_id": "pipeline_lock", **lock_data},
                upsert=True,
            )
        except Exception:
            pass

    logger.info(f"Durable pipeline lock acquired by '{owner_id}' (TTL: {ttl_seconds}s).")
    return True


def release_pipeline_lock(owner_id: str | None = None, force: bool = False) -> bool:
    """Release durable pipeline execution lock if owned or forced."""
    released = False
    with _lock:
        current = _read_json_file(_PIPELINE_LOCK_FILE, {})
        if isinstance(current, dict) and current.get("locked"):
            if force or owner_id is None or current.get("owner_id") == owner_id:
                lock_data = {
                    "locked": False,
                    "owner_id": None,
                    "released_at": datetime.now(timezone.utc).isoformat(),
                }
                _atomic_write_json(_PIPELINE_LOCK_FILE, lock_data)
                released = True
        elif force:
            lock_data = {
                "locked": False,
                "owner_id": None,
                "released_at": datetime.now(timezone.utc).isoformat(),
            }
            _atomic_write_json(_PIPELINE_LOCK_FILE, lock_data)
            released = True

    if released:
        col = _collection("state")
        if col is not None:
            try:
                col.replace_one(
                    {"_id": "pipeline_lock"},
                    {"_id": "pipeline_lock", "locked": False, "owner_id": None},
                    upsert=True,
                )
            except Exception:
                pass
        logger.info(f"Durable pipeline lock released (owner: {owner_id}, force: {force}).")

    return released


# -------------------------------------------------------------
# Durable Background Job Queue Persistence (Stage 13A.2)
# -------------------------------------------------------------

def enqueue_job(
    run_id: str,
    integration_type: str,
    payload: dict[str, Any] | None = None,
    idempotency_key: str | None = None,
) -> dict[str, Any]:
    """Enqueue a durable background job with idempotency deduplication."""
    key = idempotency_key or f"{run_id}:{integration_type}"
    now_iso = datetime.now(timezone.utc).isoformat()
    force_flag = bool((payload or {}).get("force", False))

    with _lock:
        # Check for existing job with same idempotency key
        for existing in _memory_jobs:
            if existing.get("idempotency_key") == key:
                status = existing.get("status")
                # Deduplication 1: If job is already queued or actively running, return it
                if status in ("queued", "running"):
                    logger.info(f"Duplicate job prevented: '{key}' is already {status} (job_id={existing.get('id')})")
                    return existing.copy()
                # Deduplication 2: If job already succeeded and not forced, return it
                if status == "succeeded" and not force_flag:
                    logger.info(f"Idempotent job return: '{key}' has already succeeded (job_id={existing.get('id')})")
                    return existing.copy()

        # Create new job record
        job_id = f"job-{run_id}-{integration_type}-{int(time.time() * 1000)}-{uuid.uuid4().hex[:6]}"
        job = {
            "id": job_id,
            "run_id": run_id,
            "integration_type": integration_type,
            "status": "queued",
            "idempotency_key": key,
            "payload": payload or {},
            "attempts": 0,
            "max_attempts": 3,
            "created_at": now_iso,
            "updated_at": now_iso,
            "started_at": None,
            "completed_at": None,
            "next_retry_at": None,
            "error": None,
            "result": None,
        }

        # Remove older non-active instances of same idempotency key to keep queue tidy
        _memory_jobs[:] = [j for j in _memory_jobs if j.get("idempotency_key") != key or j.get("status") in ("queued", "running")]
        _memory_jobs.insert(0, job)
        del _memory_jobs[1000:]
        _atomic_write_json("jobs.json", _memory_jobs)

    col = _collection("jobs")
    if col is not None:
        try:
            col.replace_one({"id": job["id"]}, {"_id": job["id"], **job}, upsert=True)
        except Exception:
            pass

    logger.info(f"Enqueued durable background job {job['id']} for run {run_id} ({integration_type})")
    return job.copy()


def get_job(job_id: str) -> dict[str, Any] | None:
    """Retrieve job by unique ID."""
    with _lock:
        for j in _memory_jobs:
            if j.get("id") == job_id:
                return j.copy()

    col = _collection("jobs")
    if col is not None:
        try:
            doc = col.find_one({"id": job_id})
            if doc:
                doc.pop("_id", None)
                return doc
        except Exception:
            pass
    return None


def get_jobs_for_run(run_id: str) -> list[dict[str, Any]]:
    """Retrieve all jobs associated with a specific run ID."""
    with _lock:
        return [j.copy() for j in _memory_jobs if j.get("run_id") == run_id]


def get_pending_jobs() -> list[dict[str, Any]]:
    """Retrieve all jobs that are queued or ready for retry."""
    now_iso = datetime.now(timezone.utc).isoformat()
    with _lock:
        pending = []
        for j in _memory_jobs:
            status = j.get("status")
            if status == "queued":
                pending.append(j.copy())
            elif status == "retry_wait":
                next_retry = j.get("next_retry_at")
                if not next_retry or next_retry <= now_iso:
                    pending.append(j.copy())
        # Oldest first for FIFO processing
        pending.sort(key=lambda x: x.get("created_at", ""))
        return pending


def update_job(job_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
    """Update fields on a job and persist atomically."""
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    updated_job = None
    with _lock:
        for j in _memory_jobs:
            if j.get("id") == job_id:
                j.update(updates)
                updated_job = j.copy()
                break
        if updated_job:
            _atomic_write_json("jobs.json", _memory_jobs)

    if updated_job:
        col = _collection("jobs")
        if col is not None:
            try:
                col.update_one({"id": job_id}, {"$set": updates})
            except Exception:
                pass
    return updated_job


def recover_interrupted_jobs() -> int:
    """Recover jobs that were left in 'running' state when backend process terminated."""
    now_iso = datetime.now(timezone.utc).isoformat()
    recovered_count = 0
    with _lock:
        for j in _memory_jobs:
            if j.get("status") == "running":
                itype = j.get("integration_type")
                if itype == "github_sync":
                    # Safe to retry GitHub export because commits compare remote SHAs
                    j["status"] = "queued"
                    j["error"] = "Job interrupted by backend restart; safely re-queued."
                else:
                    # LeetCode submissions could have gone through right before crash;
                    # mark outcome_unknown to force reconciliation before any retry
                    j["status"] = "outcome_unknown"
                    j["error"] = "Job interrupted by backend restart during submission; platform reconciliation required."
                j["updated_at"] = now_iso
                recovered_count += 1
        if recovered_count > 0:
            _atomic_write_json("jobs.json", _memory_jobs)

    if recovered_count > 0:
        logger.warning(f"Crash recovery: recovered {recovered_count} interrupted background jobs on restart.")
    return recovered_count


def list_jobs(limit: int = 50) -> list[dict[str, Any]]:
    """List recent jobs."""
    with _lock:
        return [j.copy() for j in _memory_jobs[:limit]]

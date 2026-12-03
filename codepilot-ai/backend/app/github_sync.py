"""GitHub synchronization facade preserving Stage 1 & 2 interfaces while utilizing Stage 3 service."""
from __future__ import annotations

from typing import Any
from .github_service import sync_run_to_github
from .store import save_run, get_run


async def export_run(run: dict[str, Any]) -> dict[str, Any]:
    """Export a run to GitHub using the Stage 3 sync engine."""
    run_id = run.get("id")
    if not run_id:
        return {"status": "skipped", "reason": "No run ID provided"}

    # Ensure run is persisted in store before syncing so sync_run_to_github can find it
    if not get_run(run_id):
        save_run(run)

    return await sync_run_to_github(run_id)

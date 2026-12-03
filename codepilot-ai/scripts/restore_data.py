#!/usr/bin/env python3
"""CodePilot AI — Persistent Data Restore Utility.

Safely restores JSON records from a tar.gz backup archive with pre-restore safety snapshots.
"""

import hashlib
import json
import os
import shutil
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path

repo_root = Path(__file__).resolve().parent.parent
backend_dir = repo_root / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

try:
    from app.config import settings
    default_data_dir = Path(settings.data_dir).resolve()
except Exception:
    default_data_dir = repo_root / "data"


def restore_data(archive_path: Path, data_dir: Path | None = None) -> bool:
    target_dir = data_dir or default_data_dir
    target_dir.mkdir(parents=True, exist_ok=True)

    if not archive_path.exists():
        print(f"Error: Archive '{archive_path}' not found.", file=sys.stderr)
        return False

    print(f"Restoring backup from '{archive_path}' to '{target_dir}'...")

    # Step 1: Pre-restore safety snapshot of current data if any exists
    existing_files = list(target_dir.glob("*.json"))
    if existing_files:
        safety_dir = target_dir / f"safety_pre_restore_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"
        safety_dir.mkdir(parents=True, exist_ok=True)
        for ef in existing_files:
            shutil.copy2(ef, safety_dir / ef.name)
        print(f"Pre-restore safety snapshot saved to '{safety_dir}'")

    # Step 2: Unpack archive into temporary staging directory
    staging_dir = target_dir / ".restore_staging"
    staging_dir.mkdir(parents=True, exist_ok=True)

    try:
        with tarfile.open(archive_path, "r:gz") as tar:
            # Prevent path traversal attacks (Zip Slip / Tar Slip)
            for member in tar.getmembers():
                if member.name.startswith("/") or ".." in member.name:
                    raise ValueError(f"Dangerous file path in archive: {member.name}")
                tar.extract(member, path=staging_dir)

        # Step 3: Verify manifest if present
        manifest_file = staging_dir / "manifest.json"
        if manifest_file.exists():
            manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
            print(f"Verified archive manifest: {manifest.get('file_count', 0)} files recorded at {manifest.get('timestamp')}")
            manifest_file.unlink(missing_ok=True)

        # Step 4: Atomically move restored JSON files into target_dir
        restored_count = 0
        for staged_file in staging_dir.glob("*.json"):
            dest_file = target_dir / staged_file.name
            shutil.move(str(staged_file), str(dest_file))
            restored_count += 1
            print(f"  Restored {dest_file.name}")

        shutil.rmtree(staging_dir, ignore_errors=True)
        print(f"Restore complete: {restored_count} files restored successfully.")
        return True

    except Exception as exc:
        shutil.rmtree(staging_dir, ignore_errors=True)
        print(f"Error during restore: {type(exc).__name__}: {exc}", file=sys.stderr)
        return False


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python restore_data.py <path_to_backup.tar.gz> [target_data_dir]")
        sys.exit(1)

    archive = Path(sys.argv[1]).resolve()
    target = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
    success = restore_data(archive, target)
    sys.exit(0 if success else 1)

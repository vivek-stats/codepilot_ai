#!/usr/bin/env python3
"""CodePilot AI — Persistent Data Backup Utility.

Safely archives all persistent JSON records, preferences, rationales, and histories
into a timestamped, checksummed tar.gz archive.
"""

import hashlib
import json
import os
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path

# Add backend directory to sys.path to load settings
repo_root = Path(__file__).resolve().parent.parent
backend_dir = repo_root / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

try:
    from app.config import settings
    default_data_dir = Path(settings.data_dir).resolve()
except Exception:
    default_data_dir = repo_root / "data"


def backup_data(data_dir: Path | None = None, output_dir: Path | None = None) -> Path:
    data_path = data_dir or default_data_dir
    backups_path = output_dir or (repo_root / "backups")
    backups_path.mkdir(parents=True, exist_ok=True)

    if not data_path.exists():
        print(f"Warning: Data directory '{data_path}' does not exist. Creating empty directory.")
        data_path.mkdir(parents=True, exist_ok=True)

    now_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%SZ")
    archive_name = f"codepilot_backup_{now_str}.tar.gz"
    archive_path = backups_path / archive_name

    json_files = list(data_path.glob("*.json"))
    print(f"Backing up {len(json_files)} persistent files from {data_path} to {archive_path}...")

    # Create metadata manifest
    manifest = {
        "timestamp": now_str,
        "format_version": "1.0",
        "file_count": len(json_files),
        "files": {},
    }

    for jf in json_files:
        content = jf.read_bytes()
        sha = hashlib.sha256(content).hexdigest()
        manifest["files"][jf.name] = {
            "size_bytes": len(content),
            "sha256": sha,
        }

    manifest_file = backups_path / f".manifest_{now_str}.json"
    manifest_file.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    with tarfile.open(archive_path, "w:gz") as tar:
        for jf in json_files:
            tar.add(jf, arcname=jf.name)
        tar.add(manifest_file, arcname="manifest.json")

    manifest_file.unlink(missing_ok=True)

    archive_sha = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    print(f"Backup created successfully: {archive_path} ({archive_path.stat().st_size} bytes)")
    print(f"Archive SHA-256: {archive_sha}")
    return archive_path


if __name__ == "__main__":
    target_data = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    target_out = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    backup_data(target_data, target_out)

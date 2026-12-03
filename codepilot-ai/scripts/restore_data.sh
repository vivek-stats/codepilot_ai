#!/usr/bin/env bash
# ==============================================================================
# CodePilot AI — Linux VPS Restore Script
# ==============================================================================
set -euo pipefail

if [ $# -lt 1 ]; then
    echo "Usage: ./scripts/restore_data.sh <path_to_backup.tar.gz>"
    exit 1
fi

ARCHIVE_PATH="$1"
DATA_VOLUME="codepilot_app_data"

if [ ! -f "${ARCHIVE_PATH}" ]; then
    echo "Error: Backup archive file not found: ${ARCHIVE_PATH}"
    exit 1
fi

ARCHIVE_DIR=$(dirname "$(realpath "${ARCHIVE_PATH}")")
ARCHIVE_FILE=$(basename "${ARCHIVE_PATH}")

echo "WARNING: Restoring backup will overwrite existing files in volume '${DATA_VOLUME}'."
read -p "Are you sure you want to proceed? (y/N): " -r CONFIRM
if [[ ! "${CONFIRM}" =~ ^[Yy]$ ]]; then
    echo "Restore cancelled."
    exit 0
fi

echo "Restoring ${ARCHIVE_FILE} into ${DATA_VOLUME}..."
docker run --rm \
    -v "${DATA_VOLUME}:/data" \
    -v "${ARCHIVE_DIR}:/backup:ro" \
    alpine:3.20 \
    sh -c "rm -rf /data/* && tar -xzf /backup/${ARCHIVE_FILE} -C /data"

echo "Restore completed successfully."

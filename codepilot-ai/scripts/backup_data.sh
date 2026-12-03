#!/usr/bin/env bash
# ==============================================================================
# CodePilot AI — Linux VPS Backup Script
# ==============================================================================
set -euo pipefail

DATA_VOLUME="codepilot_app_data"
BACKUP_DIR="./backups"
TIMESTAMP=$(date -u +"%Y%m%d_%H%M%SZ")
BACKUP_FILE="${BACKUP_DIR}/codepilot_backup_${TIMESTAMP}.tar.gz"

mkdir -p "${BACKUP_DIR}"

echo "Creating persistent volume backup for '${DATA_VOLUME}'..."

# Use a temporary alpine container to archive the Docker volume
docker run --rm \
    -v "${DATA_VOLUME}:/data:ro" \
    -v "$(pwd)/${BACKUP_DIR}:/backup" \
    alpine:3.20 \
    sh -c "tar -czf /backup/$(basename ${BACKUP_FILE}) -C /data ."

echo "Backup created successfully: ${BACKUP_FILE}"
ls -lh "${BACKUP_FILE}"

#!/usr/bin/env bash
# Non-destructive compressed PostgreSQL backup with automatic local retention pruning.
set -euo pipefail

if [ -z "${DATABASE_URL:-}" ]; then
  echo "ERROR: DATABASE_URL must be set." >&2
  exit 1
fi

BACKUP_DIR="${BACKUP_DIR:-./backups/postgres}"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-14}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_FILE="${BACKUP_DIR}/smart_crop_health_${TIMESTAMP}.dump"

mkdir -p "${BACKUP_DIR}"
pg_dump "${DATABASE_URL}" --format=custom --compress=9 --no-owner --no-acl --file="${OUT_FILE}"

# Prune backups older than retention window
find "${BACKUP_DIR}" -type f -name "*.dump" -mtime "+${RETENTION_DAYS}" -delete

echo "PostgreSQL backup written to ${OUT_FILE}"

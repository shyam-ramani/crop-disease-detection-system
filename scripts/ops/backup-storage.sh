#!/usr/bin/env bash
# Non-destructive archive of uploaded crop images stored locally.
# For S3/R2 buckets, enable bucket versioning and cross-region lifecycle replication.
set -euo pipefail

UPLOAD_DIR="${UPLOAD_DIR:-./backend/uploads}"
BACKUP_DIR="${STORAGE_BACKUP_DIR:-./backups/storage}"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-14}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_FILE="${BACKUP_DIR}/uploads_${TIMESTAMP}.tar.gz"

mkdir -p "${BACKUP_DIR}"

if [ ! -d "${UPLOAD_DIR}" ]; then
  echo "Upload directory '${UPLOAD_DIR}' does not exist; nothing to archive."
  exit 0
fi

tar -czf "${OUT_FILE}" -C "${UPLOAD_DIR}" .
find "${BACKUP_DIR}" -type f -name "*.tar.gz" -mtime "+${RETENTION_DAYS}" -delete

echo "Storage backup written to ${OUT_FILE}"

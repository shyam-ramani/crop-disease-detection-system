#!/usr/bin/env bash
# Verifies a PostgreSQL backup dump by restoring ONLY into an isolated scratch database.
# Refuses to run if VERIFY_DATABASE_URL points at the primary 'smart_crop_health' database.
set -euo pipefail

DUMP_FILE="${1:-}"
if [ -z "${DUMP_FILE}" ] || [ ! -f "${DUMP_FILE}" ]; then
  echo "Usage: VERIFY_DATABASE_URL=postgresql://... $0 <path-to-dump-file>" >&2
  exit 1
fi

if [ -z "${VERIFY_DATABASE_URL:-}" ]; then
  echo "ERROR: VERIFY_DATABASE_URL must point to an isolated verification database." >&2
  exit 1
fi

if echo "${VERIFY_DATABASE_URL}" | grep -qE '/smart_crop_health(\?|$)'; then
  echo "SAFETY STOP: Refusing restore verification against primary 'smart_crop_health' DB." >&2
  exit 1
fi

pg_restore --clean --if-exists --no-owner --no-acl --dbname="${VERIFY_DATABASE_URL}" "${DUMP_FILE}"
psql "${VERIFY_DATABASE_URL}" -c "SELECT count(*) AS users FROM users; SELECT count(*) AS farms FROM farms; SELECT count(*) AS predictions FROM predictions; SELECT count(*) AS iot_devices FROM iot_devices;"

echo "Isolated restore verification succeeded for ${DUMP_FILE}"

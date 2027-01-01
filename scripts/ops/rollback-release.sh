#!/usr/bin/env bash
# Rolls back application containers to the previous release git ref without resetting PostgreSQL.
set -euo pipefail

TARGET_REF="${1:-HEAD~1}"
ENV_FILE="${2:-./deploy/.env.production}"

if [ ! -f "${ENV_FILE}" ]; then
  echo "ERROR: Environment file '${ENV_FILE}' not found." >&2
  exit 1
fi

echo "Checking out target release ref '${TARGET_REF}'..."
git checkout --detach "${TARGET_REF}"

echo "Rebuilding and restarting application services without destroying persistent volumes..."
docker compose -f docker-compose.yml -f docker-compose.prod.yml --env-file "${ENV_FILE}" up -d --build backend frontend caddy

echo "Rollback completed. Verify health with ./scripts/ops/smoke-test.sh <BASE_URL>."

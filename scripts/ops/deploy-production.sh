#!/usr/bin/env bash
# Safe, non-destructive deployment workflow for staging or production Compose stacks.
set -euo pipefail

ENV_FILE="${1:-./deploy/.env.production}"

if [ ! -f "${ENV_FILE}" ]; then
  echo "ERROR: Environment file '${ENV_FILE}' not found. Copy from deploy/.env.production.example first." >&2
  exit 1
fi

if grep -q "REPLACE_WITH_" "${ENV_FILE}"; then
  echo "ERROR: '${ENV_FILE}' still contains placeholder secrets (REPLACE_WITH_*)." >&2
  exit 1
fi

echo "1/4 Validating Compose configuration..."
docker compose -f docker-compose.yml -f docker-compose.prod.yml --env-file "${ENV_FILE}" config -q

echo "2/4 Building updated service images..."
docker compose -f docker-compose.yml -f docker-compose.prod.yml --env-file "${ENV_FILE}" build

echo "3/4 Starting database & applying forward-only Prisma migrations..."
docker compose -f docker-compose.yml -f docker-compose.prod.yml --env-file "${ENV_FILE}" up -d postgres mosquitto ai-service
docker compose -f docker-compose.yml -f docker-compose.prod.yml --env-file "${ENV_FILE}" run --rm --no-deps backend npx prisma migrate deploy

echo "4/4 Starting backend, frontend, and HTTPS Caddy reverse proxy..."
docker compose -f docker-compose.yml -f docker-compose.prod.yml --env-file "${ENV_FILE}" up -d

echo "Deployment complete. Run ./scripts/ops/smoke-test.sh <BASE_URL> next."

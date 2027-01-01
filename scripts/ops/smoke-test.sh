#!/usr/bin/env bash
# Post-deployment read-only smoke verification (never modifies state).
set -euo pipefail

BASE_URL="${1:-http://127.0.0.1:8080}"
BASE_URL="${BASE_URL%/}"

echo "1/4 Checking backend liveness (${BASE_URL}/api/v1/health)..."
curl -fsS "${BASE_URL}/api/v1/health" | grep -q '"success":true'

echo "2/4 Checking backend readiness (${BASE_URL}/api/v1/health/ready)..."
curl -fsS "${BASE_URL}/api/v1/health/ready" | grep -q '"database":"connected"'

echo "3/4 Confirming private routes reject unauthenticated requests (401)..."
HTTP_CODE="$(curl -s -o /dev/null -w "%{http_code}" "${BASE_URL}/api/v1/devices")"
if [ "${HTTP_CODE}" != "401" ]; then
  echo "ERROR: Expected HTTP 401 on /api/v1/devices without JWT, got ${HTTP_CODE}" >&2
  exit 1
fi

echo "4/4 Confirming frontend SPA HTML loads (200)..."
curl -fsS "${BASE_URL}/" | grep -qi "Smart Crop Health"

echo "All post-deployment smoke checks PASSED for ${BASE_URL}"

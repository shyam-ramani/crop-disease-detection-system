# Smart Crop Health — Troubleshooting Guide

## 1. PostgreSQL Authentication Failed (`P1000`)
- Confirm PostgreSQL is running (`pg_isready` or `docker compose ps postgres`).
- Verify `DATABASE_URL` in `backend/.env` matches your PostgreSQL user/password/database.
- If your password contains special characters (`@`, `:`, `#`, `/`), URL-encode them (e.g., `@` -> `%40`).
- Apply pending migrations cleanly without resetting shared data:
  `npm run prisma:migrate:deploy`

## 2. Backend Won't Start in `NODE_ENV=production`
- Production enforces explicit 32+ character distinct `JWT_ACCESS_SECRET` and `JWT_REFRESH_SECRET`.
- If `STORAGE_PROVIDER=s3`, you must supply `S3_BUCKET`, `S3_ACCESS_KEY_ID`, and `S3_SECRET_ACCESS_KEY`.
- If `MQTT_ENABLED=true`, you must supply `MQTT_BROKER_URL`.

## 3. FastAPI AI Errors (`503` / `504` / `502 EXTERNAL_SERVICE_ERROR`)
- `503`: FastAPI unreachable or circuit breaker opened after repeated failures (`AI_CIRCUIT_BREAKER_THRESHOLD`). Check `GET http://localhost:8000/ready`.
- `502` on auth: Verify `AI_SERVICE_API_KEY` in `backend/.env` matches FastAPI's configured key.
- Local demo without ML weights: set `AI_PROVIDER=mock` in `backend/.env` (never in production).

## 4. MQTT Device Telemetry Not Appearing on Dashboard
- Check topic format matches `v1/farms/{farmId}/devices/{deviceKey}/telemetry`.
- Ensure `MQTT_ENABLED=true` in `backend/.env` and check `GET /api/v1/sensors/mqtt-status`.
- Check device `isActive=true` and sensor types (`TEMPERATURE`, `HUMIDITY`, etc.) are configured on the device.
- Check clock skew: timestamps further than `SENSOR_CLOCK_TOLERANCE_SECONDS` (`120s`) ahead of UTC are rejected.

## 5. Live Dashboard Shows "Sync Polling" Instead of "Live Stream"
- Through Nginx or Caddy proxies, ensure `proxy_buffering off` / `flush_interval -1` and `read_timeout 300s` are active on `/api/`.

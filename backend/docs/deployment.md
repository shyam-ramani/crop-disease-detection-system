# Smart Crop Health — Deployment & Operations Guide (Phase 1.12)

This guide covers containerized local deployment via Docker Compose, bare-metal production setup, database migrations, connecting Member 1's FastAPI inference service, and post-deploy verification.

---

## 1. Quick Start with Docker Compose (Full Stack)

Run PostgreSQL 16, Node.js/Express API (`backend/Dockerfile`), and Nginx + React SPA (`frontend/Dockerfile`) together from the repository root:

```bash
cp .env.example .env
# Edit .env and set strong POSTGRES_PASSWORD, JWT_ACCESS_SECRET, and JWT_REFRESH_SECRET (>= 32 chars)
docker compose up --build -d
```

Services started:

- **Frontend SPA + API reverse proxy:** `http://localhost:8080`
- **Backend API (direct):** `http://localhost:5000/api/v1/health`
- **PostgreSQL 16:** `localhost:5432` (persisted in Docker volume `postgres_data`)
- **Uploaded images:** persisted in Docker volume `backend_uploads` (`/app/uploads`)

Verify containers are healthy:

```bash
docker compose ps
curl -fsS http://localhost:8080/api/v1/health/ready
```

Optional initial demo data (non-production environments only):

```bash
docker compose exec -e NODE_ENV=development backend npm run prisma:seed
```

---

## 2. Connecting Member 1's FastAPI AI Service

By default, `.env.example` sets `AI_PROVIDER=mock` and `AI_FALLBACK_TO_MOCK=true` so the application operates cleanly even when ML weights or Python runtimes are offline.

To connect Member 1's live FastAPI service running on host port `8000`:

1. Start `ai-service` locally on port `8000`:
   ```bash
   cd ai-service
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
2. Update root `.env`:
   ```env
   AI_PROVIDER=fastapi
   AI_SERVICE_URL=http://host.docker.internal:8000
   AI_FALLBACK_TO_MOCK=true
   ```
3. Restart backend: `docker compose up -d backend`.

`FastApiAiClient` automatically routes `Cotton` and `Groundnut` predictions to `POST /predict/cotton` and `POST /predict/groundnut` on Member 1's service, while continuing to support generic `/predict` contracts.

---

## 3. Manual Production Deployment Checklist

When deploying `backend` and `frontend` to cloud VMs or PaaS hosts (Render, Railway, Fly.io, AWS ECS):

1. **Secrets & Environment:**
   - Set `NODE_ENV=production`
   - Generate unique random `JWT_ACCESS_SECRET` and `JWT_REFRESH_SECRET` (minimum 32 characters each)
   - Set `CLIENT_URL` strictly to your HTTPS frontend origin(s), never `*`
   - Set `AUTH_COOKIE_SECURE=true` behind HTTPS and `TRUST_PROXY=true` behind your reverse proxy/load balancer
   - Disable Swagger UI automatically (`NODE_ENV=production` hides `/api-docs`)
2. **Database Migrations:**
   - Run `npm run prisma:migrate:deploy` inside `backend/` before starting new replicas (never `prisma migrate reset` or `prisma db push` in production)
   - Never run `prisma db seed` in production (`NODE_ENV=production` enforces this guard)
3. **Storage:**
   - Use `STORAGE_PROVIDER=local` only with persistent attached volumes, or configure `S3StorageAdapter` (`STORAGE_PROVIDER=s3`) once cloud bucket credentials are provisioned
4. **Health Probes:**
   - Liveness probe: `GET /api/v1/health` (HTTP `200` regardless of DB state)
   - Readiness probe: `GET /api/v1/health/ready` (HTTP `200` when PostgreSQL responds; `503` otherwise)

---

## 4. Database Backup & Recovery

Back up PostgreSQL from Docker Compose:

```bash
docker compose exec -T postgres pg_dump -U postgres smart_crop_health > backup_$(date +%Y%m%d).sql
```

Restore to a target database:

```bash
cat backup_YYYYMMDD.sql | docker compose exec -T postgres psql -U postgres -d smart_crop_health
```

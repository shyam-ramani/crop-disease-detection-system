# Smart Crop Health — Backend

## 1. Backend Purpose

This is the Node.js + TypeScript application backend for **Smart Crop Health**, an agricultural technology platform supporting farmer accounts, multi-farm and crop management, crop image uploads, AI disease predictions (via Member 1's independent FastAPI inference service), and future IoT sensor monitoring.

The frontend communicates exclusively with this backend API—never directly with PostgreSQL or the Python AI service.

> **Current Stage:** Phase 1.1 (Production-Grade Backend Foundation). Domain schemas, authentication, and CRUD endpoints are intentionally deferred to Phases 1.2+.

---

## 2. Technology Stack

- **Runtime:** Node.js (LTS, v24.x verified)
- **Language:** TypeScript (`strict: true`, ES Modules with `NodeNext`)
- **Framework:** Express 5
- **Database & ORM:** PostgreSQL + Prisma 7 (`@prisma/client`, `@prisma/adapter-pg`, `pg`)
- **Validation:** Zod v4
- **Logging:** Pino + `pino-http` (+ `pino-pretty` in development)
- **Security:** Helmet, CORS allowlist, `express-rate-limit`, payload limits, request IDs
- **API Docs:** OpenAPI 3.0.3 + Swagger UI (`swagger-ui-express`)
- **Testing:** Vitest + Supertest
- **Code Quality:** ESLint (flat config) + Prettier + `tsx`

---

## 3. Prerequisites

- **Node.js:** Supported LTS version (v20+ / v24+ recommended) and `npm`
- **PostgreSQL:** PostgreSQL 15+ (optional to start the server in Phase 1.1; required for `/api/v1/health/ready` to report `200 OK`)

---

## 4. Installation Instructions

From the repository root (`crop-disease-detection-system`):

**macOS / Linux (zsh / bash):**

```bash
cd backend
npm install
```

**Windows (PowerShell):**

```powershell
Set-Location backend
npm install
```

---

## 5. Environment Setup

Copy `.env.example` to `.env` inside `backend/`:

**macOS / Linux:**

```bash
cp .env.example .env
```

**Windows (PowerShell):**

```powershell
Copy-Item .env.example .env
```

Key Phase 1.1 environment variables:

| Variable               | Default                 | Description                                           |
| ---------------------- | ----------------------- | ----------------------------------------------------- |
| `NODE_ENV`             | `development`           | `development`, `test`, or `production`                |
| `PORT`                 | `5000`                  | HTTP listening port                                   |
| `API_PREFIX`           | `/api/v1`               | Base prefix for versioned API routes                  |
| `LOG_LEVEL`            | `info`                  | Pino log level (`fatal` to `trace`, or `silent`)      |
| `DATABASE_URL`         | _(optional in 1.1)_     | PostgreSQL connection string                          |
| `CLIENT_URL`           | `http://localhost:5173` | Comma-separated allowed CORS origins (no `*` allowed) |
| `RATE_LIMIT_WINDOW_MS` | `900000`                | Rate limiter window in milliseconds                   |
| `RATE_LIMIT_MAX`       | `100`                   | Max API requests per window per IP                    |
| `TRUST_PROXY`          | `false`                 | Enable when running behind a reverse proxy            |

Future Phase variables (JWT secrets, `AI_SERVICE_URL`, storage, MQTT) are documented as comments in `.env.example` and are not required in Phase 1.1.

---

## 6. PostgreSQL Configuration

1. Ensure PostgreSQL is running locally or via Docker.
2. Create a database (for example, `smart_crop_health`).
3. Set `DATABASE_URL` in `backend/.env`:

```env
DATABASE_URL=postgresql://postgres:yourpassword@localhost:5432/smart_crop_health
```

> If `DATABASE_URL` is omitted or PostgreSQL is stopped during Phase 1.1, the backend still starts cleanly: `/api/v1/health` returns `200`, and `/api/v1/health/ready` returns `503` without leaking connection details.

---

## 7. Prisma Setup

Validate the Prisma schema, generate the Prisma Client, apply migrations, and seed demo data:

```bash
npm run prisma:validate
npm run prisma:generate
npm run prisma:migrate:deploy
npm run prisma:seed
```

To inspect the database in Prisma Studio (requires a valid `DATABASE_URL`):

```bash
npm run prisma:studio
```

---

## 8. Development Server Commands

Start the TypeScript development server with hot reload (`tsx watch`):

```bash
npm run dev
```

---

## 9. Build and Production Commands

Compile TypeScript to `dist/` and run the compiled JavaScript server:

```bash
npm run build
npm start
```

Typecheck, lint, and format checks:

```bash
npm run typecheck
npm run lint
npm run lint:fix
npm run format
npm run format:check
```

---

## 10. Testing Commands

Run the full automated suite once:

```bash
npm test
```

Run tests in watch mode:

```bash
npm run test:watch
```

Run tests with V8 coverage report:

```bash
npm run test:coverage
```

> Note: Phase 1.1 integration tests mock `checkDatabaseHealth` to verify both `200` and `503` readiness behavior without requiring a live production database.

---

## 11. API Documentation Location

When running in non-production environments (`NODE_ENV=development` or `test`):

- **Swagger UI:** `http://localhost:5000/api-docs`
- **OpenAPI JSON Spec:** `http://localhost:5000/api-docs.json`

Swagger UI is disabled by default when `NODE_ENV=production`.

---

## 12. Health Endpoint Examples

### Liveness (`GET /api/v1/health`)

**macOS / Linux:**

```bash
curl -s http://localhost:5000/api/v1/health
```

**Windows (PowerShell):**

```powershell
Invoke-RestMethod -Uri "http://localhost:5000/api/v1/health"
```

Example `200 OK` response:

```json
{
  "success": true,
  "message": "Service is healthy",
  "data": {
    "status": "healthy",
    "timestamp": "2026-12-14T08:00:00.000Z",
    "uptime": 12
  }
}
```

### Readiness (`GET /api/v1/health/ready`)

**200 OK (database reachable):**

```json
{
  "success": true,
  "message": "Service is ready",
  "data": {
    "status": "ready",
    "timestamp": "2026-12-14T08:00:00.000Z",
    "uptime": 15,
    "checks": {
      "database": "connected"
    }
  }
}
```

**503 Service Unavailable (database not configured or unreachable):**

```json
{
  "success": false,
  "message": "Service is not ready",
  "error": {
    "code": "DATABASE_UNAVAILABLE",
    "details": {
      "status": "not_ready",
      "timestamp": "2026-12-14T08:00:00.000Z",
      "uptime": 15,
      "checks": {
        "database": "unavailable"
      }
    }
  },
  "requestId": "c1f35a9c-9a51-4a2b-8f2a-1d3e9f9d8c11"
}
```

---

## 13. Troubleshooting

- **`Invalid environment configuration` on startup:** Check `backend/.env` against `backend/.env.example`. Ensure `CLIENT_URL` is a valid `http://` or `https://` origin (not `*`) and `API_PREFIX` starts with `/` with no trailing `/`.
- **`/api/v1/health/ready` returns 503:** Confirm PostgreSQL is running and `DATABASE_URL` in `backend/.env` points to an accessible database.
- **Prisma client errors after changing `prisma/schema.prisma`:** Re-run `npm run prisma:generate`.
- **Port already in use (`EADDRINUSE`):** Change `PORT` in `backend/.env` or stop the conflicting process.
- **Full-stack Docker setup & cloud deployment:** See [Deployment Guide](docs/deployment.md) and root `docker-compose.yml`.

# Smart Crop Health

AI-powered crop disease detection and smart agriculture monitoring platform built by a two-engineer team (**Member 1**: ML models, datasets, FastAPI AI & agricultural intelligence; **Member 2**: full-stack backend, React frontend, PostgreSQL/Prisma, security, S3/local storage, IoT MQTT telemetry, virtual simulator, alerting, CI/CD, and deployment infrastructure).

**Software Release Status:** Backend, Frontend, Virtual IoT Simulator, Docker Compose Stack, CI/CD, Monitoring, and Operations runbooks are implemented and verified in isolated test environments (Phases 1–18). Live staging verification against shared database/Mosquitto daemons and Member 1's trained PyTorch weights runs during team integration.

[Architecture](docs/architecture.md) · [Database Schema](docs/database-schema.md) · [API Contracts](docs/api-contracts.md) · [IoT & MQTT Design](docs/iot/01_SYSTEM_ARCHITECTURE.md) · [Production Deployment](docs/deployment/PRODUCTION_DEPLOYMENT.md) · [Backup & Recovery](docs/operations/BACKUP_AND_RECOVERY.md) · [ESP32 Hardware Guide](docs/ESP32_HARDWARE_READINESS.md) · [Troubleshooting](docs/TROUBLESHOOTING.md)

---

## Repository Structure

| Directory | Purpose |
| :--- | :--- |
| `backend/` | Node.js 24, Express 5, TypeScript, Prisma 7, PostgreSQL 16, Pino, MQTT ingestion worker, Vitest + Supertest |
| `frontend/` | React 19 + Vite lazy-loaded SPA (`en`/`hi`/`gu` localization, rural offline cache, IoT live charts & alert center) |
| `ai-service/` | Member 1 Python FastAPI service & environmental/disease inference + Dockerfile (`ai-service/Dockerfile`) |
| `ml/` | Member 1 dataset audits, training experiments, and evaluations |
| `iot/mosquitto/` | Eclipse Mosquitto local & production TLS/ACL configuration |
| `iot/simulator/` | Standalone Node.js MQTT Virtual Sensor Simulator (15 test scenarios, no direct DB access) |
| `deploy/` | Caddy HTTPS reverse proxy config & staging/production environment templates |
| `scripts/ops/` | PostgreSQL/storage backup, isolated restore verification, deploy, rollback, and smoke-test scripts |
| `docs/` | Architecture, API/MQTT contracts, AI audits, deployment, recovery, and ESP32 readiness docs |

---

## Quick Start with Docker Compose

Run the full containerized stack (`postgres`, `mosquitto`, `ai-service`, `backend`, `frontend`, and optional `iot-simulator` profile):

```bash
cp .env.example .env
# Update POSTGRES_PASSWORD, JWT_ACCESS_SECRET, and JWT_REFRESH_SECRET (>= 32 chars)
docker compose --profile simulator up --build -d
```

- **Web App + API Proxy:** `http://localhost:8080`
- **Backend API Direct:** `http://localhost:5000/api/v1/health`
- **Mosquitto MQTT (Dev):** `localhost:1883`
- **FastAPI AI Service:** `http://localhost:8000/health`

Run read-only smoke verification against a running stack:

```bash
./scripts/ops/smoke-test.sh http://127.0.0.1:8080
```

---

## Local Development Setup (Without Docker Compose)

### 1. Backend API
```bash
cd backend
cp .env.example .env
# Configure DATABASE_URL for local PostgreSQL 16
npm ci
npm run prisma:validate
npm run prisma:generate
npm run prisma:migrate:deploy
npm run dev
```

### 2. Frontend Web App
```bash
cd frontend
npm ci
npm run dev
```

### 3. Virtual IoT Sensor Simulator
```bash
cd iot/simulator
cp .env.example .env
cp devices.example.json devices.json
npm ci
npm start
```

---

## Automated Verification Commands

```bash
# Backend checks & unit/integration suite
cd backend && npm run format:check && npm run prisma:validate && npm run typecheck && npm run lint && npm test && npm run build

# Frontend lint, unit tests, and code-split production build
cd frontend && npm run lint && npm test && npm run build

# Virtual IoT simulator tests
cd iot/simulator && npm test
```

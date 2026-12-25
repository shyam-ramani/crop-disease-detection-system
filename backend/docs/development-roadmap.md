# Smart Crop Health — Development Roadmap

This document tracks the incremental delivery plan owned by Member 2 (Backend, Database, Frontend, Integrations, Testing & Deployment), coordinated with Member 1 (ML, Datasets, Training, FastAPI Inference Service).

---

## Phase 1.1 — Backend Foundation _(Completed)_

- Layered Modular Monolith folder structure (`config`, `routes`, `controllers`, `services`, `middlewares`, `errors`, `utils`, `docs`, `constants`, `types`)
- Strict TypeScript configuration (`NodeNext` ESM), ESLint, Prettier, `tsx` dev runner
- Zod environment validation (`config/env.ts`) and safe `.env.example`
- Prisma 7 + PostgreSQL client foundation (`config/database.ts`, `prisma/schema.prisma`, `prisma.config.ts`)
- Pino + `pino-http` structured logging with secret redaction & request IDs
- Security baseline: Helmet, CORS allowlist (`credentials: true`), rate limiting, payload limits
- Standardized API response helpers (`sendSuccess`, `sendPaginated`, `sendError`) and centralized `AppError` handling
- `GET /api/v1/health` (liveness) and `GET /api/v1/health/ready` (readiness)
- OpenAPI 3.0.3 spec & Swagger UI (`/api-docs` in non-production)
- Vitest + Supertest unit and integration test suite

## Phase 1.2 — Database Schema and Prisma _(Completed)_

- Relational PostgreSQL schema in `prisma/schema.prisma`: `User`, `FarmerProfile`, `RefreshToken`, `Farm`, `CropVariety`, `Crop`, `CropImage`, `Prediction`, `Recommendation`, and future IoT tables (`IotDevice`, `Sensor`, `SensorReading`, `Alert`)
- Initial SQL migration in `prisma/migrations/20261214000000_init/migration.sql`
- Idempotent seed script in `prisma/seed.ts`
- Core repository layer in `src/repositories/` (`user.repository.ts`, `farm.repository.ts`, `crop.repository.ts`, `prediction.repository.ts`)

## Phase 1.3 — Authentication and Authorization _(Completed)_

- Farmer registration, login, logout, refresh token rotation with reuse detection, and current-user endpoint (`auth.routes.ts`, `auth.controller.ts`, `auth.service.ts`, `auth.validator.ts`)
- Password hashing (`bcryptjs`), JWT access & refresh tokens (`utils/token.ts`), `HttpOnly` refresh cookies, auth rate limiting, and CSRF origin protection (`csrf.middleware.ts`)
- Bearer authentication and role-based access control (`authenticate`, `authorize` in `auth.middleware.ts`)

## Phase 1.4 — Farmer Profile _(Completed)_

- Profile read/update and password change endpoints (`user.routes.ts`, `user.controller.ts`, `user.service.ts`, `user.validator.ts`)
- Language preference (`preferredLanguage`), location/region/experience metadata management, and owner/admin profile access (`GET /api/v1/users/:id`)

## Phase 1.5 — Farm Management _(Completed)_

- Multi-farm CRUD (`GET`, `POST`, `PATCH`, `DELETE`) with strict farmer ownership enforcement (`farm.routes.ts`, `farm.controller.ts`, `farm.service.ts`, `farm.repository.ts`, `farm.validator.ts`)
- Pagination, search, soil/irrigation filtering, and paired coordinate validation

## Phase 1.6 — Crop Management _(Completed)_

- Crop varieties catalog (`GET /api/v1/crops/varieties`) and cultivation cycle CRUD (`GET`, `POST`, `PATCH`, `DELETE` under `/api/v1/crops`) scoped to owned farms (`crop.routes.ts`, `crop.controller.ts`, `crop.service.ts`, `crop.repository.ts`, `crop.validator.ts`)
- Status filtering (`PLANNED`, `ACTIVE`, `HARVESTED`, `FAILED`), search, pagination, and planting/harvest date consistency checks

## Phase 1.7 — Image Upload and Storage _(Completed)_

- `upload.routes.ts`, `upload.controller.ts`, `storage.service.ts`, `upload.middleware.ts`, `upload.validator.ts`, and `integrations/storage/` (`LocalStorageAdapter` + S3-ready `S3StorageAdapter`)
- Multer memory buffering, MIME + magic-byte signature validation (`utils/image-validation.ts`), SHA-256 checksums, path-traversal protection, authenticated file download, and DB rollback cleanup on storage writes

## Phase 1.8 — Mock AI Integration _(Completed)_

- `integrations/ai/` client contract & Zod validation (`ai.types.ts`, `mock-ai.client.ts`, `fastapi-ai.client.ts`, `index.ts`) aligned with Member 1's FastAPI inference schema
- Deterministic `MockAiClient` predictor mode + live `FastApiAiClient` toggle (`AI_PROVIDER=mock|fastapi`, optional `AI_FALLBACK_TO_MOCK`) coordinated via `services/ai.service.ts` and documented in `docs/ai-integration-contract.md`

## Phase 1.9 — Prediction History _(Completed)_

- `prediction.routes.ts`, `prediction.controller.ts`, `prediction.service.ts`, `prediction.repository.ts`, `prediction.validator.ts`
- End-to-end disease prediction orchestration (`POST /api/v1/predictions`), dashboard summary KPIs (`/summary`), AI provider status (`/ai-status`), filtered/paginated prediction history, and persisted agricultural recommendations

## Phase 1.10 — Frontend Foundation _(Completed)_

- React 19 + Vite architecture (`frontend/`), Dev `/api` proxy, design system (`src/index.css`), and `.env.example`
- In-memory Bearer token API client with `credentials: "include"` and automatic `/auth/refresh` retry (`src/services/api.js`, `auth.service.js`)
- `AuthProvider`, `ProtectedRoute`, responsive `AppLayout`, functional `LoginPage`/`RegisterPage`, and foundation route shells for Dashboard, Farms, Crops, Diagnose, History, and Profile

## Phase 1.11 — Frontend Integration _(Completed)_

- End-to-end farmer flows: auth, profile & password management, farm/crop CRUD, crop image upload, disease diagnosis view, and prediction history with authenticated image previews

## Phase 1.12 — Testing and Deployment _(Completed)_

- End-to-end backend farmer workflow & isolation tests (`tests/integration/e2e-flow.test.ts`) and frontend API client unit tests (`frontend/tests/api.test.js`)
- Production `backend/Dockerfile`, `frontend/Dockerfile` + `nginx.conf`, root `docker-compose.yml`, and `.env.example`
- Live Member 1 FastAPI compatibility (`POST /predict/cotton`, `POST /predict/groundnut`), updated CI/CD pipelines, and deployment runbook (`docs/deployment.md`)

---

## Phase 2 — Agricultural Intelligence & Recommendation Engine _(Completed)_

- PostgreSQL Disease Knowledge Base (`disease_knowledge_base`, `disease_references`, `disease_recommendation_templates`, `regional_disease_guidance`) + migration and verified Cotton/Groundnut seed data (`prisma/knowledge-seed.ts`)
- Evidence-based disease severity assessor (`severity-assessment.service.ts`) decoupled from softmax confidence
- Grounded, source-verified recommendation engine (`recommendation-engine.service.ts`) and deterministic farmer explanation service (`explanation.service.ts`)
- `/api/v1/intelligence/*` API routes, prediction orchestration integration, and frontend diagnosis/history panels (`docs/agricultural-intelligence/01..05`)

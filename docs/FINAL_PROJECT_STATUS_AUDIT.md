# Smart Crop Health — Final Project Status Audit

**Audit Date:** 2026-12-26  
**Audited Branch:** `phase-2-field-validation` (`f2684c1`)  
**Remote `origin/main`:** `7bf37d69` (stale; behind `phase-2-field-validation`)  
**Local `main`:** `2408b7b3` (stale; behind `phase-2-field-validation`)  
**Scope:** Software development ONLY. IoT software (Phase 4), physical hardware (Phase 6), and IoT/hardware scalability are **POSTPONED** and excluded from all completion calculations.

> **Methodology & Integrity Statement**  
> Every status below is derived from direct inspection of source code, Git history, Prisma schema/migrations, configuration files, and live execution of existing test suites and builds on 2026-12-26. Older audit percentages and claims were NOT reused blindly. Discrepancies with prior reports are explicitly flagged.

---

## 1. Executive Summary

Smart Crop Health is a **functional software MVP** for multi-farmer farm/crop management, authenticated image upload, Cotton & Groundnut disease classification (via PyTorch + FastAPI), grounded agricultural guidance/severity assessment, and persistent prediction history.

- **Overall Software Completion (Weighted):** **71.3%** (`(33 DONE + 21 PARTIALLY DONE × 0.5) / 61 in-scope tasks`)
- **Overall Software Completion (Strict DONE only):** **54.1%** (`33 / 61 in-scope tasks`)
- **Member 1 (AI/ML & Disease Detection):** **69.2% weighted** (`53.8% strict`, 13 tasks: 7 DONE, 4 PARTIAL, 0 NOT STARTED, 2 BLOCKED)
- **Member 2 (Application & Agricultural Intelligence):** **86.0% weighted** (`76.0% strict`, 25 tasks: 19 DONE, 5 PARTIAL, 1 NOT STARTED, 0 BLOCKED)
- **Shared Responsibilities:** **56.5% weighted** (`30.4% strict`, 23 tasks: 7 DONE, 12 PARTIAL, 3 NOT STARTED, 1 BLOCKED)

**Key Headline Findings:**
1. **Core Web Application (Phase 1) is 100% DONE** and passes backend tests (`127/127`), frontend tests (`7/7`), TypeScript typecheck, and Vite production build.
2. **Real-world field readiness is NOT met:** `0` unseen-farm photographs collected, `0` unknown-disease samples collected, and `0 / 20` blinded expert reviews completed. Status remains **INTERNAL TESTING ONLY**.
3. **Production deployment readiness is NOT met:** `ai-service` has no `Dockerfile` and is missing from `docker-compose.yml`, `S3StorageAdapter` is a `503` stub, FastAPI enforces no API key authentication, `docker-compose.yml` has insecure default JWT fallbacks, `AI_FALLBACK_TO_MOCK=true` conflicts with project rules, and there is no automated monitoring, load testing, or automated backup/restore.
4. **Live Test Discrepancy Caught:** `PHASE_2_TEST_REPORT.md` reported `ai-service` pytest as `17 passed, 1 skipped`, but executing it today yielded **`16 passed, 1 FAILED, 1 skipped`** because `test_v2_full_pipeline_scenarios_and_lifecycle` depends on a local gitignored image missing from disk (`environment_0501_0580e940.jpg`).
5. **Linting Discrepancy Caught:** Running `npm run lint` (`eslint .`) in `backend/` fails with **560 errors**, all originating from untracked/local agent skill folders `backend/.agents/skills/prisma-8/` and `backend/.devin/skills/prisma-8/`. Actual code (`npx eslint src tests prisma`) passes with **0 errors**.

---

## 2. Actual Project Architecture Discovered

```mermaid
flowchart TD
    Browser["Farmer Browser (React 19 + Vite 8 + JSX)"] --> Nginx["Nginx Reverse Proxy (Docker) / Vite Dev Proxy"]
    Nginx --> API["Express 5 + TypeScript API (/api/v1)"]
    API --> DB[("PostgreSQL 16 (Prisma 7)")]
    API --> Store["LocalStorageAdapter (uploads/) — S3 is 503 stub"]
    API --> Intel["Agricultural Intelligence Engine (TS Services + Seeded KB)"]
    API --> AI["FastApiAiClient (V1 / V2 + Circuit Breaker)"]
    AI -->|"V1: POST /predict/{crop}"| FastAPI["FastAPI AI Service (PyTorch)"]
    AI -->|"V2: POST /v2/predict/{crop} (flag OFF)"| FastAPI
    FastAPI --> Models["Cotton E3-A & Groundnut E4 (EfficientNet-B0) + MobileNetV3-Small Gate"]
```

**Important Drift vs. Original `README.md`:**
- `README.md` describes `frontend/` as TypeScript, Tailwind CSS, shadcn/ui, and TanStack Query. **Actual:** plain JavaScript (`.jsx`/`.js`), vanilla CSS (`frontend/src/index.css`), `lucide-react`, `react-router-dom`, and custom `fetch` wrapper (`frontend/src/services/api.js`).
- `README.md` describes Express → FastAPI as `POST /api/v1/predict`. **Actual:** `POST /predict/cotton`, `POST /predict/groundnut` (V1) and `POST /v2/predict/{crop}` (V2, feature-flagged OFF by default).
- Root `docs/requirements.md`, `docs/architecture.md`, `docs/api-contracts.md`, `docs/database-schema.md`, and `docs/integration-guide.md` are **all 0-byte empty files**. Real documentation lives under `backend/docs/`, `docs/agricultural-intelligence/`, `docs/ai-audit/`, and `docs/phase-2/`.

---

## 3. Technology Stack Discovered

| Layer | Actual Stack | Evidence |
| :--- | :--- | :--- |
| **Frontend** | React 19.3.1, Vite 8.4.0, React Router 7.18.8, lucide-react, Vanilla CSS, Node `node:test` | `frontend/package.json` |
| **Backend** | Node.js 24, Express 5.3.0, TypeScript 5.9.3 (`NodeNext` ESM), Zod 4.6.7, Pino 10.4.0, Helmet, CORS, bcryptjs, jsonwebtoken, Multer, Vitest 4, Supertest | `backend/package.json` |
| **Database** | PostgreSQL 16 (`postgres:16-alpine`), Prisma 7.10.1 (`@prisma/adapter-pg`) | `backend/prisma/schema.prisma`, `docker-compose.yml` |
| **AI Service** | Python (3.15.2 local venv; 3.12 in CI), FastAPI 0.168.0, Uvicorn 0.56.0, PyTorch 2.15.0, TorchVision 0.29.2, Pillow 13.0.0, NumPy 2.5.5, Pydantic 2.14.4 | `ai-service/requirements.txt` |
| **ML Pipeline** | PyTorch EfficientNet-B0 (Cotton E3-A, Groundnut E4), ResNet-18 (baselines), MobileNetV3-Small (E5-B2 Crop/Leaf Gate), Energy_T + Mahalanobis OOD | `ml/models/`, `ml/experiments/e5b2/` |
| **Containers & CI/CD** | Docker (backend & frontend only), Docker Compose (`postgres`, `backend`, `frontend`), GitHub Actions (`ci.yml`, `cd.yml`) | `docker-compose.yml`, `.github/workflows/` |

---

## 4. Phase-Wise Audit (Phases 0–7)

Scoring formula (postponed excluded):  
`Weighted % = (DONE × 1.0 + PARTIALLY DONE × 0.5) / In-Scope Tasks × 100`

| Phase | Scope | Total | DONE | PARTIAL | NOT STARTED | BLOCKED | Weighted % | Strict % |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Phase 0** — Planning & Architecture | In-scope | 7 | 3 | 4 | 0 | 0 | **71.4%** | 42.9% |
| **Phase 1** — Core Software Foundation | In-scope | 9 | 9 | 0 | 0 | 0 | **100.0%** | 100.0% |
| **Phase 2** — AI Disease Detection | In-scope | 15 | 9 | 4 | 0 | 2 | **73.3%** | 60.0% |
| **Phase 3** — Agricultural Intelligence | In-scope | 9 | 4 | 3 | 1 | 1 | **61.1%** | 44.4% |
| **Phase 4** — IoT Software | **POSTPONED** | — | — | — | — | — | N/A | N/A |
| **Phase 5** — Integration & Deployment | In-scope | 14 | 6 | 6 | 2 | 0 | **64.3%** | 42.9% |
| **Phase 6** — Physical Hardware | **POSTPONED** | — | — | — | — | — | N/A | N/A |
| **Phase 7** — Product Scalability (SW Only) | In-scope | 7 | 2 | 4 | 1 | 0 | **57.1%** | 28.6% |
| **TOTAL (Software Only)** | **61 tasks** | **61** | **33** | **21** | **4** | **3** | **71.3%** | **54.1%** |

---

## 5. Individual Task Audit & Evidence

### Phase 0 — Planning and Architecture
| ID | Task | Owner | Status | Evidence / Missing Verification |
| :--- | :--- | :--- | :--- | :--- |
| P0-1 | Requirements | Shared | **PARTIALLY DONE** | Root `docs/requirements.md` is 0 bytes; requirements live fragmented in `README.md` and `docs/ai-audit/`. |
| P0-2 | System architecture | Shared | **PARTIALLY DONE** | `backend/docs/architecture.md` exists (7,875 bytes); root `docs/architecture.md` is 0 bytes. |
| P0-3 | Technology selection | Shared | **PARTIALLY DONE** | Backend/AI stack documented and implemented; `README.md` still claims TS/Tailwind/shadcn/TanStack Query for frontend while actual app is JS/CSS. |
| P0-4 | Database design | M2 | **DONE** | `backend/prisma/schema.prisma`, `backend/docs/database-schema.md`, two SQL migrations under `backend/prisma/migrations/`. |
| P0-5 | API contracts | Shared | **DONE** | `backend/docs/ai-integration-contract.md`, `backend/src/docs/openapi.ts`, `docs/agricultural-intelligence/04_API_CONTRACT.md`, `docs/ai-audit/67_FASTAPI_API_CONTRACT.md`, `docs/ai-audit/77_BACKEND_V2_API_CONTRACT.md`. |
| P0-6 | Module ownership | Shared | **DONE** | `.github/CODEOWNERS`, `backend/docs/development-roadmap.md`. |
| P0-7 | Root documentation completeness | Shared | **PARTIALLY DONE** | Five root files in `docs/` (`requirements.md`, `architecture.md`, `api-contracts.md`, `database-schema.md`, `integration-guide.md`) are 0-byte placeholders. |

### Phase 1 — Core Software Foundation
| ID | Task | Owner | Status | Evidence / Missing Verification |
| :--- | :--- | :--- | :--- | :--- |
| P1-1 | Frontend foundation & pages | M2 | **DONE** | `frontend/src/App.jsx`, 9 pages (`Login`, `Register`, `Dashboard`, `Farms`, `Crops`, `Diagnose`, `History`, `Profile`, `NotFound`), `AppLayout.jsx`, `AuthContext.jsx`. Tests `7/7`, ESLint `0` errors, Vite build passed. |
| P1-2 | Backend Express 5 foundation | M2 | **DONE** | `backend/src/app.ts`, `server.ts`, `config/env.ts`, `config/logger.ts`, `config/cors.ts`, `middlewares/*`, `errors/AppError.ts`, `docs/openapi.ts`. `typecheck`, `build`, `vitest` (`127/127`), `eslint src tests prisma` (`0` errors) pass. |
| P1-3 | PostgreSQL & Prisma 7 | M2 | **DONE** | `backend/prisma/schema.prisma`, migrations `20261214000000_init` & `20261222000000_agricultural_intelligence`, `prisma/seed.ts`, `src/repositories/*`. `prisma validate` passed (see note on `format:check`). |
| P1-4 | Authentication & authorization | M2 | **DONE** | `auth.routes.ts`, `auth.controller.ts`, `auth.service.ts`, `auth.middleware.ts`, `csrf.middleware.ts`, `utils/token.ts`. Verified by `tests/integration/auth.test.ts` (6 tests) & `tests/unit/auth-token-and-middleware.test.ts` (5 tests). |
| P1-5 | Farmer profiles | M2 | **DONE** | `user.routes.ts`, `user.controller.ts`, `user.service.ts`, `user.validator.ts`. Verified by `tests/integration/users.test.ts` (5 tests). |
| P1-6 | Farm management | M2 | **DONE** | `farm.routes.ts`, `farm.controller.ts`, `farm.service.ts`, `farm.repository.ts`, `farm.validator.ts`. Verified by `tests/integration/farms.test.ts` (5 tests). |
| P1-7 | Crop management | M2 | **DONE** | `crop.routes.ts`, `crop.controller.ts`, `crop.service.ts`, `crop.repository.ts`, `crop.validator.ts`. Verified by `tests/integration/crops.test.ts` (6 tests). |
| P1-8 | Image upload & storage (local) | M2 | **DONE** | `upload.routes.ts`, `upload.middleware.ts`, `utils/image-validation.ts`, `integrations/storage/local-storage.adapter.ts`. Verified by `tests/integration/uploads.test.ts` (4 tests) & unit tests (4 tests). *(Cloud S3 adapter is a stub — tracked under P5-14.)* |
| P1-9 | Basic E2E app workflows | M2 | **DONE** | `tests/integration/e2e-flow.test.ts` passed (registration → profile → farm → crop → upload → prediction → history → ownership isolation → logout). |

### Phase 2 — AI Disease Detection
| ID | Task | Owner | Status | Evidence / Missing Verification |
| :--- | :--- | :--- | :--- | :--- |
| P2-1 | Dataset preparation | M1 | **DONE** | Manifests & summaries in `ml/experiments/e5/data/`, `ml/experiments/e5b2/data/`. Raw images gitignored by design. |
| P2-2 | Data validation & preprocessing | M1 | **DONE** | EXIF handling, `Resize(256)->CenterCrop(224)`, conflict quarantine documented in `docs/ai-audit/18`–`20` and implemented in `ml/inference/predictor.py`. |
| P2-3 | Model training | M1 | **DONE** | Checkpoints verified on disk: `ml/models/{cotton,groundnut}_{efficientnet_b0,resnet18}_best.pt` and `ml/experiments/e5b2/inference_artifacts/checkpoints/{cotton_e3a,groundnut_e4,mobilenet_v3_small_gate_weighted}_best.pt`. |
| P2-4 | Model evaluation | M1 | **DONE** | Confusion matrices, training curves, ROC plots, and JSON summaries in `ml/experiments/e1`–`e5b2/outputs/`. Cotton E3-A F1 `0.9713`, Groundnut E4 F1 `0.9420`. |
| P2-5 | Disease classification | M1 | **DONE** | 10 Cotton classes + 8 Groundnut classes verified in `ml/models/*_config.json` and `ai-service/tests/test_api_integration.py` (passed). |
| P2-6 | Confidence calibration | M1 | **DONE** | Temperature scaling configs: V1 (`cotton T=1.0989`, `groundnut T=1.4766`); V2 (`cotton E3-A T=0.6496`, `groundnut E4 T=0.8007`, `crop gate T=1.6212`). |
| P2-7 | Multiple crop support | M1 | **PARTIALLY DONE** | Only **Cotton & Groundnut** have models. `CropVariety` seed includes Tomato, Potato, Rice, Wheat, Maize without trained models. |
| P2-8 | FastAPI inference service | M1 | **PARTIALLY DONE** | `ai-service/app/{main.py,api/routes.py,api/v2_routes.py,core/config.py}` implemented with `/health`, `/ready`, `/models`, `/predict/{crop}`, `/v2/health`, `/v2/predict/{crop}`. **Gaps:** No API key auth enforced, no `Dockerfile`, 1 failing pytest (`test_v2_full_pipeline_scenarios_and_lifecycle` missing local image). |
| P2-9 | AI API integration | Shared | **DONE** | `backend/src/integrations/ai/fastapi-ai.client.ts`, `services/ai.service.ts` with V1/V2 support, Zod validation, and circuit breaker. Verified by `ai-integration.test.ts` (10), `ai-reliability-v2.test.ts` (8), `ai-reliability-v2-fixes.test.ts` (4). |
| P2-10 | Prediction history | M2 | **DONE** | `prediction.routes.ts`, `prediction.service.ts`, `prediction.repository.ts`, `HistoryPage.jsx`. Verified by `tests/integration/predictions.test.ts` (8 tests). |
| P2-11 | Unknown disease handling | M1 | **PARTIALLY DONE** | Rejection flags (`requires_expert_review: true`, `low_confidence`) & backend fallback recommendations exist. **Gap:** `0` real unknown-disease field images collected or evaluated. |
| P2-12 | Out-of-distribution detection | M1 | **DONE** | E5 Energy_T + Mahalanobis (`*.npz` present), E5-B1 blur/luma gate, E5-B2 MobileNetV3-Small crop/leaf gate. V2 flag is OFF by default; `soil_ground` test split has only `n=6`. |
| P2-13 | Real-world field validation | M1 | **BLOCKED** | E6 protocol & `ml/experiments/e6_field_collection/audit_collection.py` (`4/4` pytest passed) are ready. **Blocked:** `0` unseen-farm images collected (`COLLECTION_PROGRESS.md`). |
| P2-14 | Expert review | M1 | **BLOCKED** | `docs/ai-audit/e6-field-validation/blinded_expert_review_cases.csv` prepared. **Blocked:** `0 / 20` cases reviewed by qualified plant pathologists. |
| P2-15 | Model reliability & robustness | M1 | **PARTIALLY DONE** | SHA-256 manifest verification & path-traversal hardening pass (`test_security_hardening.py`). **Gaps:** `test_v2_reliability.py::test_v2_full_pipeline_scenarios_and_lifecycle` fails due to missing local image; `ai-service/venv` lacks `scipy` (breaks E5-B2 unit tests there) and `ml/.venv` lacks `pytest`. |

### Phase 3 — Agricultural Intelligence (Member 2 Focus)
| ID | Task | Owner | Status | Evidence / Missing Verification |
| :--- | :--- | :--- | :--- | :--- |
| P3-1 | Disease knowledge base | M2 | **DONE** | Prisma models (`DiseaseKnowledge`, `DiseaseReference`, `DiseaseRecommendationTemplate`, `RegionalDiseaseGuidance`), migration `20261222000000_agricultural_intelligence`, `backend/prisma/knowledge-seed.ts` (18 classes: 10 Cotton, 8 Groundnut; 16 marked verified, 2 mixed classes unverified). |
| P3-2 | Disease symptoms & descriptions | M2 | **DONE** | All 18 entries in `knowledge-seed.ts` populate `summary`, `symptoms`, `affectedPlantParts`, `causes`, `favorableConditions`, `preventionMethods`, `inspectionGuidance`, `treatmentLimitations`. |
| P3-3 | Verified treatment & prevention recommendations | M2 | **PARTIALLY DONE** | Prevention/monitoring/irrigation/nutrition templates exist (`11 MONITORING`, `5 PREVENTION`, `1 IRRIGATION`, `1 NUTRITION`). **Zero `TREATMENT` templates exist** — intentionally withheld to prevent unverified chemical advice. |
| P3-4 | Organic & chemical treatment information | M2 | **NOT STARTED** | No structured organic or chemical active-ingredient/dosage guidance exists anywhere in `knowledge-seed.ts` or `recommendation-engine.service.ts`. (Consistent with safety rule prohibiting unverified pesticide prescriptions, but pending expert-approved content.) |
| P3-5 | Source-based recommendation retrieval | M2 | **PARTIALLY DONE** | `disease-knowledge.repository.ts`, `recommendation-engine.service.ts`, `/api/v1/intelligence/*` work and fail safe when unverified/missing. **Gaps:** Every `sourceUrl` points to the generic homepage `https://agritech.tnau.ac.in` rather than specific disease/article URLs with publication dates. Also, on low confidence (`< 0.7`), `recommendation-engine.service.ts` returns disease-specific monitoring templates beneath a caution notice instead of withholding all disease-specific guidance. |
| P3-6 | Severity assessment independent of model confidence | M2 | **DONE** | `backend/src/services/severity-assessment.service.ts` explicitly never reads softmax confidence; derives severity strictly from farmer-reported `fieldEvidence` (`estimatedAffectedLeafPercent`, `fieldSpread`, `symptomProgression`, `systemicSymptomsObserved`). UI inputs wired in `DiagnosePage.jsx`. Tested in `agricultural-intelligence.test.ts` (7 tests) & `frontend/tests/intelligence.test.js` (3 tests). |
| P3-7 | Farmer-friendly explanation of diagnosis | M2 | **DONE** | `backend/src/services/explanation.service.ts` generates `whatItIs`, `visibleSymptoms`, `whyInspectionMatters`, `recommendedActions`, `doNotDoWithoutExpert`. Rendered by `frontend/src/components/PredictionIntelligencePanel.jsx` in both `DiagnosePage.jsx` and `HistoryPage.jsx`. |
| P3-8 | Regional guidance coverage | M2 | **PARTIALLY DONE** | Only **4 / 18** disease entries (`bacterial_blight`, `alternaria_leaf_spot`, `leaf_hopper_jassids`, `early_leaf_spot`) have `regionalGuidance` (India/Kharif); **14 / 18** have empty `[]`. |
| P3-9 | Human expert verification of KB | Shared | **BLOCKED** | `verifiedBy` is set to `"TNAU Agritech Reference Mapping"`, not a named agronomist or plant pathologist sign-off. |

### Phase 4 — IoT Software
- **Status:** **POSTPONED** (excluded from current software scope and denominator). Existing Prisma models (`IotDevice`, `Sensor`, `SensorReading`, `Alert`) and `iot/` directory are preserved untouched.

### Phase 5 — Integration and Deployment
| ID | Task | Owner | Status | Evidence / Missing Verification |
| :--- | :--- | :--- | :--- | :--- |
| P5-1 | Frontend/backend integration | M2 | **DONE** | Nginx `/api/` proxy (`frontend/nginx.conf`), Vite dev proxy, `api.js` Bearer + auto-refresh, all core pages + intelligence panel wired. |
| P5-2 | Backend/AI service integration | Shared | **DONE** | `FastApiAiClient` V1/V2 + circuit breaker + `/health` check integrated with `prediction.service.ts`. |
| P5-3 | Dockerfiles | Shared | **PARTIALLY DONE** | `backend/Dockerfile` and `frontend/Dockerfile` exist and are production-hardened. **`ai-service/Dockerfile` does NOT exist.** |
| P5-4 | Docker Compose | Shared | **PARTIALLY DONE** | `docker-compose.yml` includes `postgres`, `backend`, `frontend` with healthchecks and volumes. **Gaps:** `ai-service` is NOT containerized in compose (points to `host.docker.internal:8000`); defaults to `AI_PROVIDER=mock` and `AI_FALLBACK_TO_MOCK=true`; contains insecure dev JWT secret fallback strings. |
| P5-5 | Database connectivity | M2 | **DONE** | PostgreSQL 16 + `@prisma/adapter-pg` + `/api/v1/health/ready` (`200`/`503`). |
| P5-6 | Environment configuration | Shared | **DONE** | Zod-validated `backend/src/config/env.ts`, `.env.example` in root, `backend/`, `frontend/`, `ai-service/`. |
| P5-7 | Error handling | Shared | **DONE** | Centralized `AppError`, `error.middleware.ts`, FastAPI `HTTPException` & unhandled handlers, `DiagnosePage.jsx` HTTP status mapping (`400`, `413`, `415`, `422`, `503`, `504`). |
| P5-8 | Logging | Shared | **DONE** | Pino + `pino-http` with request IDs & secret redaction (`backend/src/config/logger.ts`); FastAPI request timing middleware (`ai-service/app/main.py`). |
| P5-9 | Monitoring & alerting | Shared | **NOT STARTED** | Only `/health` and `/ready` endpoints exist. No Prometheus/metrics, structured dashboards, uptime alerts, or error-tracking (e.g., Sentry). |
| P5-10 | Security hardening | Shared | **PARTIALLY DONE** | Strong baseline in Express (Helmet, CORS allowlist, CSRF origin check, rate limits, bcrypt, JWT rotation, magic-byte validation, path traversal guards). **Gaps:** FastAPI enforces NO API key authentication even though `FastApiAiClient` supports `X-API-Key`; `docker-compose.yml` defaults `AUTH_COOKIE_SECURE=false` and insecure JWT fallbacks; `AI_FALLBACK_TO_MOCK=true` in compose. |
| P5-11 | Automated testing | Shared | **PARTIALLY DONE** | Backend Vitest `127/127`, Frontend `7/7`, E6.1 `4/4` pass. **Gaps:** `ai-service` pytest has **1 failure** (`test_v2_full_pipeline_scenarios_and_lifecycle`); `backend` `npm run lint` fails with 560 errors from untracked `.agents`/`.devin` folders; `.github/workflows/ci.yml` only runs `compileall` for AI service (no `pytest`). |
| P5-12 | Performance / load testing | Shared | **NOT STARTED** | No load/stress test suite (k6, Artillery, Locust) or latency SLA benchmarks found. |
| P5-13 | Backup & recovery | M2 | **PARTIALLY DONE** | Manual `pg_dump`/`psql` commands documented in `backend/docs/deployment.md`. **Gaps:** No automated backup script/schedule, no uploaded-images volume backup procedure, no verified restore drill. |
| P5-14 | CI/CD & production deployment readiness | Shared | **PARTIALLY DONE** | `.github/workflows/ci.yml` & `cd.yml` exist. **Gaps:** `ci.yml` doesn't trigger on `phase-2-field-validation` or run AI `pytest`; `cd.yml` only uploads build artifacts (no Docker registry push or deploy); `S3StorageAdapter` is a `503` stub; `main` branch is stale. |

### Phase 6 — Physical Hardware
- **Status:** **POSTPONED** (excluded from current software scope and denominator).

### Phase 7 — Product-Level Scalability (Software Only)
| ID | Task | Owner | Status | Evidence / Missing Verification |
| :--- | :--- | :--- | :--- | :--- |
| P7-1 | Multi-farmer support | M2 | **DONE** | `User`, `FarmerProfile`, `RefreshToken`, `UserRole` (`FARMER`, `AGRONOMIST`, `ADMIN`) implemented and tested. |
| P7-2 | Multi-farm data isolation | M2 | **DONE** | Ownership checks enforced on farms, crops, uploads, predictions + verified in `e2e-flow.test.ts` and integration tests. |
| P7-3 | API scalability | Shared | **PARTIALLY DONE** | Stateless JWT API is ready to scale, **but** circuit breaker state is in-memory per Node process, image uploads default to local disk (`S3StorageAdapter` is a stub), and FastAPI has no worker pool/Gunicorn/batching config. |
| P7-4 | Database performance | M2 | **PARTIALLY DONE** | Good composite indexes exist in `schema.prisma` (`farms`, `crops`, `predictions`, `crop_images`, `disease_knowledge_base`). **Gap:** No `EXPLAIN ANALYZE` profiling or high-volume seed/benchmarking. |
| P7-5 | Application reliability | Shared | **PARTIALLY DONE** | Timeouts, circuit breaker, graceful shutdown, fail-closed artifact hashing. **Gaps:** V2 reliability flags default `false` in both backend and AI service; `AI_FALLBACK_TO_MOCK=true` in `docker-compose.yml`. |
| P7-6 | Monitoring & observability | Shared | **NOT STARTED** | No metrics, alerting, SLO tracking, or centralized log aggregation. |
| P7-7 | Maintainability & branch hygiene | Shared | **PARTIALLY DONE** | Clean layered backend architecture. **Gaps:** `phase-2-field-validation` not merged to `main`, 5 empty root `docs/*.md` files, untracked `backend/.agents` & `backend/.devin` breaking `npm run lint`, unused/legacy `inferSeverity` and `buildCropServiceRecommendations` still inside `fastapi-ai.client.ts`. |

---

## 6. Member-by-Member Breakdown

### Member 1 — AI/ML & Disease Detection (`shyam-ramani`)
- **Completed (7 DONE):** Dataset preparation & manifests, E1 preprocessing & validation, E1–E4 + E5-B2 training (`.pt` checkpoints on disk), full evaluation reports/confusion matrices, Cotton (10) & Groundnut (8) disease classification, temperature calibration (V1 & V2), OOD + blur + crop-gate pipeline design & artifacts.
- **Partially Done (4):** Multi-crop support (only Cotton & Groundnut trained), FastAPI service (no API key auth, no `Dockerfile`, 1 failing local-data test), unknown disease handling (logic exists, `0` real unknown cases), reliability/robustness & test environment split (`ai-service/venv` lacks `scipy`, `ml/.venv` lacks `pytest`).
- **Blocked (2):** Real-world unseen-farm field validation (`0` images), blinded expert review (`0 / 20`).

### Member 2 — Application & Agricultural Intelligence (`ramit7707` / `Ramit`)
- **Completed (19 DONE):** Complete Phase 1 web stack (React 19, Express 5, PostgreSQL + Prisma 7, Auth/JWT/CSRF/RBAC, Profiles, Farms, Crops, Local Uploads, E2E flow), Prediction History, Knowledge Base schema/migration/seed (18 classes), symptoms & descriptions, confidence-independent severity assessment + UI, farmer-friendly explanation + UI, frontend/backend integration, DB connectivity, multi-farmer & multi-farm isolation.
- **Partially Done (5):** Verified treatment/prevention templates (`0` `TREATMENT` entries), source-based retrieval (generic TNAU homepage URLs + low-confidence template behavior), regional guidance coverage (`4/18`), backup & recovery (manual docs only), DB performance benchmarking.
- **Not Started (1):** Organic & chemical treatment information (intentionally withheld pending expert approval).

### Shared Responsibilities (Both Members)
- **Completed (7 DONE):** API contracts, module ownership, Node-to-FastAPI integration, env config, error handling, logging.
- **Partially Done (12):** Root docs cleanup (`docs/*.md`), `README.md` stack alignment, `ai-service/Dockerfile`, `docker-compose.yml` full stack, security hardening (API key auth, prod defaults), CI/CD & automated testing, S3 storage, API scalability, reliability flags, branch hygiene (`main` sync).
- **Not Started (3):** Monitoring & alerting, load/performance testing, observability dashboards.
- **Blocked (1):** Human agronomist verification of KB entries.

---

## 7. Test Execution Results (Executed Live on 2026-12-26)

| Suite | Command | Exit | Actual Result | Notes |
| :--- | :--- | :---: | :--- | :--- |
| **Backend Typecheck** | `cd backend; npm run typecheck` | `0` | **PASS** | 0 TypeScript errors. |
| **Backend ESLint (Full)** | `cd backend; npm run lint` | `1` | **FAIL (560 errors)** | **Root cause:** scans untracked `backend/.agents/skills/prisma-8/` & `backend/.devin/skills/prisma-8/`. |
| **Backend ESLint (App Code)** | `cd backend; npx eslint src tests prisma` | `0` | **PASS** | 0 errors in actual project code. |
| **Backend Vitest** | `cd backend; npm test` | `0` | **PASS (26 files, 127/127)** | 6.76s. Covers auth, farms, crops, uploads, predictions, V2 reliability, intelligence, E2E flow. |
| **Backend Build** | `cd backend; npm run build` | `0` | **PASS** | `tsc -p tsconfig.build.json` clean. |
| **Backend Format Check** | `cd backend; npm run format:check` | `1` | **FAIL (631 warnings)** | Includes `.agents/skills/prisma-8/*` and `src/`/`tests/` files (likely Windows CRLF line endings + untracked skill folders). |
| **Backend Prisma Validate** | `cd backend; npm run prisma:validate` | `0` | **PASS** | `The schema at prisma\schema.prisma is valid.` |
| **Frontend ESLint** | `cd frontend; npm run lint` | `0` | **PASS** | 0 errors. |
| **Frontend Unit Tests** | `cd frontend; npm test` | `0` | **PASS (7/7)** | `apiRequest` & `intelligence.service.js`. |
| **Frontend Build** | `cd frontend; npm run build` | `0` | **PASS** | `vite build` transformed 2,261 modules in 9.96s. |
| **AI Service Pytest** | `cd ai-service; .\venv\Scripts\python.exe -m pytest -v` | `0` (pytest code) | **16 passed, 1 FAILED, 1 skipped** | **FAIL:** `test_v2_full_pipeline_scenarios_and_lifecycle` (`FileNotFoundError`: missing `ml/experiments/e5b2/data/splits/test/non_plant/environment/environment_0501_0580e940.jpg`). **SKIP:** `test_symlink_escape_rejected` (Windows privileges). |
| **E6.1 Collection Audit** | `.\ai-service\venv\Scripts\python.exe -m pytest ml\experiments\e6_field_collection\test_audit_collection.py -v` | `0` | **PASS (4/4)** | 0.75s, synthetic fixtures only. |
| **E5-B2 Unit Tests** | `.\ai-service\venv\Scripts\python.exe -m pytest ml\experiments\e5b2\test_gate_calibration.py ml\experiments\e5b2\test_non_plant_pipeline.py -v` | `1` | **FAIL (ImportError)** | `ModuleNotFoundError: No module named 'scipy'` in `ai-service/venv`. `ml/.venv` has `No module named pytest`. |

---

## 8. Architecture, Integration, Security & Reliability Gaps

1. **Missing `ai-service` Containerization:** No `ai-service/Dockerfile` and not present in `docker-compose.yml`. Also `ai-service/app/core/config.py` resolves `RELIABILITY_ARTIFACTS_DIR` relative to `_REPO_ROOT/ml/experiments/e5b2/inference_artifacts`, requiring explicit volume/build-context wiring in Docker.
2. **Mock Fallback Policy Conflict:** `docker-compose.yml` sets `AI_PROVIDER=mock` and `AI_FALLBACK_TO_MOCK=true`, while `README.md` prohibits silently substituting mock results on live failures.
3. **Unauthenticated FastAPI Endpoints:** `FastApiAiClient` sends `X-API-Key` when configured, but `ai-service/app/main.py` does not validate any API key header.
4. **Insecure Compose Defaults:** `docker-compose.yml` has hardcoded fallback JWT secrets (`replace-this-dev-access-secret-...`) and `AUTH_COOKIE_SECURE=false`.
5. **Stubbed S3 Storage:** `backend/src/integrations/storage/s3-storage.adapter.ts` throws `503 Service Unavailable` on `save`, `read`, `delete`. Multi-replica production deployment cannot share local disk reliably.
6. **Legacy Dead Code in `fastapi-ai.client.ts`:** `inferSeverity()` (confidence-based severity) and `buildCropServiceRecommendations()` still live in `fastapi-ai.client.ts` even though `prediction.service.ts` overrides them with Member 2's grounded `assessDiagnosisIntelligence()`.
7. **Branch & CI Drift:** `phase-2-field-validation` holds all latest work (`f2684c1`) while `origin/main` (`7bf37d69`) and local `main` (`2408b7b3`) are behind. `.github/workflows/ci.yml` does not run on `phase-2-field-validation` and does not run AI `pytest`.
8. **Knowledge Base Depth:** Generic TNAU homepage URLs instead of deep links; no organic/chemical treatment info; `4/18` regional guidance coverage; no named human agronomist sign-off.
9. **Empty Root Docs:** `docs/requirements.md`, `docs/architecture.md`, `docs/api-contracts.md`, `docs/database-schema.md`, and `docs/integration-guide.md` are 0 bytes.

---

## 9. Deployment Readiness & Major Risks

- **Internal Local Testing Readiness:** **READY** (with V1 default; V2 works when `ml/experiments/e5b2/inference_artifacts` is present and env flags are enabled).
- **Real-World Farmer Testing Readiness:** **NOT READY** (`0` unseen-farm images, `0` unknown-disease samples, `0/20` expert reviews, KB lacks named expert sign-off).
- **Production Deployment Readiness:** **NOT READY** (no `ai-service` Docker container, no FastAPI API key auth, S3 stub, no monitoring/alerting, no load tests, no automated backups, stale `main` branch, CI gaps).

**Top 5 Project Risks:**
1. **Unverified Field Accuracy (HIGH):** Public dataset F1 (`0.94–0.97`) does not guarantee accuracy on real farm lighting, backgrounds, or unseen diseases.
2. **Deployment Fragility (HIGH):** FastAPI runs outside Docker Compose and fails tests when local raw datasets are absent.
3. **Single-Source Generic Knowledge Base (MEDIUM):** All recommendations link to `https://agritech.tnau.ac.in` root without named agronomist review or treatment options.
4. **Silent Mock Substitution (MEDIUM):** `AI_FALLBACK_TO_MOCK=true` in `docker-compose.yml` risks misleading users if FastAPI goes down.
5. **Repo & CI Drift (MEDIUM):** All recent Phase 2 & V2 work is unmerged to `main`, and ESLint fails on untracked `.agents`/`.devin` folders.

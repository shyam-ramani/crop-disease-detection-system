# Phase 2 Automated & End-to-End Test Report

**Date:** 2026-12-25  
**Scope:** Automated unit/integration suites + live local E2E verification (`FastAPI` + `Express` + `PostgreSQL` + `React` build).

---

## 1. Automated Test Suites Executed

| Suite | Command | Result | Notes |
| :--- | :--- | :---: | :--- |
| **AI Service (`pytest`)** | `.\ai-service\venv\Scripts\python.exe -m pytest -v` | **17 passed, 1 skipped** | Includes `test_ready_endpoint`, real checkpoint lifespan, security traversal, V2 reliability. (`test_symlink_escape_rejected` skipped on Windows due to symlink privileges.) |
| **Backend (`vitest`)** | `Push-Location backend; npm test` | **26 files, 127 tests passed** | Auth, farms, crops, uploads, predictions, AI client, V2 reliability, circuit breaker, Member 2 intelligence. |
| **Backend TypeScript** | `Push-Location backend; npm run typecheck` | **0 errors** | Verified after `npm run prisma:generate`. |
| **Frontend Tests** | `Push-Location frontend; npm test` | **7 passed, 0 failed** | `apiRequest` client & `intelligence.service.js`. |
| **Frontend Build** | `Push-Location frontend; npm run build` | **Passed** | `vite build` transformed 2,261 modules cleanly (`1.64s`). |
| **E6.1 Collection Audit** | `.\ai-service\venv\Scripts\python.exe -m pytest ml\experiments\e6_field_collection\test_audit_collection.py -v` | **4 passed** | Synthetic fixtures only. |

---

## 2. Live Local End-to-End Verification (Real Checkpoints + PostgreSQL)

- **FastAPI `/health` & `/ready`:** `/health` returned `200` (`status: "healthy"`, `cotton: true`, `groundnut: true`); `/ready` returned `200` (`ready: true`, `status: "ready"`). OpenAPI `/openapi.json` confirmed `/health`, `/ready`, `/models`, `/predict/cotton`, `/predict/groundnut`, `/v2/health`, `/v2/predict/{crop}`.
- **Cotton Live Inference (`fusarium_(230).png`):** `201`, `Cotton - Fusarium Wilt`, `confidence: 0.9998`, `modelVersion: "1.0.0"`, `processingTimeMs: 256`, `top_3` populated.
- **Groundnut Live Inference (`IMG_8954.JPG`):** `201`, `Groundnut - Rust`, `confidence: 0.999`, `modelVersion: "1.0.0"`, `processingTimeMs: 63`, `top_3` populated.
- **History Persistence (`GET /api/v1/predictions`):** Returned `["Groundnut - Rust", "Cotton - Fusarium Wilt"]`.
- **Error & Auth Guards:** Unauthorized (`401`), Unsupported crop `Tomato` (`400`), Invalid `BMP` format (`400`), Missing `imageId` (`400`).
- **V2 Live Stack (Verified in E5-B8 / E5-B8.1):** `85`–`88` verified V2 Cotton/Groundnut `201` (`severity: null`, `modelVersion: "2.0.0"`), `422` rejections (non-plant, other crop, blur, low margin, OOD), `502` malformed stub, `503` circuit breaker, and `0` browser console errors.

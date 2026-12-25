# Phase 2 Complete Project Audit Report

**Date:** 2026-12-25  
**Branch:** `phase-2-field-validation` (latest pushed commit `99215e8`)

---

## 1. Monorepo Architecture Audit

| Module | Implemented Functionality | Findings / Status |
| :--- | :--- | :--- |
| `frontend/` | React 19 + Vite 8 + React Router 7 UI (`/login`, `/dashboard`, `/diagnose`, `/history`), `PredictionIntelligencePanel`, `intelligence.service.js`, `api.js` | Resolved two merge conflicts in `DiagnosePage.jsx` and `HistoryPage.jsx` (`severity ?? "Unavailable"` preserved alongside Member 2's intelligence panel). `npm test` (`7/7`) & `npm run build` pass. |
| `backend/` | Express 5 + TypeScript + Zod + Prisma 7 (`postgresql`), Auth/JWT, Farms, Crops, Uploads, Predictions, FastAPI client + shared circuit breaker, Member 2 Agricultural Intelligence (`/api/v1/intelligence`) | Applied pending migration `20261222000000_agricultural_intelligence` locally and regenerated `@prisma/client`; `npm test` (`26` files, `127` tests) and `npm run typecheck` pass with 0 errors. |
| `ai-service/` | FastAPI + PyTorch (`EfficientNet-B0` Cotton E3-A & Groundnut E4, `MobileNetV3-Small` Crop Gate V2), `GET /health`, `GET /ready` (added), `GET /models`, `POST /predict/{crop}`, `GET /v2/health`, `POST /v2/predict/{crop}` | `GET /ready` added and verified (`200` when models loaded, `503` otherwise). `17` passed, `1` skipped (`test_symlink_escape_rejected` on Windows). |
| `ml/` | `ml/inference/predictor.py`, `ml/experiments/e1`–`e5b2`, `e6_field_collection/audit_collection.py`, frozen `e5b2/inference_artifacts/` (14 SHA-256 verified files) | Raw datasets (`ml/datasets/raw/`, `e5/data/poor_quality/`, `e5b2/data/{raw_downloads,verified,splits}`) and `.pt` checkpoints are gitignored/untracked by design. |
| `docs/` | `docs/ai-audit/01`–`88`, `docs/ai-audit/e6-field-validation/` (`01`–`14`, `collection/`, `field-execution/`), `docs/agricultural-intelligence/` (`01`–`04`), `docs/ci/` | Comprehensive audit trail intact. |
| `iot/` | Directory present; physical hardware development intentionally postponed per project rules | No hardware code active in Phase 2. |

---

## 2. FastAPI Availability Root-Cause & Startup Commands

- **Root Cause of `ECONNREFUSED 127.0.0.1:8000/predict/cotton`:** FastAPI is an independent local Python process (`uvicorn`) that was not running when Node.js (`AI_SERVICE_URL=http://127.0.0.1:8000`) attempted inference. Route prefixes (`/predict/cotton`, `/predict/groundnut`, `/v2/predict/{crop}`), host/port (`127.0.0.1:8000`), multipart field name (`file`), and JSON schemas match between `backend/src/integrations/ai/fastapi-ai.client.ts` and `ai-service`.
- **Windows PowerShell Startup Commands:**
  ```powershell
  # 1. Start FastAPI AI Service (V1 default; add $env:ENABLE_V2_RELIABILITY_PIPELINE='true' for V2)
  Push-Location ai-service
  ..\ai-service\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

  # 2. Start Express Backend (add $env:ENABLE_AI_RELIABILITY_V2='true' for V2)
  Push-Location backend
  npm run dev

  # 3. Start React Frontend
  Push-Location frontend
  npm run dev -- --port 5173 --strictPort
  ```

---

## 3. Git Working Tree Summary

- **Staged Member 2 Agricultural Intelligence changes:** `backend/prisma/*`, `backend/src/{controllers,repositories,routes,services,validators}/`, `docs/agricultural-intelligence/*`, `frontend/src/{components/PredictionIntelligencePanel.jsx,services/intelligence.service.js}`, `frontend/tests/intelligence.test.js`.
- **Resolved Unmerged Files:** `frontend/src/pages/DiagnosePage.jsx`, `frontend/src/pages/HistoryPage.jsx`.
- **Modified by Phase 2 Finalization:** `ai-service/app/api/routes.py` (`GET /ready`), `ai-service/tests/test_api_unit.py` (`test_ready_endpoint`).
- **Intentionally Untracked:** Experiment raw/split datasets, `.pt` checkpoints, `.env`, and accidental `less` pager dump `"e 2 field validation and collection readiness\uf022"`.

# E5-B8 — Live Local End-to-End V2 Integration Report

**Date:** 2026-12-25  
**Scope:** Local end-to-end integration validation across `React Frontend -> Express Backend -> FastAPI V2 -> Reliability Pipeline -> PostgreSQL -> Frontend Result`  
**Verdict:** **CONDITIONAL PASS**

---

## 1. Executive Summary

The Smart Crop Health V2 reliability stack was activated locally using process-scoped environment flags (`ENABLE_V2_RELIABILITY_PIPELINE=true` for FastAPI and `ENABLE_AI_RELIABILITY_V2=true` for Express Backend) without modifying `.env` files on disk, training artifacts, thresholds, Prisma schemas, or Member 2 code.

Live end-to-end execution verified:
- **FastAPI V2 Startup & Readiness:** `GET /health` reported `v2_pipeline_ready: true` and `GET /v2/health` reported `enabled: true, ready: true` with `quality_gate: e5b1_v1`, `crop_gate: e5b2_weighted_calibrated_v2`, and `ood: e5a_combined_w050`.
- **Accepted Cotton & Groundnut Predictions:** Both `cotton` and `groundnut` test images completed with HTTP `201`, `status: "COMPLETED"`, `modelVersion: "2.0.0"`, `severity: null`, `gate_status: "ACCEPTED"`, and persisted in PostgreSQL with `recommendations` intact.
- **Live Rejection Paths:** Non-plant (`REJECTED_NON_PLANT`), unsupported other-crop leaf (`REJECTED_UNSUPPORTED_CROP`), and synthetic Gaussian-blurred (`REJECTED_QUALITY`) images returned HTTP `422` with clear error messages and **zero** rejected or fabricated rows persisted in PostgreSQL.
- **Input Validation & Outage Handling:** Unsupported crop (`tomato` -> `400`), invalid MIME/magic bytes (`BMP` -> `400`), oversized upload (`>5 MB` -> `413`), and FastAPI service outage (`503` `SERVICE_UNAVAILABLE` with unchanged DB history) behaved safely.
- **Browser UI Flow (`http://localhost:5173`):** Login, Cotton diagnosis (`Severity: Unavailable`, `Model: cotton_e3a v2.0.0`), Non-plant rejection alert (`Uploaded image was classified as non-plant.`, right panel remaining at `Ready for diagnosis`), and Prediction History (`Unavailable` severity across all rows) worked with **0** console errors.
- **V1 Restoration & Regression:** After stopping V2 daemons and restarting with default flags (OFF), `GET /v2/health` returned `enabled: false, ready: false` and a live Cotton prediction returned HTTP `201` with `modelVersion: "1.0.0"`, `modelName: "cotton_efficientnet_b0"`, and `severity: "HIGH"`.

**Why CONDITIONAL PASS (not unconditional PASS):**
Three edge scenarios—low gate-margin (`7`), post-gate OOD rejection (`8`), and malformed FastAPI response (`12`)—cannot be deterministically triggered by clean, unmodified real test images or an unmodified FastAPI server without altering thresholds or injecting mocks. These three paths remain verified in the isolated FastAPI/Backend test suites (`test_v2_reliability.py` and `ai-reliability-v2.test.ts`), not as live unmodified-image triggers.

---

## 2. Phase 1 — Preflight Inspection

| Check | Outcome | Evidence |
| :--- | :--- | :--- |
| Local `.env` defaults | PASS | `backend/.env` has `PORT=5000`, `API_PREFIX=/api/v1`, `CLIENT_URL=http://localhost:5173`, `AI_PROVIDER=fastapi`, `AI_SERVICE_URL=http://127.0.0.1:8000`; `ENABLE_AI_RELIABILITY_V2` absent (defaults `false`). `ai-service/.env` does not exist (`ENABLE_V2_RELIABILITY_PIPELINE` defaults `false`). |
| PostgreSQL connectivity & schema | PASS | `npx prisma db execute --stdin` succeeded; `predictions` table verified. |
| Manifest test images | PASS | Verified on disk: Cotton (`fusarium_(230).png`), Groundnut (`IMG_8954.JPG`), Other crop (`IMG_5083.JPG`), Non-plant (`environment_0501_0580e940.jpg`). |
| Backend singleton circuit breaker | PASS | Verified per [83_BACKEND_V2_TARGETED_FIX_REPORT.md](file:///C:/Users/Lenovo/smart-crop-health/docs/ai-audit/83_BACKEND_V2_TARGETED_FIX_REPORT.md). |
| V2 severity contract | PASS | V2 predictions return `severity: null`; frontend displays `Unavailable`. |

---

## 3. Phase 2 — Controlled Local V2 Activation

Services were started in isolated background processes with process-scoped V2 flags:
1. **FastAPI (`127.0.0.1:8000`):** `ENABLE_V2_RELIABILITY_PIPELINE=true`
   - `GET /health`:
     ```json
     {"status":"healthy","models_loaded":{"cotton":true,"groundnut":true},"available_crops":["cotton","groundnut"],"device":"cpu","v2_pipeline_ready":true}
     ```
   - `GET /v2/health`:
     ```json
     {"enabled":true,"ready":true,"device":"cpu","model_versions":{"quality_gate":"e5b1_v1","crop_gate":"e5b2_weighted_calibrated_v2","ood":"e5a_combined_w050"}}
     ```
2. **Express Backend (`127.0.0.1:5000`):** `ENABLE_AI_RELIABILITY_V2=true`
   - `GET /api/v1/health`:
     ```json
     {"success":true,"message":"Service is healthy","data":{"status":"healthy",...}}
     ```
3. **React Frontend (`http://localhost:5173`):** `npm run dev -- --port 5173 --strictPort`

---

## 4. Phase 3 & 4 — Live API, Redacted Responses & PostgreSQL Verification

Test account created in local PostgreSQL: `e5b8_live_1798200735@example.com` (farm: `E5B8 Live Farm`).

### Summary of Live API Results

| # | Scenario | HTTP | Observed Response / Key Fields | DB Persistence |
| :- | :--- | :-: | :--- | :--- |
| 1 | Cotton leaf (`fusarium_(230).png`) | `201` | `status: "COMPLETED"`, `predictedDisease: "Cotton - Fusarium Wilt"`, `severity: null`, `modelVersion: "2.0.0"`, `rawResponse.gate_status: "ACCEPTED"` | Persisted (`1` row) |
| 2 | Groundnut leaf (`IMG_8954.JPG`) | `201` | `status: "COMPLETED"`, `predictedDisease: "Groundnut - Rust"`, `severity: null`, `modelVersion: "2.0.0"`, `rawResponse.gate_status: "ACCEPTED"` | Persisted (`2` total rows) |
| 3 | Unsupported crop (`Tomato`) | `400` | `"Unsupported crop type. Supported crops for AI prediction are: cotton, groundnut."` | Not persisted |
| 4 | Non-plant (`environment_0501_0580e940.jpg` for Cotton) | `422` | `"Uploaded image was classified as non-plant."`, `gateStatus: "REJECTED_NON_PLANT"` | Not persisted |
| 5 | Other crop leaf (`IMG_5083.JPG` Chilli for Cotton) | `422` | `"Detected 'other_crop_leaf' instead of expected 'cotton_leaf'."`, `gateStatus: "REJECTED_UNSUPPORTED_CROP"` | Not persisted |
| 6 | Blurry image (Gaussian blur) | `422` | `"Image failed quality gate (blur or lighting out of bounds)."`, `gateStatus: "REJECTED_QUALITY"` | Not persisted |
| 9 | Invalid format (BMP uploaded as PNG/JPEG) | `400` | `"Unsupported image type. Allowed formats: image/jpeg, image/png, image/webp"` | Not persisted |
| 10 | Oversized upload (`>5 MB`) | `413` | `"Uploaded image exceeds the maximum allowed file size"` | Not persisted |
| 11 | FastAPI unavailable (FastAPI stopped) | `503` | `{"success":false,"message":"AI inference service is currently unavailable. Please try again later.","error":{"code":"SERVICE_UNAVAILABLE"}}` | Unchanged (`3 -> 3` rows) |

### Redacted Response Examples

**Outage (`503`):**
```json
{
  "success": false,
  "message": "AI inference service is currently unavailable. Please try again later.",
  "error": {
    "code": "SERVICE_UNAVAILABLE"
  },
  "requestId": "[REDACTED]"
}
```

**PostgreSQL History Verification:**
- After Scenarios `1`–`10` (API script): `GET /api/v1/predictions` returned `count: 2` (`Groundnut - Rust` and `Cotton - Fusarium Wilt`), both with `status: "COMPLETED"` and `severity: null`. Zero rejected/fabricated records existed in `predictions`.
- After Browser Diagnosis (1 additional Cotton prediction) + Scenario `11` (FastAPI outage): `GET /api/v1/predictions?limit=50` showed `history_count_before: 3` -> `history_count_after: 3`.

---

## 5. Phase 5 — Live Browser Verification

Verified by browser subagent against `http://localhost:5173` (host-verified origin: `http://localhost:5173`, blocked origins: `none`):
1. **Login (`/login` -> `/dashboard`):** Signed in as `e5b8_live_1798200735@example.com`; dashboard displayed `Welcome, E5B8 Live Farmer`, `AI: FASTAPI (Ready)`, `API Connected`.
2. **Cotton Diagnosis (`/diagnose`):** Uploaded `cotton_leaf.jpg` under `E5B8 Live Farm` / `Cotton (EfficientNet-B0)`. Rendered `Cotton - Fusarium Wilt`, `Disease Detected`, `Severity: Unavailable`, `Calibrated Model Confidence 100%`, `Source: FASTAPI`, `Model: cotton_e3a v2.0.0`, `Latency: 51 ms`, and `Agricultural Recommendations (2)`.
3. **Non-Plant Rejection (`/diagnose`):** Uploaded `non_plant.jpg` under `Cotton (EfficientNet-B0)`. Rendered alert `Uploaded image was classified as non-plant.`; right panel remained at `Ready for diagnosis` with no disease card rendered.
4. **Prediction History (`/history`):** Loaded cleanly (`Page 1 of 1 (3 total)`), displaying Cotton and Groundnut rows with `Unavailable` severity and full detail panel.
5. **Console Errors:** `0` browser console errors across `/login`, `/dashboard`, `/diagnose`, and `/history`.

---

## 6. Phase 6 — V1 Restoration & Regression Verification

After killing V2 daemons and restarting FastAPI and Express Backend with **default environment flags (V2 OFF)**:
- `GET http://127.0.0.1:8000/health` -> `{"status":"healthy","models_loaded":{"cotton":true,"groundnut":true},"available_crops":["cotton","groundnut"],"device":"cpu","v2_pipeline_ready":false}`
- `GET http://127.0.0.1:8000/v2/health` -> `{"enabled":false,"ready":false,"device":"cpu","model_versions":{}}`
- `POST http://127.0.0.1:5000/api/v1/predictions` (Cotton `fusarium_(230).png`) -> HTTP `201`:
  - `status: "COMPLETED"`
  - `predictedDisease: "Cotton - Fusarium Wilt"`
  - `confidence: 0.9998`
  - `severity: "HIGH"`
  - `modelName: "cotton_efficientnet_b0"`
  - `modelVersion: "1.0.0"`
  - `recommendations`: 2 items (`TREATMENT` / `IRRIGATION`)
- `backend/.env` (`ENABLE_AI_RELIABILITY_V2` absent) and `ai-service/.env` (absent) confirmed untouched after all temporary daemons were stopped.

---

## 7. Remaining Limitations

1. **Scenarios 7, 8, and 12 in Live Mode:** Low gate-margin (`7`), post-gate OOD rejection (`8`), and malformed FastAPI response (`12`) were not triggered with unmodified real images/live FastAPI in this run; they are covered by `ai-service/tests/test_v2_reliability.py` and `backend/tests/unit/ai-reliability-v2.test.ts`.
2. **In-Memory Circuit Breaker Scope:** The backend circuit breaker is a process-local singleton and is not shared across multiple Node.js worker processes or replicas.
3. **V2 Severity Remains `null`:** By design for E5-B8, V2 predictions return `severity: null` (displayed as `Unavailable` in the React UI) until Member 2's severity integration is scoped for V2.
4. **Local Test Artifacts:** A test user (`e5b8_live_1798200735@example.com`), farm (`E5B8 Live Farm`), and 4 test prediction rows remain in the local development PostgreSQL database.

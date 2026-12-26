# E5-B7.1 Backend V2 Reliability Integration Design

**Date:** 2026-12-25  
**Scope:** Design-only integration between Node.js/Express `backend/` and FastAPI `/v2/predict/{crop}`  
**Status:** Design Only — No backend, frontend, Prisma, Member 2, or AI service files modified.

---

## 1. Architecture Diagram

```text
Frontend (DiagnosePage.jsx)
   │  POST /api/v1/predictions (unchanged v1) OR /api/v2/predictions (or v1 flag-gated)
   ▼
Express Backend (prediction.controller.ts -> prediction.service.ts)
   │  1. Auth, farm/crop ownership, storage.read()
   │  2. Check ENABLE_AI_RELIABILITY_V2 (default: false)
   ├──[false]──> FastApiAiClient -> POST /predict/{crop} (v1 preserved)
   └──[true]───> FastApiV2AiClient -> POST /v2/predict/{crop}
                    │
                    ├──[ACCEPTED]───> Persist Prediction (COMPLETED, predictedDisease != null, rawResponse=v2)
                    ├──[REJECTED_*]─> Do NOT fabricate disease (predictedDisease=null, status=FAILED or 422)
                    └──[503/504/err]> Fail cleanly before/without corrupting DB records
```

---

## 2. Files Requiring Modification During Future Implementation

| File | Planned Change | Preserves v1 / Member 2? |
| :--- | :--- | :---: |
| [backend/src/config/env.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/config/env.ts) | Add `ENABLE_AI_RELIABILITY_V2: booleanOrStringSchema.default(false)` and `AI_CIRCUIT_BREAKER_THRESHOLD` | Yes |
| [backend/src/integrations/ai/ai.types.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/integrations/ai/ai.types.ts) | Add `fastApiV2ResponseSchema` (Zod) + optional `gateStatus`, `detectedCrop`, `rejectionReason`, `requiresExpertReview` on `AiInferenceResult` | Yes |
| [backend/src/integrations/ai/fastapi-ai.client.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/integrations/ai/fastapi-ai.client.ts) | Add `predictDiseaseV2()` calling `POST /v2/predict/${crop}` and `checkHealthV2()` calling `GET /v2/health`; preserve `predictDisease()` v1 untouched | Yes |
| [backend/src/integrations/ai/index.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/integrations/ai/index.ts) | Route to v2 client method when `ENABLE_AI_RELIABILITY_V2=true` | Yes |
| [backend/src/services/prediction.service.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/services/prediction.service.ts) | Handle `ACCEPTED` vs `REJECTED_*` cleanly without fabricating disease predictions or corrupting prediction history | Yes |
| [backend/.env.example](file:///c:/Users/Lenovo/smart-crop-health/backend/.env.example) | Document `ENABLE_AI_RELIABILITY_V2=false` | Yes |

*(Member 2's severity and agricultural recommendation modules remain completely independent and untouched.)*

---

## 3. Core Design Decisions

1. **Feature Flag & Rollback (`ENABLE_AI_RELIABILITY_V2=false`):**
   - When `false` (default), backend calls `POST /predict/{crop}` (v1) with `fastApiCropResponseSchema` — 100% identical to current production.
   - Rollback: set `ENABLE_AI_RELIABILITY_V2=false` and restart backend (instant revert, zero DB migration needed).
2. **Prisma & Prediction History Compatibility (`backend/prisma/schema.prisma`):**
   - Existing `Prediction` table (`lines 242–273`) already has nullable `predictedDisease`, `isHealthy`, `confidence`, `severity`, `errorMessage`, and `rawResponse Json?`.
   - **ACCEPTED:** Saved with `status = "COMPLETED"`, `predictedDisease`, `confidence`, and full v2 payload in `rawResponse`.
   - **REJECTED (`REJECTED_QUALITY`, `REJECTED_LOW_GATE_MARGIN`, `REJECTED_NON_PLANT`, `REJECTED_UNSUPPORTED_CROP`, `REJECTED_OOD`):** Never fabricates a disease label (`predictedDisease: null`, `isHealthy: null`, `confidence: null`, `severity: null`, `recommendations: []`). Either returns HTTP `422` with structured `rejectionReason` (recommended for `DiagnosePage.jsx` `formatPredictionError` compatibility without polluting farmer disease history) or persists with `status = "FAILED"`, `errorMessage = rejection_reason`, and `rawResponse = v2Payload`.
3. **Timeout, Concurrency, Retries & Circuit Breaker:**
   - **Timeout:** Reuse `AI_SERVICE_TIMEOUT_MS` (default `15000 ms`) via `AbortSignal.timeout(this.timeoutMs)`.
   - **No Retries on Deterministic Rejections:** `400`, `413`, `415`, `422`, and `200 REJECTED_*` are **never** retried. Only idempotent `GET /v2/health` or transient `503` connection resets may use optional 1-retry backoff (disabled by default for uploads).
   - **Circuit Breaker:** Simple in-memory consecutive-failure counter (`>= 5` consecutive `503`/network errors opens circuit for `30s`, returning `AppError.aiServiceUnavailable` without hanging DB transactions).
   - **DB Failure Isolation:** AI inference runs **before** `createPredictionRecord(...)` (`prediction.service.ts` lines 112–144), so AI `503`/`504` errors never write partial/corrupted `Prediction` rows.
4. **Independence of Confidence, Severity & Recommendations:**
   - Classifier `confidence` is calibrated probability only; Member 2's severity and agricultural recommendation logic remain separate and are never invoked on rejected images.
5. **Backward-Compatible Frontend Behavior (`DiagnosePage.jsx`):**
   - `DiagnosePage.jsx` (`lines 25–44`) already displays `err.message` for `400`/`422`/`503`/`504` and renders `prediction` fields safely for `ACCEPTED` responses.

---

## 4. Verdict for Backend Integration

- **Verdict:** **CONDITIONAL GO** for backend v2 integration behind `ENABLE_AI_RELIABILITY_V2=false`, subject to implementing the Zod v2 schema, zero-retry rule on `REJECTED_*`, and passing all test cases in Report 78. **Do not enable in production until AI model dataset gaps (`soil_ground`, `unknown_disease`) are resolved.**

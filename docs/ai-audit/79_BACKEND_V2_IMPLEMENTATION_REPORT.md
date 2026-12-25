# E5-B7.2 Backend V2 Reliability Integration Implementation Report

**Date:** 2026-12-25  
**Scope:** Backend & minimal frontend error-handling integration for FastAPI `/v2/predict/{crop}` behind `ENABLE_AI_RELIABILITY_V2=false`  
**Status:** Implemented & Tested (Flag Disabled by Default — Not Enabled in Production)

---

## 1. Files Created & Modified

| File | Action | Purpose |
| :--- | :---: | :--- |
| [backend/src/config/env.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/config/env.ts) | Modified | Added `ENABLE_AI_RELIABILITY_V2` (default `false`) and `AI_CIRCUIT_BREAKER_THRESHOLD` (default `5`) |
| [backend/.env.example](file:///c:/Users/Lenovo/smart-crop-health/backend/.env.example) | Modified | Documented `ENABLE_AI_RELIABILITY_V2=false` |
| [backend/src/errors/AppError.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/errors/AppError.ts) | Modified | Added `AppError.unprocessableEntity(message, details)` (`422`) for clean AI gate rejections |
| [backend/src/integrations/ai/ai.types.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/integrations/ai/ai.types.ts) | Modified | Added `gateStatusSchema`, `fastApiV2ResponseSchema` (with `.superRefine` rejecting contradictory `ACCEPTED`/`REJECTED` payloads), and optional `predictDiseaseV2` |
| [backend/src/integrations/ai/fastapi-ai.client.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/integrations/ai/fastapi-ai.client.ts) | Modified | Implemented `predictDiseaseV2()` with zero retries on deterministic rejections, `422` mapping on `REJECTED_*`, `502`/`503`/`504` error handling, and in-memory circuit breaker; preserved v1 `predictDisease()` untouched |
| [backend/src/integrations/ai/index.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/integrations/ai/index.ts) | Modified | Passed `circuitBreakerThreshold: env.AI_CIRCUIT_BREAKER_THRESHOLD` into `FastApiAiClient` |
| [backend/src/services/ai.service.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/services/ai.service.ts) | Modified | Routed `runDiseaseInference()` to `predictDiseaseV2()` when `ENABLE_AI_RELIABILITY_V2=true` and v1 `predictDisease()` when `false` |
| [frontend/src/pages/DiagnosePage.jsx](file:///c:/Users/Lenovo/smart-crop-health/frontend/src/pages/DiagnosePage.jsx) | Modified | Added `case 422:` in `formatPredictionError()` so rejected v2 uploads display the gate rejection reason without appearing as a diagnosis |
| [backend/tests/unit/ai-reliability-v2.test.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/tests/unit/ai-reliability-v2.test.ts) | Created | 8 unit tests covering flag behavior, v2 Cotton/Groundnut `ACCEPTED`, all `REJECTED_*` statuses, contradictory Zod payloads, `400`/`413`/`415`/`503`/`504`, zero retries, and circuit breaker |

---

## 2. Contract, Retry, DB & Member 2 Verification

- **Zod Contract:** `fastApiV2ResponseSchema` enforces `ACCEPTED => success === true && disease_prediction !== null` and `REJECTED_* / INTERNAL_ERROR => success === false && disease_prediction === null`. Contradictory responses fail Zod validation and return `502`.
- **Retry & Timeout Behavior:** `predictDiseaseV2()` uses `AbortSignal.timeout(this.timeoutMs)` and performs **zero retries** on deterministic rejections (`400`, `413`, `415`, `200 REJECTED_*`, malformed JSON). Consecutive network/`503`/`504` failures trip the circuit breaker (`503`).
- **Database Behavior:** Because `runDiseaseInference()` executes before `createPredictionRecord()` in `prediction.service.ts`, rejected (`422`) and failed (`502`/`503`/`504`) calls never create `COMPLETED` or partial/fabricated `Prediction` rows. Existing Prisma schema and prediction history remain unchanged.
- **Member 2 Ownership:** Member 2's severity and agricultural recommendation files were not modified; rejected images never invoke severity or recommendation generation.

---

## 3. Known Limitations

- Frontend `DiagnosePage.jsx` `case 422:` was verified via Vite production build (`npm run build`) and code inspection; no new browser E2E test was added for `DiagnosePage.jsx`.
- Live end-to-end HTTP testing against a running FastAPI `/v2` server was not executed in `vitest` (`globalThis.fetch` was mocked in `ai-reliability-v2.test.ts`).

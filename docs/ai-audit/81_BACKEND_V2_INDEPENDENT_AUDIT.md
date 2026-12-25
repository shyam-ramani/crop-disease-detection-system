# E5-B7.3 Independent Backend V2 Integration Audit

**Date:** 2026-12-25  
**Audit Type:** Read-Only Independent Audit of E5-B7.2 (`backend/` & `frontend/`)  
**Inspected Files:**
- [backend/src/config/env.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/config/env.ts)
- [backend/src/errors/AppError.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/errors/AppError.ts)
- [backend/src/integrations/ai/ai.types.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/integrations/ai/ai.types.ts)
- [backend/src/integrations/ai/fastapi-ai.client.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/integrations/ai/fastapi-ai.client.ts)
- [backend/src/integrations/ai/index.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/integrations/ai/index.ts)
- [backend/src/services/ai.service.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/services/ai.service.ts)
- [backend/src/services/prediction.service.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/services/prediction.service.ts)
- [backend/prisma/schema.prisma](file:///c:/Users/Lenovo/smart-crop-health/backend/prisma/schema.prisma)
- [frontend/src/pages/DiagnosePage.jsx](file:///c:/Users/Lenovo/smart-crop-health/frontend/src/pages/DiagnosePage.jsx)
- [backend/tests/unit/ai-reliability-v2.test.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/tests/unit/ai-reliability-v2.test.ts)

---

## 1. Findings (Classified by Severity)

### HIGH — Circuit Breaker State Is Per-Instance Instead of Shared Across Requests
- **Location:** `backend/src/integrations/ai/index.ts` (lines 7–23), `backend/src/services/ai.service.ts` (line 19), `backend/src/integrations/ai/fastapi-ai.client.ts` (lines 108–109).
- **Evidence:** `runDiseaseInference()` defaults to `client = createAiClient()`, which instantiates `new FastApiAiClient(...)` on **every request**. Because `consecutiveFailures` and `circuitOpenUntilMs` are instance fields (`lines 108–109`), the circuit breaker only works when a caller reuses the same `FastApiAiClient` instance (as in `ai-reliability-v2.test.ts` test #8) and **never accumulates failures across separate Express HTTP requests**.
- **Fix Needed (Future):** Cache a shared `FastApiAiClient` singleton (keyed by config) or store circuit-breaker state in module-level/shared state.

### MEDIUM — `predictDiseaseV2()` Maps Calibrated Confidence to `DiseaseSeverity`
- **Location:** `backend/src/integrations/ai/fastapi-ai.client.ts` (lines 32–37, 257).
- **Evidence:** Inherited from v1, `predictDiseaseV2()` sets `severity: inferSeverity(isHealthy, pred.confidence)` (`>= 0.9 -> HIGH`, `>= 0.7 -> MEDIUM`, `< 0.7 -> LOW`), which derives disease severity from calibrated model probability rather than symptom severity. (Member 2's separate severity/recommendation implementation remains untouched.)

### LOW — `ai.service.ts` Logs `lowConfidence` from Top-Level `rawResponse.low_confidence`
- **Location:** `backend/src/services/ai.service.ts` (line 32).
- **Evidence:** `lowConfidence: Boolean(result.rawResponse.low_confidence)` reads the top-level v1 key; in v2 responses, `low_confidence` is nested under `rawResponse.disease_prediction.low_confidence`, so structured logs emit `lowConfidence: false` for v2 calls (functional `recommendations` and `requires_expert_review` are unaffected).

### INFORMATIONAL — Mocked HTTP & No Browser E2E Coverage
- **Evidence:** `ai-reliability-v2.test.ts` (`8/8`) mocks `globalThis.fetch`; live FastAPI `/v2/predict/{crop}` ↔ Express HTTP integration and browser `DiagnosePage.jsx` 422 UI rendering have not yet been executed end-to-end.

---

## 2. Verified Passing Areas

- **Zod Contract & No Fabricated Predictions (`ai.types.ts`):** `fastApiV2ResponseSchema.superRefine` strictly enforces `ACCEPTED => success && disease_prediction !== null` and `REJECTED_* / INTERNAL_ERROR => !success && disease_prediction === null`.
- **Zero Retries & HTTP Status Mapping (`fastapi-ai.client.ts`):** Deterministic rejections (`400`, `413`, `415`, `200 REJECTED_*`, `INTERNAL_ERROR`, malformed JSON) execute `fetch` once (`0` retries) and map to `400`/`413`/`415`/`422`/`502`. `TimeoutError`/`AbortError` maps to `504`, `503`/network errors map to `503`.
- **Feature Flag & DB Safety:** `ENABLE_AI_RELIABILITY_V2=false` by default; `runDiseaseInference()` executes before `createPredictionRecord()`, so rejections/failures never write `COMPLETED` or partial `Prediction` rows.
- **V1 Regression & Member 2 Ownership:** All `101` existing backend tests, `4` frontend tests, TypeScript check, and Vite build pass untouched.

---

## 3. Final Verdict: **CONDITIONAL PASS**

- **PASS** on Zod contract safety, zero-retry rejection handling, DB integrity, v1 backward compatibility, and `109/109` backend + `4/4` frontend tests.
- **CONDITIONAL** on fixing the **HIGH** per-request `FastApiAiClient` instantiation so the circuit breaker persists across Express requests, decoupling `inferSeverity()` in v2 (`MEDIUM`), and running a live Express ↔ FastAPI `/v2` integration test before enabling `ENABLE_AI_RELIABILITY_V2=true`.

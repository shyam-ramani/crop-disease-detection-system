# E5-B7.1 Backend V2 Integration Test Matrix

**Date:** 2026-12-25  
**Scope:** Required Vitest / Supertest test suite for future E5-B7.2 implementation.

---

## Test Matrix (16 Scenarios)

| # | Test Scenario | Flag (`V2`) | Expected Upstream Call | Expected Backend HTTP & Behavior |
| :-: | :--- | :---: | :--- | :--- |
| 1 | **V1 regression (Cotton/Groundnut)** | `false` | `POST /predict/{crop}` | `201 Created`, exact v1 `Prediction` & `rawResponse` |
| 2 | **Flag disabled ignores v2** | `false` | Never calls `/v2/predict/*` | Existing v1 flow untouched |
| 3 | **V2 accepted Cotton prediction** | `true` | `POST /v2/predict/cotton` -> `ACCEPTED` | `201 Created`, `predictedDisease` populated, `rawResponse.gate_status === "ACCEPTED"` |
| 4 | **V2 accepted Groundnut prediction** | `true` | `POST /v2/predict/groundnut` -> `ACCEPTED` | `201 Created`, `predictedDisease` populated |
| 5 | **V2 `REJECTED_QUALITY`** | `true` | `POST /v2/predict/*` -> `REJECTED_QUALITY` | `422`, no disease label, **0 retries**, no `COMPLETED` DB row |
| 6 | **V2 `REJECTED_LOW_GATE_MARGIN`** | `true` | `POST /v2/predict/*` -> `REJECTED_LOW_GATE_MARGIN` | `422`, `requires_expert_review` surfaced, **0 retries** |
| 7 | **V2 `REJECTED_NON_PLANT`** | `true` | `POST /v2/predict/*` -> `REJECTED_NON_PLANT` | `422`, non-plant message, **0 retries** |
| 8 | **V2 `REJECTED_UNSUPPORTED_CROP`** | `true` | `POST /v2/predict/*` -> `REJECTED_UNSUPPORTED_CROP` | `422`, crop mismatch message, **0 retries** |
| 9 | **V2 `REJECTED_OOD`** | `true` | `POST /v2/predict/*` -> `REJECTED_OOD` | `422`, safe abstention message, **0 retries** |
| 10 | **V2 `INTERNAL_ERROR` / fabricated-field guard** | `true` | `REJECTED_*` with unexpected non-null `disease_prediction` or `INTERNAL_ERROR` | `502` (`AppError.externalService`), fails closed |
| 11 | **Malformed AI JSON / Zod failure** | `true` | Invalid JSON or schema mismatch | `502` (`AppError.externalService`), no DB write |
| 12 | **AI service unavailable (`503` / ECONNREFUSED)** | `true` | `503` or network error | `503` (`AppError.aiServiceUnavailable`), no DB write; circuit breaker opens after threshold |
| 13 | **AI service timeout** | `true` | `AbortSignal.timeout` (`TimeoutError`) | `504` (`AppError.gatewayTimeout`), no DB write |
| 14 | **Invalid image upload (`400`/`413`/`415`)** | `true` | `400`/`413`/`415` | Propagates `400`/`413`/`415`, **0 retries** |
| 15 | **Database failure after AI `ACCEPTED`** | `true` | `createPredictionRecord` throws | Transaction/error propagates `500`; no corrupt partial `Prediction` row |
| 16 | **Prediction history & frontend compatibility** | `true` | `GET /api/v1/predictions` + `DiagnosePage` handling | Existing history rows & `DiagnosePage.jsx` error/success rendering remain compatible |

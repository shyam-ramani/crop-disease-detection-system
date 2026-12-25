# E5-B7.2 Backend V2 Test Report

**Date:** 2026-12-25

---

## 1. Exact Test & Build Results

| Check | Command | Exact Result |
| :--- | :--- | :--- |
| **Backend TypeScript Check** | `backend: npm run typecheck` (`tsc --noEmit`) | **0 errors** |
| **Backend Full Test Suite** | `backend: npm test` (`vitest run`) | **`23` test files passed, `109` tests passed** (`101` v1/integration + `8` new v2 tests) |
| **Frontend Test Suite** | `frontend: npm test` (`node --test tests/*.test.js`) | **`4` tests passed (`1` suite)** |
| **Frontend Production Build** | `frontend: npm run build` (`vite build`) | **Built cleanly in `5.93s`** (`2,259` modules) |

---

## 2. V1 Regression & V2 Coverage Summary

- **V1 Regression (`101/101` Passed):** All existing unit and integration tests (`ai-integration.test.ts` `10/10`, `predictions.test.ts` `7/7`, `e2e-flow.test.ts` `1/1`, `env.test.ts` `8/8`, etc.) passed without modification.
- **V2 Reliability Tests (`ai-reliability-v2.test.ts`, `8/8` Passed):**
  1. Default `ENABLE_AI_RELIABILITY_V2=false` routes to v1 `predictDisease()`.
  2. `ENABLE_AI_RELIABILITY_V2=true` routes to `POST /v2/predict/cotton`.
  3. Groundnut `ACCEPTED` maps cleanly via `POST /v2/predict/groundnut`.
  4. All 5 deterministic rejections (`REJECTED_QUALITY`, `REJECTED_LOW_GATE_MARGIN`, `REJECTED_NON_PLANT`, `REJECTED_UNSUPPORTED_CROP`, `REJECTED_OOD`) throw `422` with `0` retries and no disease label.
  5. Contradictory Zod payloads (`ACCEPTED` with `null` disease, or `REJECTED` with fabricated disease) fail validation and return `502`.
  6. `INTERNAL_ERROR` and invalid JSON map to `502` with `0` retries.
  7. `400`, `413`, `415`, `503`, and `TimeoutError` (`504`) map safely with `0` retries.
  8. Circuit breaker opens after consecutive failures and short-circuits subsequent calls with `503`.

---

## 3. Final Verdict

- **Verdict:** **PASS** *(for isolated backend v2 integration behind `ENABLE_AI_RELIABILITY_V2=false`; all 109 backend tests, 4 frontend tests, TypeScript check, and Vite build pass; not enabled in production)*.

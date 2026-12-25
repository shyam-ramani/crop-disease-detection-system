# E5-B7.3 Independent Backend & Frontend Test Report

**Date:** 2026-12-25  
**Audit Type:** Read-Only Independent Verification

---

## 1. Exact Command Results

| Suite | Exact Result | Notes |
| :--- | :--- | :--- |
| **Backend `npm run typecheck`** (`tsc --noEmit`) | **0 errors** | Clean TypeScript compilation |
| **Backend `npm test`** (`vitest run`) | **`23` files passed, `109` tests passed** (`2.81s`) | `101` v1/integration + `8` mocked-fetch v2 unit tests (`ai-reliability-v2.test.ts`) |
| **Frontend `npm test`** (`node --test tests/*.test.js`) | **`4` tests passed (`1` suite)** | API client unit tests |
| **Frontend `npm run build`** (`vite build`) | **Built cleanly in `439ms`** (`2,259` modules) | Includes `DiagnosePage.jsx` `case 422:` |

## 2. Coverage Boundary Note
- `ai-reliability-v2.test.ts` uses mocked `globalThis.fetch`; live Express ↔ FastAPI `/v2` HTTP roundtrip and browser E2E `DiagnosePage.jsx` `422` rendering were not executed in this read-only audit.

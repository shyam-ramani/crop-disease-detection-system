# E5-B7.4 Targeted Backend V2 Reliability Fix Report

**Date:** 2026-12-25  
**Scope:** Narrowly scoped fixes for Findings 1 (HIGH), 2 (MEDIUM), and 3 (LOW) from [81_BACKEND_V2_INDEPENDENT_AUDIT.md](file:///c:/Users/Lenovo/smart-crop-health/docs/ai-audit/81_BACKEND_V2_INDEPENDENT_AUDIT.md).

---

## 1. Root Causes & Fixes Implemented

### Finding 1 (HIGH) — Process-Level Shared Circuit Breaker
- **Root Cause:** `createAiClient()` in [backend/src/integrations/ai/index.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/integrations/ai/index.ts) instantiated `new FastApiAiClient(...)` on every `runDiseaseInference()` call, isolating `consecutiveFailures` and `circuitOpenUntilMs` per request.
- **Fix:** Cached a process-level singleton `FastApiAiClient` in `createAiClient()` keyed by `(AI_SERVICE_URL, AI_SERVICE_API_KEY, AI_SERVICE_TIMEOUT_MS, AI_CIRCUIT_BREAKER_THRESHOLD)`, and exported `resetAiClientCache()` for isolated test cleanup.
- **Limitation:** An in-memory circuit breaker is shared across requests within **one Node.js process**; multi-process clusters or separate container replicas do not share circuit state without an external store (e.g., Redis).

### Finding 2 (MEDIUM) — Remove Confidence-Based Severity from V2
- **Root Cause:** `predictDiseaseV2()` in [backend/src/integrations/ai/fastapi-ai.client.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/integrations/ai/fastapi-ai.client.ts) called `inferSeverity(isHealthy, pred.confidence)`, deriving disease severity from calibrated probability.
- **Fix:**
  - Updated `AiInferenceResult.severity` to `DiseaseSeverity | null` in [backend/src/integrations/ai/ai.types.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/integrations/ai/ai.types.ts) (matching Prisma's nullable `Prediction.severity`, zero migrations needed).
  - Set `severity: null` in `predictDiseaseV2()` (representing unavailable severity cleanly regardless of confidence), while leaving v1 `predictDisease()` `inferSeverity()` and Member 2's severity/recommendation modules completely untouched.
  - Updated [frontend/src/pages/DiagnosePage.jsx](file:///c:/Users/Lenovo/smart-crop-health/frontend/src/pages/DiagnosePage.jsx) and [frontend/src/pages/HistoryPage.jsx](file:///c:/Users/Lenovo/smart-crop-health/frontend/src/pages/HistoryPage.jsx) to render `severity ?? "Unavailable"` when `severity` is `null`.

### Finding 3 (LOW) — V2 Structured Logging
- **Root Cause:** `runDiseaseInference()` in [backend/src/services/ai.service.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/services/ai.service.ts) read `rawResponse.low_confidence` at the top level instead of `rawResponse.disease_prediction.low_confidence` for v2.
- **Fix:** Added `extractLowConfidenceFlag(rawResponse)` checking `rawResponse.disease_prediction.low_confidence` first and falling back to `rawResponse.low_confidence` safely (`false` when absent or `null`).

---

## 2. Files Modified / Created

- [backend/src/integrations/ai/index.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/integrations/ai/index.ts)
- [backend/src/integrations/ai/ai.types.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/integrations/ai/ai.types.ts)
- [backend/src/integrations/ai/fastapi-ai.client.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/integrations/ai/fastapi-ai.client.ts)
- [backend/src/services/ai.service.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/services/ai.service.ts)
- [frontend/src/pages/DiagnosePage.jsx](file:///c:/Users/Lenovo/smart-crop-health/frontend/src/pages/DiagnosePage.jsx)
- [frontend/src/pages/HistoryPage.jsx](file:///c:/Users/Lenovo/smart-crop-health/frontend/src/pages/HistoryPage.jsx)
- [backend/tests/unit/ai-reliability-v2-fixes.test.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/tests/unit/ai-reliability-v2-fixes.test.ts) *(new)*

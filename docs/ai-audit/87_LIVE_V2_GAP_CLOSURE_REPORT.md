# E5-B8.1 — Targeted Live V2 Integration Gap Closure Report

**Date:** 2026-12-25  
**Scope:** Close the three unverified scenarios from [85_LIVE_V2_E2E_INTEGRATION_REPORT.md](file:///C:/Users/Lenovo/smart-crop-health/docs/ai-audit/85_LIVE_V2_E2E_INTEGRATION_REPORT.md) and [86_LIVE_V2_E2E_TEST_REPORT.md](file:///C:/Users/Lenovo/smart-crop-health/docs/ai-audit/86_LIVE_V2_E2E_TEST_REPORT.md), plus verify shared circuit-breaker accumulation/open/recovery and V1 restoration.  
**Verdict:** **PASS**

---

## 1. Executive Summary

All three previously unverified scenarios from E5-B8 and the shared circuit-breaker check were verified end-to-end without modifying any production source code, `.env` defaults, model artifacts, thresholds, datasets, Member 2 modules, or Prisma schema:

1. **Scenario 1 — Low Gate-Margin Rejection (Genuinely Live):** Using manifest-verified image `ml\experiments\e5b2\data\splits\val\non_plant\other_objects\other_objects_0644_0064c795.jpg` (`gate_manifest.csv`, `split=val`), the live `Express -> FastAPI V2` path returned HTTP `422` (`VALIDATION_ERROR`), `gateStatus: "REJECTED_LOW_GATE_MARGIN"`, `detectedCrop: "uncertain"`, message `"Ambiguous crop/leaf gate prediction (margin 0.1715 < 0.30)."`, null disease prediction, and zero PostgreSQL writes (`4 -> 4`).
2. **Scenario 2 — Post-Gate OOD Rejection (Genuinely Live):** Using manifest-verified supported-crop image `ml\datasets\raw\groundnut\mendeley_10361\extracted\Dataset of groundnut plant leaf images for classification and detection\Raw_Data\late leaf spot\IMG_5507.JPG` (`ml/experiments/e1/data/groundnut/metadata.csv`, `split=test`), the image passed the quality gate (`laplacian_var: 129.12`, `mean_luma: 142.62`) and crop gate (`detected_crop: "groundnut_leaf"`, `gate_confidence: 0.9234`, `gate_margin: 0.8475 >= 0.30`), reached Groundnut E4 + OOD detection (`combined_score: 1.7265 > 1.2783`), and was rejected live via `Express -> FastAPI V2` with HTTP `422` (`VALIDATION_ERROR`), `gateStatus: "REJECTED_OOD"`, `detectedCrop: "groundnut_leaf"`, null disease prediction, and zero PostgreSQL writes (`4 -> 4`).
3. **Scenario 3 — Malformed FastAPI Responses & Non-Tripping 422s (Controlled Test Stub):** Against a temporary HTTP stub server on `127.0.0.1:8011` (`AI_SERVICE_URL=http://127.0.0.1:8011`), Express returned HTTP `502` (`EXTERNAL_SERVICE_ERROR`) with zero fabricated disease labels and zero PostgreSQL writes (`4 -> 4`) for all five malformed/unexpected cases (`invalid_json`, `missing_fields`, `ACCEPTED` with `disease_prediction: null`, `REJECTED_OOD` with non-null `disease_prediction`, and HTTP `500`). Six consecutive deterministic `REJECTED_OOD` (`422`) responses did not trip the circuit breaker.
4. **Additional Check — Shared Circuit Breaker (Controlled Test Stub):** Five separate Express `POST /api/v1/predictions` requests hitting stub `503` accumulated in the shared `FastApiAiClient` singleton. Request #6 (even after switching the stub to `accepted`) was short-circuited with HTTP `503` (`"AI reliability service circuit breaker is open. Please try again shortly."`) and `history_count: 4`. After waiting `31s` (`circuitResetMs = 30_000` ms), Request #7 recovered cleanly with HTTP `201` (`status: "COMPLETED"`, `history_count: 5`).
5. **V1 Restoration & Regression (Genuinely Live):** After stopping all test daemons and restarting FastAPI and Express with default flags (OFF), `GET /v2/health` returned `enabled: false, ready: false`, and a live Cotton prediction returned HTTP `201` with `modelVersion: "1.0.0"`, `modelName: "cotton_efficientnet_b0"`, and `severity: "HIGH"`.

---

## 2. Environment Flag Audit & Restoration

- **Original `.env` state:** `backend/.env` did not define `ENABLE_AI_RELIABILITY_V2` (defaults to `false`); `ai-service/.env` did not exist (`ENABLE_V2_RELIABILITY_PIPELINE` defaults to `false`).
- **Controlled test session:** Flags were passed exclusively in process-scoped PowerShell environment variables (`$env:ENABLE_V2_RELIABILITY_PIPELINE='true'`, `$env:ENABLE_AI_RELIABILITY_V2='true'`, and `$env:AI_SERVICE_URL='http://127.0.0.1:8011'` for the stub phase).
- **Post-test state:** Verified `Select-String -Path backend\.env -Pattern "ENABLE_AI_RELIABILITY_V2"` returned empty and `Test-Path ai-service\.env` returned `False`. All temporary background daemons were stopped cleanly.

---

## 3. Scenario Details

### 3.1 Scenario 1 — Low Gate-Margin Rejection (Genuinely Live)
- **Fixture:** `ml\experiments\e5b2\data\splits\val\non_plant\other_objects\other_objects_0644_0064c795.jpg` (from `ml/experiments/e5b2/data/gate_manifest.csv`, `split=val`, `gate_class=non_plant`).
- **Independent Calibration Verification:** Direct pipeline execution confirmed `predicted_class: "uncertain"`, `confidence: 0.5478`, `margin: 0.1715 < 0.30` -> `REJECTED_LOW_GATE_MARGIN`.
- **Live Express -> FastAPI V2 Response (`422`):**
  ```json
  {
    "success": false,
    "message": "Ambiguous crop/leaf gate prediction (margin 0.1715 < 0.30).",
    "error": {
      "code": "VALIDATION_ERROR",
      "details": {
        "gateStatus": "REJECTED_LOW_GATE_MARGIN",
        "detectedCrop": "uncertain",
        "requiresExpertReview": true
      }
    },
    "requestId": "[REDACTED]"
  }
  ```
- **DB Row Count:** `4 -> 4` (zero writes).

### 3.2 Scenario 2 — Post-Gate OOD Rejection (Genuinely Live)
- **Fixture:** `ml\datasets\raw\groundnut\mendeley_10361\extracted\Dataset of groundnut plant leaf images for classification and detection\Raw_Data\late leaf spot\IMG_5507.JPG` (from `ml/experiments/e1/data/groundnut/metadata.csv`, `split=test`, `source_dataset=groundnut_mendeley_10361`).
- **Stage Verification:**
  - Quality Gate: `passed: true` (`laplacian_var: 129.12 >= 57.95`, `mean_luma: 142.62` within `[35.0, 225.0]`).
  - Crop Gate: `detected_crop: "groundnut_leaf"`, `gate_confidence: 0.9234`, `gate_margin: 0.8475 >= 0.30`.
  - Disease + OOD Stage: `ood_metrics.energy_t: -3.82`, `mahalanobis: 3566.4124`, `combined_score: 1.7265 > 1.2783`, `rejected: true`.
- **Live Express -> FastAPI V2 Response (`422`):**
  ```json
  {
    "success": false,
    "message": "Input flagged as out-of-distribution (score 1.7265 > 1.2783).",
    "error": {
      "code": "VALIDATION_ERROR",
      "details": {
        "gateStatus": "REJECTED_OOD",
        "detectedCrop": "groundnut_leaf",
        "requiresExpertReview": true
      }
    },
    "requestId": "[REDACTED]"
  }
  ```
- **DB Row Count:** `4 -> 4` (zero writes).

### 3.3 Scenario 3 — Malformed FastAPI Response (Controlled HTTP Stub)
- **Setup:** Temporary Python HTTP stub on `127.0.0.1:8011`; unmodified Express Backend started with `ENABLE_AI_RELIABILITY_V2=true` and `AI_SERVICE_URL=http://127.0.0.1:8011`.
- **Observed Results:**
  - `invalid_json` (`{not-valid-json`): HTTP `502` (`EXTERNAL_SERVICE_ERROR`), `"AI inference service returned an invalid response."`, DB `4 -> 4`.
  - `missing_fields` (`{"success": true, "crop": "cotton"}`): HTTP `502` (`EXTERNAL_SERVICE_ERROR`), `"AI inference service returned a malformed v2 response."`, DB `4 -> 4`.
  - `contradictory_accepted_null` (`ACCEPTED` + `disease_prediction: null`): HTTP `502` (`EXTERNAL_SERVICE_ERROR`), `"AI inference service returned a malformed v2 response."`, DB `4 -> 4`.
  - `contradictory_rejected_with_disease` (`REJECTED_OOD` + non-null `disease_prediction`): HTTP `502` (`EXTERNAL_SERVICE_ERROR`), `"AI inference service returned a malformed v2 response."`, DB `4 -> 4`.
  - `unexpected_500` (HTTP `500` `{"detail": "Internal error"}`): HTTP `502` (`EXTERNAL_SERVICE_ERROR`), `"AI reliability service failed to process the image."`, DB `4 -> 4`.
  - `deterministic_422_ood` (6 consecutive `REJECTED_OOD` responses): All 6 returned HTTP `422` (`VALIDATION_ERROR`) without incrementing the circuit breaker's transient failure counter.

### 3.4 Additional Check — Shared Circuit Breaker (Controlled HTTP Stub)
- **Failures 1–5 (`transient_503`):** Five separate Express `POST /api/v1/predictions` calls returned HTTP `503` (`"AI reliability service is currently unavailable. Please try again later."`).
- **Request #6 (Stub switched to `accepted`):** Returned HTTP `503` (`"AI reliability service circuit breaker is open. Please try again shortly."`), proving the shared `FastApiAiClient` singleton opened at `AI_CIRCUIT_BREAKER_THRESHOLD=5` and short-circuited without calling the stub. DB count remained `4`.
- **Request #7 (After `31s` > `circuitResetMs = 30_000` ms):** Recovered cleanly and returned HTTP `201` (`status: "COMPLETED"`, `predictedDisease: "Cotton - Healthy"`, DB `4 -> 5`).

---

## 4. Limitations & Scope Notes

- Scenario 3 and the Shared Circuit Breaker check used a temporary local HTTP stub on `127.0.0.1:8011` rather than modifying production FastAPI code.
- The backend circuit breaker is an in-memory process-level singleton and is not shared across multiple Node.js worker processes or horizontal replicas.
- This validation confirms local integration behavior only and does not constitute production deployment readiness.

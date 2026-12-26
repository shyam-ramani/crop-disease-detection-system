# E5-B8.1 — Targeted Live V2 Gap Closure Test Report

**Date:** 2026-12-25  
**Target Stack:** Express Backend (`127.0.0.1:5000`) + FastAPI V2 (`127.0.0.1:8000`) / Controlled Test Stub (`127.0.0.1:8011`) + PostgreSQL  
**Verdict:** **PASS**

---

## 1. Test Matrix

| Scenario / Case | Mode | Fixture / Stub Mode | Expected HTTP & Behavior | Observed HTTP & Behavior | DB Rows (Before -> After) | Status |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| 1. Low gate-margin rejection | **Genuinely Live** | `other_objects_0644_0064c795.jpg` (`val`, `gate_manifest.csv`) | `422`, `REJECTED_LOW_GATE_MARGIN`, null disease, no DB write | `422`, `REJECTED_LOW_GATE_MARGIN`, `detectedCrop: "uncertain"`, `"Ambiguous crop/leaf gate prediction (margin 0.1715 < 0.30)."` | `4 -> 4` | **PASS** |
| 2. Post-gate OOD rejection | **Genuinely Live** | `IMG_5507.JPG` (`test`, `e1/data/groundnut/metadata.csv`) | Passes quality + gate (`groundnut_leaf`), `422` `REJECTED_OOD`, null disease, no DB write | Quality & gate passed (`margin 0.8475`); `422` `REJECTED_OOD` (`score 1.7265 > 1.2783`), `detectedCrop: "groundnut_leaf"` | `4 -> 4` | **PASS** |
| 3a. Malformed: Invalid JSON | **Controlled Stub** | Stub `invalid_json` | `502` `EXTERNAL_SERVICE_ERROR`, no DB write | `502` `EXTERNAL_SERVICE_ERROR`, `"AI inference service returned an invalid response."` | `4 -> 4` | **PASS** |
| 3b. Malformed: Missing fields | **Controlled Stub** | Stub `missing_fields` | `502` `EXTERNAL_SERVICE_ERROR`, no DB write | `502` `EXTERNAL_SERVICE_ERROR`, `"AI inference service returned a malformed v2 response."` | `4 -> 4` | **PASS** |
| 3c. Contradictory: `ACCEPTED` + `null` | **Controlled Stub** | Stub `contradictory_accepted_null` | `502` `EXTERNAL_SERVICE_ERROR`, no DB write | `502` `EXTERNAL_SERVICE_ERROR`, `"AI inference service returned a malformed v2 response."` | `4 -> 4` | **PASS** |
| 3d. Contradictory: `REJECTED_OOD` + disease | **Controlled Stub** | Stub `contradictory_rejected_with_disease` | `502` `EXTERNAL_SERVICE_ERROR`, no fabricated disease | `502` `EXTERNAL_SERVICE_ERROR`, `"AI inference service returned a malformed v2 response."` | `4 -> 4` | **PASS** |
| 3e. Unexpected HTTP `500` | **Controlled Stub** | Stub `unexpected_500` | `502` `EXTERNAL_SERVICE_ERROR`, no DB write | `502` `EXTERNAL_SERVICE_ERROR`, `"AI reliability service failed to process the image."` | `4 -> 4` | **PASS** |
| 3f. 6x Deterministic `REJECTED_OOD` | **Controlled Stub** | Stub `deterministic_422_ood` | `422` `VALIDATION_ERROR`, does not trip breaker | All 6 returned `422` `VALIDATION_ERROR`; breaker remained closed | `4 -> 4` | **PASS** |
| 4a. Shared CB: 5x `503` failures | **Controlled Stub** | Stub `transient_503` (x5) | Failures accumulate; all 5 return `503` | Attempts 1–5 returned `503` `"AI reliability service is currently unavailable..."` | `4 -> 4` | **PASS** |
| 4b. Shared CB: Request #6 while open | **Controlled Stub** | Stub switched to `accepted` | `503` circuit breaker open, no stub call | `503` `"AI reliability service circuit breaker is open. Please try again shortly."` | `4 -> 4` | **PASS** |
| 4c. Shared CB: Recovery after `31s` | **Controlled Stub** | Stub `accepted` after `31s` sleep | `201` `COMPLETED`, DB persisted | `201` `COMPLETED`, `predictedDisease: "Cotton - Healthy"` | `4 -> 5` | **PASS** |
| 5. V1 Restoration & Regression | **Genuinely Live** | Default flags OFF + `fusarium_(230).png` | `/v2/health` disabled; V1 Cotton `201`, `modelVersion: "1.0.0"`, V1 `severity` | `/v2/health` `enabled: false, ready: false`; Cotton `201`, `modelVersion: "1.0.0"`, `severity: "HIGH"` | `5 -> 6` | **PASS** |

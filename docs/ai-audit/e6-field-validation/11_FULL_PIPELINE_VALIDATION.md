# E6.11 — Full Pipeline Validation (End-to-End V2 Stack)

**Date:** 2026-12-25  
**Source Evidence:** [85_LIVE_V2_E2E_INTEGRATION_REPORT.md](file:///C:/Users/Lenovo/smart-crop-health/docs/ai-audit/85_LIVE_V2_E2E_INTEGRATION_REPORT.md), [86_LIVE_V2_E2E_TEST_REPORT.md](file:///C:/Users/Lenovo/smart-crop-health/docs/ai-audit/86_LIVE_V2_E2E_TEST_REPORT.md), [87_LIVE_V2_GAP_CLOSURE_REPORT.md](file:///C:/Users/Lenovo/smart-crop-health/docs/ai-audit/87_LIVE_V2_GAP_CLOSURE_REPORT.md), [88_LIVE_V2_GAP_CLOSURE_TEST_REPORT.md](file:///C:/Users/Lenovo/smart-crop-health/docs/ai-audit/88_LIVE_V2_GAP_CLOSURE_TEST_REPORT.md)

---

## 1. End-to-End Execution Order Verified

`Image Upload -> Image Quality Gate (e5b1_v1) -> Crop/Leaf Gate (e5b2_weighted_calibrated_v2) -> Disease Classifier (cotton_e3a / groundnut_e4) -> Combined OOD Detector (e5a_combined_w050) -> Structured Prediction or HTTP 422 Rejection`

---

## 2. Software & Safety Invariants Verified Live

| Invariant | Verified Behavior | Evidence |
| :--- | :--- | :--- |
| No fabricated disease labels on rejection | All rejections return `disease_prediction: null` in FastAPI V2 and HTTP `422` (`VALIDATION_ERROR`) in Express with **0** PostgreSQL `predictions` rows written. | E5-B8 (`4_non_plant`, `5_other_crop_leaf`, `6_blurry_image`), E5-B8.1 (`1_low_margin`, `2_post_gate_ood`) |
| No unsafe acceptance of unsupported crops | `Tomato` crop request -> HTTP `400`; Chilli leaf uploaded for Cotton -> `422` (`REJECTED_UNSUPPORTED_CROP`). | E5-B8 Scenarios 3 & 5 |
| No fail-open on malformed FastAPI output | Invalid JSON, missing fields, contradictory `ACCEPTED`+`null` or `REJECTED_OOD`+disease, and HTTP `500` -> HTTP `502` (`EXTERNAL_SERVICE_ERROR`), **0** DB writes. | E5-B8.1 Scenario 3 (stub) |
| No confidence-derived severity | V2 `ACCEPTED` predictions persist `severity: null`; React UI displays `Severity: Unavailable` on `/diagnose` and `/history`. | E5-B8 Browser & DB check |
| `requires_expert_review` & `model_versions` | `requires_expert_review: true` on all rejections; `modelVersion: "2.0.0"` and `cotton_e3a` / `groundnut_e4` reported cleanly. | E5-B8 & E5-B8.1 |
| Shared circuit breaker & recovery | 5 transient `503`s open the shared `FastApiAiClient` singleton; 6th request short-circuits (`503`); recovers after `30s` (`201`). Deterministic `422`s do not trip breaker. | E5-B8.1 Scenario 4 (stub) |
| Frontend stability | `/login`, `/dashboard`, `/diagnose`, and `/history` ran with `0` browser console errors. | E5-B8 Browser (`final_step_16.png`) |
| Default V1 backward compatibility | `ENABLE_V2_RELIABILITY_PIPELINE=false` and `ENABLE_AI_RELIABILITY_V2=false` remain default; V1 Cotton returns `modelVersion: "1.0.0"` and `severity: "HIGH"`. | E5-B8 & E5-B8.1 |

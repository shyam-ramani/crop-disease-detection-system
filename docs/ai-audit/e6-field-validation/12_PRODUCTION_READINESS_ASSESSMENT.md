# E6.12 — Production Readiness & Deployment Approval Assessment

**Date:** 2026-12-25  
**Current Decision:** **`INTERNAL TESTING ONLY`** (Status 2 of 5)

---

## 1. Readiness Matrix

| Pillar | Status | Evidence | Gaps / Blockers |
| :--- | :---: | :--- | :--- |
| **Model Readiness (Public Benchmark)** | **PASS (Benchmark Only)** | Cotton V2 `test` Macro F1 `0.9759` (95% CI `[0.9621, 0.9872]`), Groundnut V2 `test` Macro F1 `0.9508` (`[0.9317, 0.9662]`), ECE `0.0136` / `0.0246`, `other_crop_leaf` end-to-end acceptance `1 / 1,801` (`0.056%`), `non_plant` acceptance `0 / 162` (`0.00%`). | Zero unseen-farm photos (`n=0`); zero unknown Cotton/Groundnut diseases (`n=0`); Groundnut `early_leaf_spot` recall `0.8364`; `soil_ground` `test` `n=6`. |
| **System & Security Readiness** | **PASS (Local)** | FastAPI V2 + Express V2 + PostgreSQL + React E2E verified (`85`–`88`), SHA-256 verification + path containment (`72`, `74`), shared circuit breaker, `0` console errors, default flags OFF (`V1` intact). | In-memory circuit breaker is single-process only; no multi-replica load testing or external staging observability verified. |
| **Agricultural Safety** | **PENDING HUMAN REVIEW** | V2 `severity: null`, `disease_prediction: null` on all rejections, `requires_expert_review: true`, no automatic pesticide prescriptions. | `0 / 20` cases reviewed by qualified plant pathologists / KVK officers (`09_AGRICULTURAL_EXPERT_REVIEW_RESULTS.md` PENDING). |
| **Operational Readiness** | **PARTIAL** | Immutable SHA-256 artifact bundle (`manifest.json`), reproducible V2 feature flags, instant V1 rollback (`ENABLE_*=false`). | Production monitoring, drift alerts, backup/recovery drills, and load tests not executed. |

---

## 2. Conditions Required to Move to `CONTROLLED PILOT`

1. Collect and audit an independent multi-farm field dataset (`>= 5` distinct farms across `>= 2` districts; `>= 200` Cotton + `>= 160` Groundnut + `>= 100` local non-target crops + `>= 100` real field soil/non-plant photos).
2. Collect and evaluate `>= 30` unknown Cotton/Groundnut disease/pest/damage samples under the frozen OOD detector.
3. Complete blinded agricultural expert review (`08`–`09`) with qualified plant pathologists / extension officers and obtain sign-off on recommendation templates.
4. Obtain explicit human deployment approval (never automated).

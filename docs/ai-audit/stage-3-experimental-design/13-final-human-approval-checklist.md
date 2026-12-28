# 13 — Final Human Approval Checklist (Stage 3 Execution Gate)

**Date:** 2026-12-28  
**Current Status:** **`REVIEW PASSED WITH CORRECTIONS REQUIRED`**  
**Execution Authorized:** **NO — Awaiting explicit Project Owner sign-off.**

---

## A. Documentation & Design Corrections (Check Before Approval)
- [ ] **C1:** `0.3701` heuristic replaced/contextualized with `t`-adjusted MDE & separate agronomic threshold.
- [ ] **C2:** Combined `D1`/`D2` score explicitly subordinated to independent `D1`/`D2` `cotton/bacterial_blight` checks.
- [ ] **C3:** Naive McNemar marked exploratory; cluster-bootstrap designated primary.
- [ ] **C4:** `S3-E1b` linear source-ID probe documented as a new model-fitting operation with strict probe `train`/`val` split.
- [ ] **C5–C8:** `E2a` bundle confound, `E1a` rare-cell repetition confound, `E2b` non-silhouette mask fill, `E5a` dual checkpoint (`last` + `best_val_loss`) & `D2` cotton-only `val` disclosure, and disk/CPU headroom updated.
- [ ] **C9:** Separate non-cascading decision gates **G1–G5** adopted.

## B. Scope Selection (Project Owner Must Choose)
- [ ] Approve **Wave 0 only** first (`S3-E1b` source-ID linear probe + `S3-E4a` review package prep), **OR**
- [ ] Approve **Wave 0 + Wave 1** (`S3-E5a` fine-tuning ablation on `D1`/`D2`), **OR**
- [ ] Pause training until `S3-E4a` expert review / additional independent field photos are secured.

## C. Safety, Data & Compute Pre-Flight (Check Before Every Launch)
- [ ] Frozen references untouched: Stage 1, Stage 2, `ml/models/` (V1), `ml/v3_candidate/` (X0–X2), `locked_test_manifest.csv`, `ai-service/`.
- [ ] Free system RAM **≥ 1.50 GB**; watchdog abort **< 0.30 GB**; zero competing Python processes.
- [ ] FP32 only (`mixed_precision=False`), `batch_size=16`, `num_workers=0`, `cache_gb=0`.
- [ ] Disk `D:` free **≥ 6.0 GB**; all outputs written strictly to `D:\SmartCropHealth_X3_Runs\stage3\`.
- [ ] Windows sleep disabled during long sequential `D2` runs.
- [ ] `locked_test_touched: false` enforced in every script and `metrics.json`.

## D. Sign-Off Record (Leave Blank Until Project Owner Decides)
- **Decision:** *(PENDING — Project Owner: Shyam Ramani)*
- **Approved Wave / Experiment IDs:** *(blank)*
- **Approved Date:** *(blank)*
- **Conditions / Notes:** *(blank)*

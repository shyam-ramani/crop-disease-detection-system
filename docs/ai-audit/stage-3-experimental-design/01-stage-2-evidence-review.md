# 01 — Stage 2 Evidence Review

**Status:** Read-only scientific audit  
**Date:** 2026-12-28  
**Execution status:** **DESIGN ONLY — NO STAGE 3 EXECUTION AUTHORIZED**

---

## 1. Stage 2 Objectives & Actual Execution

- **Objective:** Measure seed-to-seed variance of the Stage 1 `X3-A` (`efficientnet_b0`) baseline on cross-collection development folds `D1` and `D2` using two additional independent seeds (`43`, `44`), keeping all manifests, preprocessing (`x3_pre_1`), optimizer (`AdamW`), LRs (`1e-3` head × 3 ep, `2e-4` fine-tune × 9 ep), batch size (`16`), FP32 precision, and worker/cache settings (`0`/`0`) identical to Stage 1 seed `42`.
- **Planned & Completed Experiments:**
  - `X3-A_D1_seed42`, `X3-A_D2_seed42` — **Completed** (Stage 1 frozen reference)
  - `X3-A_D1_seed43`, `X3-A_D2_seed43` — **Completed** (Stage 2)
  - `X3-A_D1_seed44` — **Partially completed once** (`ABORTED_LOW_RAM` at ep 1 step 120, `0.19 GB < 0.30 GB`), then **Completed** on retry (Stage 2)
  - `X3-A_D2_seed44` — **Completed** (Stage 2)
- **Not Executed (by design):** `full` split runs for seeds 43/44, ResNet18 extra seeds, calibration (NLL/ECE post-hoc), locked-test evaluation, and all ablations.

---

## 2. Verified Stage 2 Evidence Table

Source files:
- Stage 1 report: [stage1_comparison_report.md](../../../ml/experiments/x3_accuracy/reports/stage1_comparison_report.md)
- Stage 1B report: [stage1b_error_analysis.md](../../../ml/experiments/x3_accuracy/reports/stage1b_error_analysis.md)
- Stage 2 report: [stage2_seed_variance_report.md](../../../ml/experiments/x3_accuracy/reports/stage2_seed_variance_report.md)
- Raw metrics & checkpoints: `D:\SmartCropHealth_X3_Runs\stage1\` and `D:\SmartCropHealth_X3_Runs\stage2\`

| Run ID | Status | Fold | Seed | Dataset / Split | Checkpoint SHA-256 (prefix) | Val Loss | Val Macro F1 | Dev-Test Loss | Dev-Test Raw Macro F1 | Dev-Test Mean Recall | Cross-Crop Errors | Crop-Sliced F1 | Min RAM Free | Max GPU Temp | Runtime |
|---|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `X3-A_D1_seed42` | Completed | `D1` | 42 | `split_v1` / `cleaned_manifest.csv` | `adf403ae3f6de957...` | 1.3044 | 0.6633 | 4.4947 | 0.3128 | 0.2369 | 23.6% | *(not logged)* | 0.64 GB | 54 °C | 13.79 min |
| `X3-A_D1_seed43` | Completed | `D1` | 43 | `split_v1` / `cleaned_manifest.csv` | `bba6149dbbf1ae75...` | 1.3904 | 0.6676 | 3.4106 | 0.3636 | 0.2993 | 27.6% | 0.4374 | 0.33 GB | 58 °C | 16.70 min |
| `X3-A_D1_seed44` | Completed *(retry)* | `D1` | 44 | `split_v1` / `cleaned_manifest.csv` | `11173bf7c0272120...` | 1.4425 | 0.6308 | 3.7572 | 0.3551 | 0.2746 | 24.8% | 0.4140 | 0.87 GB | 62 °C | 13.85 min |
| `X3-A_D2_seed42` | Completed | `D2` | 42 | `split_v1` / `cleaned_manifest.csv` | `75243a2bac155fe5...` | 2.5756 | 0.3626 | 1.9486 | 0.4912 | 0.4238 | 6.6% | *(not logged)* | 0.36 GB | 64 °C | 36.95 min |
| `X3-A_D2_seed43` | Completed | `D2` | 43 | `split_v1` / `cleaned_manifest.csv` | `282c971d7e0b9477...` | 3.0416 | 0.2707 | 2.5624 | 0.4368 | 0.3645 | 17.7% | 0.4478 | 0.41 GB | 56 °C | ~38 min active *(134.98 wall incl. sleep)* |
| `X3-A_D2_seed44` | Completed | `D2` | 44 | `split_v1` / `cleaned_manifest.csv` | `c2a51e26a9b3f422...` | 2.9334 | 0.3589 | 2.2459 | 0.5177 | 0.4416 | 7.5% | 0.5296 | 0.39 GB | 60 °C | 31.65 min |

*(All 6 checkpoints are `15.63 MB`, FP32, `x3_pre_1` fingerprint `27c63636b5a74490...`. Peak VRAM allocated: `1,496.4 MB` on every run.)*

---

## 3. Verification of Prior Experimental References (Discrepancy Check)

| Reference Claim | Repository Source | Verified Status | Comparability Warning |
|---|---|---|---|
| Stage 1 `X3-A_full` Macro F1 = `0.4508`, `X3-R18_full` = `0.4405` | `stage1_comparison_report.md` | **Verified exact** | Single seed (`42`), `full` `val` has **12/16 classes** (4 missing). |
| Stage 1 `D2` `dev_test` Macro F1: `0.4912` vs `0.4508` | `stage1_comparison_report.md` | **Verified exact** | Single seed (`42`), only **4/16 classes** present. |
| Stage 1B `cotton/bacterial_blight` recall: `0.0% / 0.5%` (D1), `0.0% / 0.8%` (D2) | `stage1b_error_analysis.md` | **Verified exact** | Confirmed across **seeds 42, 43, 44** in Stage 2 (`D1`: `0.66% ± 0.76%`; `D2`: `0.00% ± 0.00%`). |
| Stage 1B `leaf_variegation` absorbed `65.5–81.1%` of `leaf_hopper_jassids` | `stage1b_error_analysis.md` | **Verified exact** | `full` `val` (SAR-CLD camera-day holdout). |
| Stage 1B best `val_loss` at Ep 2–3; Ep 12 degraded `+25–83%` | `stage1b_error_analysis.md` | **Verified exact** | Same pattern repeats in Stage 2 seeds 43 & 44 (best `val_loss` Ep 2–4). |
| **Cotton `E3-A`:** Acc `96.71%`, Bal Acc `97.38%`, Macro F1 `97.13%`, `16` errors, `3` `bacterial_blight → healthy` FN, NLL `0.1064`, ECE `0.0136` | [26_E3_EVALUATION_RESULTS.md](../26_E3_EVALUATION_RESULTS.md), [27_POST_E3_DECISION_REVIEW.md](../27_POST_E3_DECISION_REVIEW.md) | **Verified exact** | **NOT directly comparable to Stage 1/2 X3:** single-crop model, **familiar-source** E1 test split (`n=486`, random/group-split, **no source holdout**), `label_smoothing=0.05`. |
| **Groundnut `E4`:** Acc `92.59%`, Bal Acc `94.00%`, Macro F1 `94.20%`, `53` errors, `early_leaf_spot` P/R/F1 `0.8594/0.8333/0.8462`, `21` FN / `11` FP, ECE `0.0253` | [01_EXISTING_DISEASE_COVERAGE_AUDIT.md](../../agricultural-intelligence/01_EXISTING_DISEASE_COVERAGE_AUDIT.md) (lists `V2 macro F1 = 0.9420`) | **Partially verified** (`macro F1 = 0.9420` confirmed; `E4` full eval report was not in top-20 grep hits) | **NOT directly comparable to Stage 1/2 X3:** single-crop 8-class model, familiar-source test split (`n=715`). Note `27_POST_E3_DECISION_REVIEW.md` predates E4 execution. |

---

## 4. What Is Completed vs. Inferred vs. Missing

- **Completed evidence:**
  - 3-seed baseline noise floor established on `D1` and `D2` (`combined mean recall = 0.3401 ± 0.0156`, spread `0.0277`).
  - `cotton/bacterial_blight` cross-collection collapse is **systematic across all 3 seeds and both architectures** (not random initialization luck).
  - Source-aware breakdown confirms `cotton` transfer (`SAR-CLD ↔ Ripon`: `0.17–0.35` F1) is far worse than `groundnut` transfer (`10361 ↔ 1720`: `0.53–0.70` F1, optimistic due to 710 visually similar pairs).
- **Missing from Stage 2 (must not be invented):**
  - **Calibration metrics (`NLL`, `ECE`, reliability diagrams)** were not computed post-hoc in Stage 2 (only cross-entropy loss was logged).
  - **Crop-sliced metrics** were logged for seeds `43` & `44`, **not** for Stage 1 seed `42`.
  - **No expert-verified labels**, **no Gujarat field photos**, and **no locked-test evaluation**.
- **Unverified hypotheses (addressed in Stage 3):**
  - Whether background, camera/lighting, disease appearance shift, or fine-tuning memorization is the *dominant* causal driver of the `bacterial_blight` collapse.

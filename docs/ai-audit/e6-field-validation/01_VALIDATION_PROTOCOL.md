# E6.1 — Validation Protocol (Pre-Registered Before Final Test Evaluation)

**Date:** 2026-12-25  
**Program:** Smart Crop Health — Member 1 (AI/ML Engineering)  
**Pipeline Version:** V2 Reliability Pipeline (`ENABLE_V2_RELIABILITY_PIPELINE=false`, `ENABLE_AI_RELIABILITY_V2=false` by default)

---

## 1. Purpose & Strict Non-Modification Rules

This protocol defines the fixed evaluation rules for the frozen Smart Crop Health V2 reliability stack **prior** to running the consolidated E6 statistical, subgroup, and full-pipeline evaluations.

During E6:
- **Zero changes** are permitted to model weights, calibration temperatures, OOD parameters, quality thresholds, crop-gate thresholds, preprocessing transforms, class orderings, or FastAPI/Backend V2 API contracts.
- **Zero test-set tuning** is permitted.
- **Zero fabrication** of unseen-farm photographs, unknown-disease samples, or human agricultural expert reviews is permitted. Public dataset `test` splits are explicitly separated from genuinely independent unseen-farm field photographs.

---

## 2. Pipeline Execution Order Under Test

Every input image follows the frozen 5-stage fail-closed V2 pipeline:
1. **Image Upload & Decode Validation:** MIME/magic-byte check (`image/jpeg`, `image/png`, `image/webp`), `MAX_UPLOAD_SIZE_BYTES = 5 MiB` (Express) / `10 MiB` (FastAPI), `ImageOps.exif_transpose()` + RGB conversion.
2. **Stage 1 — Image Quality Gate (`e5b1_v1`):** Pure-NumPy 224×224 float64 Laplacian variance and mean luma (`luma_min = 35.0`, `luma_max = 225.0`, `blur_min = 76.094838` Cotton / `57.950812` Groundnut). Rejections return `REJECTED_QUALITY`.
3. **Stage 2 — Crop/Leaf Gate (`e5b2_weighted_calibrated_v2`):** MobileNetV3-Small (`T = 1.6212`), `tau_conf = 0.0`, `tau_margin = 0.30`.
   - `margin < 0.30` -> `REJECTED_LOW_GATE_MARGIN`
   - `non_plant` -> `REJECTED_NON_PLANT`
   - `other_crop_leaf` or crop mismatch against requested crop -> `REJECTED_UNSUPPORTED_CROP`
4. **Stage 3 — Crop-Specific Disease Classifier:** Cotton EfficientNet-B0 E3-A (`T = 0.6496`, 10 classes) or Groundnut EfficientNet-B0 E4 (`T = 0.8007`, 8 classes).
5. **Stage 4 — Post-Hoc OOD Detector (`e5a_combined_w050`):** `0.5 * z(Energy_T) + 0.5 * z(Mahalanobis)` (`diag_0.01`). Exceeding `threshold_val95` (`1.6579386280412005` Cotton, `1.2782883201925583` Groundnut) -> `REJECTED_OOD`.
6. **Structured Response:** Only `ACCEPTED` returns a non-null `disease_prediction` (with `severity: null` in V2). All rejections return `disease_prediction: null`, `requires_expert_review: true`, HTTP `422` from Express, and write **zero** rows to PostgreSQL `predictions`.

---

## 3. Evaluation Partitions & Leakage Rules

1. **Untouched Public Test Splits (Supplementary Benchmark Evidence Only):**
   - `ml/experiments/e1/data/cotton/metadata.csv` (`split == "test"`, `n = 486`).
   - `ml/experiments/e1/data/groundnut/metadata.csv` (`split == "test"`, `n = 715`).
   - `ml/experiments/e5b2/data/gate_manifest.csv` (`split == "test"`, `n = 3,164`, covering `cotton_leaf`, `groundnut_leaf`, `other_crop_leaf`, and `non_plant` subcategories).
   - `ml/experiments/e5b2/data/gate_stress_manifest.csv` (`np_00446` `blurry_candidate`, `n = 1`).
   - `ml/experiments/e5/data/poor_quality/{cotton,groundnut}/ood_test/` (synthetic blur/lighting stress data).
2. **Genuinely Independent Unseen-Farm Field Dataset (`E6.1`):**
   - Audited separately; zero public Mendeley/Kaggle/GitHub/Wikimedia images may be labeled as "unseen farm."
   - If `n = 0` unseen-farm photos are present in the repository, report `n = 0` honestly and provide a minimum/preferred collection plan.
3. **Unknown Disease Dataset (`E6.2`):**
   - Audited separately for Cotton and Groundnut diseases/damage outside the 10/8 supported classes. If `n = 0`, report `BLOCKED / UNVERIFIED`.
4. **Group-Aware Statistical Resampling (`E6.6`):**
   - Bootstrap 95% confidence intervals must resample at the **group level** (`dup_group_id` for E1 Cotton/Groundnut; `author_group` / `dup_group_id` for E5-B2 gate), never treating duplicate/session-linked images as independent i.i.d. draws.
   - Subgroups with small sample sizes (`n < 30`, e.g., `soil_ground` in `test` with `n = 10`) must be explicitly flagged as **insufficient statistical evidence**.

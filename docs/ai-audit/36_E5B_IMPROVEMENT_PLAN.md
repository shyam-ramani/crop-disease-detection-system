# E5-B Improvement and Validation Plan

**Date:** 2026-12-21  
**Scope:** Planning only — addresses E5-A reliability gaps before any production OOD deployment.  
**Frozen Classifiers:** Cotton `E3-A` (`T = 0.6496`), Groundnut `E4` (`T = 0.8007`) — no classifier retraining.

---

## 1. Image Quality Gate Redesign

### 1.1 Root Cause to Fix
- Replace Pillow's `uint8`-clamped `ImageFilter.Kernel` Laplacian on arbitrary-aspect `256px` thumbnails with **float32/float64 Laplacian variance** computed at the **model's exact input resolution (`224x224` center-cropped after `Resize(256)`)** so blur measurements match what the classifier actually sees.

### 1.2 Candidate Blur & Exposure Metrics
- **Blur candidates (evaluated on `224x224` RGB → grayscale):**
  1. Unclamped float64 Laplacian variance (`cv2.Laplacian` or `scipy`/`numpy` 3×3 stencil).
  2. Tenengrad (Sobel gradient energy mean/variance) — more robust to sensor noise than raw Laplacian.
  3. High-frequency FFT energy ratio (captures motion/defocus blur across varying leaf textures).
- **Lighting & Resolution Conditions:**
  - Test across clean `val/` images stratified by source dataset (field vs. lab backgrounds), brightness bands (`mean_luma` low/mid/high), and original image resolutions.
  - Evaluate synthetic blur across multiple severities (`radius = 2.0, 4.0, 6.0` applied at `224x224` equivalent scale) plus real blurry candidates flagged in `ml/datasets/reports/quality-review.csv`.

### 1.3 Validation-Only Threshold Optimization & Tracking
- Calibrate thresholds strictly on clean `val/` + `poor_quality ood_val` (never `test/`).
- Track **clean-image false rejection rate (FRR)** and **blurry-image rejection rate** separately from dark/overexposed rejection rates. Target: `clean ID FRR <= 2.0%` and `blur rejection >= 85%` on severe blur (`radius >= 4.0` at model scale).

---

## 2. Non-Plant Dataset Sourcing (`>= 200` Licensed Images)

### 2.1 Sourcing & Licensing Protocol
- Source **at least 200** verified non-plant / non-leaf images from permissive-license collections (CC0 / CC BY 4.0, e.g., Open Images / Wikimedia Commons / COCO-licensed subsets), balanced across realistic field failure modes:
  - Soil, gravel, and bare agricultural ground (`>= 50`)
  - Hands, clothing, tools, and farm equipment (`>= 50`)
  - Sky, buildings, paper/walls, and indoor clutter (`>= 50`)
  - Non-leaf plant parts / insects / bark (`>= 50`)

### 2.2 Provenance & Leakage Prevention
- Record a manifest (`ml/experiments/e5/data/non_plant_manifest.csv`) with: `image_id`, `category`, `source_url`, `license`, `attribution`, `sha256`, `dhash_hex`, `ood_split` (`ood_val` / `ood_test`), and `cv_fold`.
- Deduplicate with SHA-256 and `dHash <= 5` against all ID + existing OOD datasets and **enforce source/domain separation** so images from the same photographer/session/album do not appear in both `ood_val` and `ood_test`.

---

## 3. Unknown Disease Collection Protocol (Cotton & Groundnut)

### 3.1 Target Scope
- Collect images of **Cotton** and **Groundnut** leaves exhibiting diseases/stresses **not present** in the trained label sets (e.g., Cotton `fusarium_wilt` / `boll_rot_foliar` / `mite_damage`; Groundnut `collar_rot` / `bud_necrosis` / `web_blotch`).
- **Minimum Target:** `>= 50` images per crop (`>= 100` total) before claiming quantitative unknown-disease OOD metrics.

### 3.2 Labeling & Independence Requirements
- Require **verified expert/agronomist labels** or peer-reviewed dataset ground truth; do not auto-label from web search filenames.
- Enforce strict independence from all existing Cotton and Groundnut `train/val/test` sources via source-level exclusion, SHA-256, and `dHash <= 5`.
- Keep `unknown_disease` completely separate from `unsupported_crop` and `non_plant` in reporting.

---

## 4. Unsupported Crop Generalization & Per-Source Analysis

### 4.1 Per-Crop and Per-Source Breakdown
- Extend E5 evaluation to report `AUROC`, `AUPR-OOD`, `FPR@95TPR`, and `OOD_DR` **individually** for:
  - `chilli` (`chilli_mendeley_cropped` vs `chilli_mendeley_resized_raw`)
  - `wheat` (`wheat_mendeley_leaf` vs `wheat_mendeley_nitrogen_leaf_rust`)
  - `tomato` (`tomato_mendeley_real_world` vs `tomato_mendeley_khan`)
  - `plantdoc_other` (`plantdoc`)
- Identify whether overall AUROC (`0.9633` Cotton, `0.9688` Groundnut) is driven by uniform background/cropped datasets (`chilli_mendeley_cropped`) while field datasets (`plantdoc_other`, `wheat`) suffer higher false acceptance.

### 4.2 Independent External Validation Strategy
- Reserve at least **one entire crop/source dataset** (e.g., `plantdoc_other` or `wheat_mendeley_leaf`) as an **unseen-domain `ood_test_external` holdout** that has **zero representation in `ood_val`**, testing true cross-domain OOD calibration rather than 50/50 same-source splits.
- Also evaluate robust Mahalanobis + Energy scaling (median/IQR vs. mean/std) during E5-B CV.

---

## 5. Full 4-Layer Reliability Stack Interaction

E5-B will evaluate the end-to-end sequential pipeline and measure **stage-by-stage attribution** (which gate catches which failure mode, and cumulative clean ID FRR):

1. **Layer 1 — Image Quality Gate:** Rejects severe blur, underexposure, and overexposure before model inference.
2. **Layer 2 — Crop / Leaf Identification Gate (Dedicated Check):** OOD rejection on a disease classifier **does not replace** crop/leaf identification. Evaluate a lightweight binary/3-class crop-verification check (`cotton` vs `groundnut` vs `other/non-leaf`) or CLIP/MobileNet crop gate to catch wrong-crop and non-plant inputs early.
3. **Layer 3 — Disease Classifier (Frozen `E3-A` / `E4`):** Predicts disease class and calibrated temperature-scaled confidence only on inputs passing Layers 1–2.
4. **Layer 4 — Post-Hoc OOD Rejection (`Combined Energy_T + Mahalanobis`):** Acts as the safety net for unknown diseases, residual unsupported crops, and ambiguous/off-manifold inputs that bypass Layers 1–2.

Report both **individual layer performance** and **compound pipeline metrics** (overall clean ID retention, per-failure-mode rejection rate, and selective disease accuracy on accepted ID images).

---

## 6. GO / NO-GO Recommendation for E5-B

**Recommendation: CONDITIONAL GO for E5-B Implementation**

- **GO immediately** for:
  1. Fixing the `224x224` float64 blur metric + Tenengrad/FFT comparison and re-calibrating Image Quality Gate thresholds on `val/`.
  2. Adding per-crop / per-source breakdown and leave-one-source-out external OOD validation on existing `unsupported_crop` data, plus testing robust z-score scaling for `Combined`.
- **HOLD / BLOCKED until data is sourced** for:
  1. `non_plant` evaluation (blocked until `>= 200` licensed non-plant images are curated and verified).
  2. `unknown_disease` evaluation (blocked until expert-labeled independent Cotton/Groundnut unknown-disease images are acquired).
- **Do NOT promote** any E5-A or E5-B OOD detector to production until the blur gate fix, external-source OOD test, and `non_plant` gate validation pass acceptance criteria.

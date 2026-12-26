# E5-B2 Reliability Audit: 4-Class Crop/Leaf Gate

**Date:** 2026-12-25  
**Audited Checkpoints & Reports:**
- `ml/experiments/e5b2/outputs/weighted/mobilenet_v3_small_gate_weighted_best.pt` (`epoch=7`)
- `ml/experiments/e5b2/outputs/unweighted/mobilenet_v3_small_gate_unweighted_best.pt` (`epoch=13`)
- [e5b2_gate_comparison.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/outputs/e5b2_gate_comparison.json)
- [gate_data_summary.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/data/gate_data_summary.json)

---

## Part A — Independent Verification of Experimental Results

An independent verification pass was executed directly against the saved `unweighted` and `weighted` checkpoints on `val/` (`n=2,251`) and `test/` (`n=3,164`):

| Check | `unweighted` Verified | `weighted` Verified | Matches `e5b2_gate_comparison.json`? |
| :--- | :---: | :---: | :---: |
| Saved Checkpoint Epoch | `13` | `7` | **Yes** |
| Validation Macro F1 (ckpt selection) | `0.9690` | `0.9688` | **Yes** |
| Val-Only Temperature ($T$) | `2.0627` | `1.6212` | **Yes** |
| Test Accuracy / Macro F1 | `0.9855 / 0.9648` | `0.9867 / 0.9712` | **Yes** |
| Confusion Matrix Exact Match | `cm_match: True` | `cm_match: True` | **Yes** |

- **Validation-Only Tuning & Untouched Test Set Confirmed:** In `train_gate.py`, checkpoint selection (`val_macro_f1`), early stopping (`patience=4`), and temperature fitting (`fit_temperature_val_only`) used `val/` exclusively. `test/` (`n=3,164`) was evaluated in a single final pass.
- **Why Wikimedia `other_objects` Confuses with `other_crop_leaf`:**
  - `wikimedia_commons:other_objects` (`n=39`) achieved only `0.3590` (`unweighted`) and `0.6154` (`weighted`) accuracy, driving **32 / 33** (`unweighted`) and **21 / 24** (`weighted`) of `non_plant -> crop_leaf` errors (`non_plant -> other_crop_leaf`).
  - `other_objects` was sourced from `Category:Insects`, `Category:Bark`, `Category:Seeds`, and `Category:Wild_flowers`. Insects photographed on leaves, wild flowers with green foliage/calyxes, and textured bark share strong green/botanical visual context with multi-crop PlantDoc leaves (`other_crop_leaf`). Crucially, because Layer 2 rejects **both** `other_crop_leaf` and `non_plant`, `non_plant -> other_crop_leaf` confusions still **block** those images from reaching the disease classifiers.

---

## Part B — Reliability & Failure Mode Analysis

### 1. Exact Target-Leakage Errors (`test/`, Verified from Saved Checkpoints)

| Error Mode | `unweighted` Count (Rate) | `weighted` Count (Rate) | Verified Test Examples & Calibrated Confidences |
| :--- | :---: | :---: | :--- |
| **`non_plant -> cotton_leaf`** | `1 / 162` (`0.62%`) | `2 / 162` (`1.23%`) | `hands_tools_0232_f488bb81.jpg` (`0.6567` unw / `0.5062` wtd); `hands_tools_0231_b7335c61.jpg` (`0.7657` wtd) |
| **`non_plant -> groundnut_leaf`** | `0 / 162` (`0.00%`) | `1 / 162` (`0.62%`) | `other_objects_0613_44686535.jpg` (`0.4619` wtd) |
| **`non_plant -> other_crop_leaf`** | `32 / 162` (`19.75%`) | `21 / 162` (`12.96%`) | Primarily `wikimedia_commons:other_objects` (wild flowers / insects on foliage) — still rejected by gate |
| **`other_crop_leaf -> target`** | `4 / 1,801` (`0.22%`) | `8 / 1,801` (`0.44%`) | **100% from `plantdoc`** (e.g., `Apple rust leaf`, `Corn leaf blight`, `Tomato leaf`, `Blueberry leaf`, `Potato leaf late blight`, `grape leaf black rot`, `Cherry leaf`, `Soyabean leaf`); **`0 / 1,448`** from Chilli/Tomato/Wheat Mendeley sources |
| **`cotton_leaf` falsely rejected** | `0 / 486` (`0.00%`) | `0 / 486` (`0.00%`) | None |
| **`groundnut_leaf` falsely rejected** | `7 / 715` (`0.98%`) | `8 / 715` (`1.12%`) | `7` -> `other_crop_leaf` (both); `1` -> `non_plant` (`weighted` only) |

### 2. Blurry & Low-Light Inputs
- **Verified:** Excluded blurry stress sample `np_00446` (`blur_score_raw = 31.95`) was correctly predicted `non_plant` by both models (`0.7977` unweighted, `0.9835` weighted).
- **UNVERIFIED:** E5-B2 gate behavior on **low-light and blurred Cotton/Groundnut test images** (`poor_quality ood_test`) has **not** been executed directly on the gate checkpoints and is therefore marked **UNVERIFIED** (in the full stack, Layer 1 Quality Gate intercepts severe blur/exposure before Layer 2).
- **Abstention Opportunity:** All 3 `weighted` `non_plant -> target` leaks had calibrated confidence `<= 0.7657` (`0.7657`, `0.5062`, `0.4619`). Adding a validation-calibrated confidence abstention threshold (`tau_gate ~ 0.80`) in integration testing would catch low-confidence leaks before Layer 3.

---

## Part D — Formal Verdicts

| Component / Model | Verdict | Rationale |
| :--- | :---: | :--- |
| **`weighted` `MobileNetV3-Small`** | **CONDITIONAL GO** | Higher Macro F1 (`0.9712`), higher `non_plant` recall (`0.8519`), lowest ECE (`0.0015`), and `98.15%` target-crop protection (`100%` if paired with confidence abstention `tau_gate ~ 0.80`). Conditional on `soil_ground` `val`/`test` top-up and confidence-abstention calibration. |
| **`unweighted` `MobileNetV3-Small`** | **CONDITIONAL GO** | Slightly lower `non_plant -> target` leak (`0.62%` vs `1.85%`) and `other_crop -> target` leak (`0.22%` vs `0.44%`), but weaker `non_plant` recall (`0.7963`, `35.9%` on `other_objects`). Suitable as comparison baseline only. |
| **Complete Reliability Stack** | **CONDITIONAL GO** *(Integration Testing)* | Ready for isolated end-to-end stack integration testing (Layer 1 Quality Gate + Layer 2 `weighted` Gate + Layer 3 Frozen `E3-A`/`E4` + Layer 4 `Combined` OOD). |
| **Production Deployment** | **NO-GO** | Blocked until: (1) `soil_ground` `val`/`test` gap (`4`/`6`) is topped up, (2) end-to-end stack + `poor_quality` interaction is verified, and (3) `unknown_disease` + independent field validation sets are evaluated. |

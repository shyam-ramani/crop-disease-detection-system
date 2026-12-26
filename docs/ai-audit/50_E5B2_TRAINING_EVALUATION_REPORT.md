# E5-B2 Evaluation Report: Initial 4-Class Crop/Leaf Gate

**Date:** 2026-12-25  
**Source Results:** [e5b2_gate_comparison.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/outputs/e5b2_gate_comparison.json)  
**Test Split (`n = 3,164`):** `cotton_leaf = 486`, `groundnut_leaf = 715`, `other_crop_leaf = 1,801`, `non_plant = 162`  
**Status:** Experimental Evaluation Complete — Not Promoted to Production

---

## 1. Overall & Calibration Metrics (`test/`, `n = 3,164`)

| Metric | `unweighted` (Best Ep `13`, `val_f1=0.9690`) | `weighted` (Best Ep `7`, `val_f1=0.9688`) |
| :--- | :---: | :---: |
| **Accuracy** | `0.9855` | **`0.9867`** |
| **Balanced Accuracy** | `0.9458` | **`0.9588`** |
| **Macro F1** | `0.9648` | **`0.9712`** |
| **Weighted F1** | `0.9849` | **`0.9865`** |
| **Val-Only Temperature ($T$)** | `2.0627` | `1.6212` |
| **Raw NLL → Calibrated NLL** | `0.0583 → 0.0414` | `0.0499 → 0.0425` |
| **Raw ECE → Calibrated ECE** | `0.0105 → 0.0027` | `0.0072 → 0.0015` |
| **Training Duration (s)** | `5,179.39` | `5,202.66` |
| **CPU / GPU Latency (ms)** | `8.20 / 8.51` | `8.84 / 8.85` |

---

## 2. Per-Class Metrics & One-vs-Rest AUROC

| Class (`support`) | `unweighted` P / R / F1 / AUROC | `weighted` P / R / F1 / AUROC |
| :--- | :---: | :---: |
| `cotton_leaf` (`486`) | `0.9959 / 1.0000 / 0.9979 / 1.0000` | `0.9858 / 1.0000 / 0.9928 / 1.0000` |
| `groundnut_leaf` (`715`) | `0.9958 / 0.9902 / 0.9930 / 0.9999` | `0.9944 / 0.9888 / 0.9916 / 0.9998` |
| `other_crop_leaf` (`1,801`) | `0.9787 / 0.9967 / 0.9876 / 0.9995` | `0.9846 / 0.9944 / 0.9895 / 0.9991` |
| `non_plant` (`162`) | `0.9847 / 0.7963 / 0.8805 / 0.9982` | `0.9787 / 0.8519 / 0.9109 / 0.9975` |

### Confusion Matrices (`[cotton, groundnut, other_crop, non_plant]`)
- **`unweighted`:** `[[486, 0, 0, 0], [0, 708, 7, 0], [1, 3, 1795, 2], [1, 0, 32, 129]]`
- **`weighted`:** `[[486, 0, 0, 0], [0, 707, 7, 1], [5, 3, 1791, 2], [2, 1, 21, 138]]`

---

## 3. Operational Gate Safety & Failure Analysis

| Safety / Rejection Metric | `unweighted` | `weighted` |
| :--- | :---: | :---: |
| Cotton incorrectly rejected as `other_crop_leaf` | **`0.0000`** (`0 / 486`) | **`0.0000`** (`0 / 486`) |
| Cotton incorrectly rejected as `non_plant` | **`0.0000`** (`0 / 486`) | **`0.0000`** (`0 / 486`) |
| Groundnut incorrectly rejected as `other_crop_leaf` | `0.0098` (`7 / 715`) | `0.0098` (`7 / 715`) |
| Groundnut incorrectly rejected as `non_plant` | **`0.0000`** (`0 / 715`) | `0.0014` (`1 / 715`) |
| `other_crop_leaf` accepted as Cotton/Groundnut | **`0.0022`** (`4 / 1,801`) | `0.0044` (`8 / 1,801`) |
| `other_crop_leaf` rejected (`other_crop` or `non_plant`) | **`0.9978`** | `0.9956` |
| `non_plant` accepted as any crop leaf | `0.2037` (`33 / 162`) | **`0.1481`** (`24 / 162`) |
| `non_plant` accepted as Cotton/Groundnut | **`0.0062`** (`1 / 162`) | `0.0185` (`3 / 162`) |
| `non_plant` rejected (`non_plant` pred) | `0.7963` | **`0.8519`** |
| Crop leaves incorrectly rejected as `non_plant` | **`0.0007`** (`2 / 3,002`) | `0.0010` (`3 / 3,002`) |

---

## 4. Source-Wise & Excluded Stress Breakdown

- **Target & Unsupported Crop Sources (`test/`):**
  - `cotton` (`mendeley_cotton_ripon`, `mendeley_sar_cld_2024`), `chilli_mendeley_resized_raw`, `tomato_mendeley_khan`, `tomato_mendeley_real_world`, `wheat_mendeley_leaf`, and `wheat_mendeley_nitrogen_leaf_rust` all achieved **`100.0%` (`1.0000`)** accuracy in both variants.
  - `groundnut_mendeley_10361` / `1720`: `0.9891 / 0.9922` (`unweighted`) vs `0.9848 / 0.9961` (`weighted`).
  - `plantdoc`: `0.9830` (`unweighted`) vs `0.9717` (`weighted`).
- **Non-Plant Subcategories (`wikimedia_commons`):**
  - `environment` (`n=48`): `1.0000` (both)
  - `hands_tools` (`n=69`): `0.8986` (`unweighted`) vs `0.8841` (`weighted`)
  - `other_objects` (`n=39`, insects/bark/seeds/wild_flowers): **`0.3590`** (`unweighted`) vs **`0.6154`** (`weighted`) — main driver of `non_plant -> other_crop_leaf` confusions (`32` unweighted, `21` weighted), because wild flowers and insects on foliage visually resemble `other_crop_leaf`.
  - `soil_ground` (`n=6`): `0.8333` (both) — **sample size (`n=6`) is insufficient for any per-subcategory accuracy claim**.
- **Excluded Stress Sample (`np_00446`, `blurry_candidate`):** Correctly predicted `non_plant` by both (`0.7977` unweighted, `0.9835` weighted).

---

## 5. Limitations & Recommendation

1. **Key Limitation (`other_objects -> other_crop_leaf` confusion):** Even with class weighting, `14.81%` of `non_plant` test images were predicted as `other_crop_leaf` (mostly `other_objects` such as wild flowers/insects); however, **only `1.85%` (`3 / 162` weighted) and `0.62%` (`1 / 162` unweighted) were accepted as target Cotton/Groundnut**. In a gate that rejects both `other_crop_leaf` and `non_plant`, **`98.15%` (`weighted`) to `99.38%` (`unweighted`)** of `non_plant` images are still blocked from reaching the Cotton/Groundnut disease classifiers!
2. **Soil Generalization Gap Remains:** `soil_ground` has `n=6` in `test/` (`n=4` in `val/`). Do not claim `soil_ground` generalization until independent `soil_ground` `val`/`test` data is added.
3. **Experimental Selection:** **`weighted` (`MobileNetV3-Small`, Macro F1 `0.9712`, Balanced Acc `0.9588`, Calibrated ECE `0.0015`, `8.84 ms` CPU)** is the stronger experimental candidate for overall 4-class discrimination (`non_plant` recall `0.8519` vs `0.7963`), while noting that `unweighted` had slightly lower `non_plant -> target_crop` leakage (`0.62%` vs `1.85%`). Keep experimental; do not promote to production until `soil_ground` `val`/`test` top-up and confidence-abstention calibration are completed.

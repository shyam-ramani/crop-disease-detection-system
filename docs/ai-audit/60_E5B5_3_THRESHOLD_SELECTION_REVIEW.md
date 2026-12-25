# E5-B5.3 Final Crop/Leaf Gate Threshold Selection Review

**Date:** 2026-12-25  
**Scope:** Validation-only (`val/`, `n = 2,251`; `test/` untouched) comparison of `tau_margin` in `{0.30, 0.40, 0.50}` with `tau_conf = 0.0`  
**Candidate Config (Separate Versioned Artifact):** [crop_gate_e5b2_calibrated_v2_config.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/inference_artifacts/configs/crop_gate_e5b2_calibrated_v2_config.json) *(preserves `crop_gate_e5b2_config.json` and `calibrated_v1` untouched)*

---

## 1. Validation Comparison (`val/`, `n = 2,251`)

| Metric | `tau_margin = 0.30` | `tau_margin = 0.40` | `tau_margin = 0.50` |
| :--- | :---: | :---: | :---: |
| **Coverage (Accepted / Total)** | **`0.9853`** (`2,218 / 2,251`) | `0.9805` (`2,207 / 2,251`) | `0.9782` (`2,202 / 2,251`) |
| **Abstentions (`uncertain`)** | **`33`** | `44` | `49` |
| **Selective Accuracy (Accepted)** | `0.9878` | `0.9882` | `0.9891` |
| **Cotton FRR (`n = 490`)** | `1 / 490` (`0.0020`) | `1 / 490` (`0.0020`) | `1 / 490` (`0.0020`) |
| **Groundnut FRR (`n = 712`)** | **`10 / 712` (`0.0140`)** | `13 / 712` (`0.0183`) | `14 / 712` (`0.0197`) |
| **Other-Crop FAR (`n = 886`)** | `3 / 886` (`0.0034`) | `3 / 886` (`0.0034`) | `3 / 886` (`0.0034`) |
| **Non-Plant Target Leakage (`n = 163`)** | `0 / 163` (`0.0000`) | `0 / 163` (`0.0000`) | `0 / 163` (`0.0000`) |
| **Correct Target Rejected (`Cotton / Groundnut`)** | **`1 / 6`** | `1 / 9` | `1 / 10` |
| **Per-Class Coverage (`cot / gnd / oth / np`)** | `0.9980 / 0.9874 / 0.9865 / 0.9325` | `0.9980 / 0.9831 / 0.9797 / 0.9202` | `0.9980 / 0.9817 / 0.9774 / 0.9080` |

### Source-Wise Abstention Rates (`val/`)
- **0.0% abstention across all 3 thresholds:** `chilli_mendeley_resized_raw`, `mendeley_cotton_ripon`, `tomato_mendeley_real_world`, `wheat_mendeley_leaf`, `wheat_mendeley_nitrogen_leaf_rust`.
- **Thresholds differences:**
  - `groundnut_mendeley_10361`: `0.0175` (`0.30`) -> `0.0240` (`0.40`) -> `0.0262` (`0.50`)
  - `plantdoc`: `0.0340` (`0.30`) -> `0.0510` (`0.40`) -> `0.0538` (`0.50`)
  - `tomato_mendeley_khan`: `0.0000` (`0.30`, `0.40`) -> `0.0625` (`0.50`)
  - `wikimedia_commons:other_objects`: `0.1489` (`0.30`) -> `0.1702` (`0.40`) -> `0.2128` (`0.50`)
  - `wikimedia_commons:hands_tools`: `0.0000` (`0.30`) -> `0.0185` (`0.40`, `0.50`)
  - `wikimedia_commons:soil_ground` (`n=4`): `0.2500` across all 3.

### 4×5 Confusion Matrices After Abstention (`rows=true [cot, gnd, oth, np]`, `cols=[cot, gnd, oth, np, uncertain]`)
- **`tau_margin = 0.30`:** `[[489, 0, 0, 0, 1], [0, 702, 0, 1, 9], [3, 0, 869, 2, 12], [0, 0, 21, 131, 11]]`
- **`tau_margin = 0.40`:** `[[489, 0, 0, 0, 1], [0, 699, 0, 1, 12], [3, 0, 863, 2, 18], [0, 0, 20, 130, 13]]`
- **`tau_margin = 0.50`:** `[[489, 0, 0, 0, 1], [0, 698, 0, 1, 13], [3, 0, 862, 1, 20], [0, 0, 19, 129, 15]]`

---

## 2. Resolution of the Groundnut `13` vs. `14` Discrepancy

- **Definition of Groundnut FRR:** Fraction of true `groundnut_leaf` samples (`n = 712`) **not** accepted as `groundnut_leaf`, i.e. `(unabstained wrong-class predictions + abstentions) / 712`.
- **Exact Breakdown at `tau_margin = 0.50`:**
  - `13` Groundnut samples abstained (`10` originally correct `groundnut_leaf` predictions + `3` originally misclassified as `other_crop_leaf`), and
  - `1` unabstained Groundnut sample (`groundnut_mendeley_10361/.../IMG_1211.JPG`) was misclassified as `non_plant` (`conf = 0.8156`, `margin = 0.6988 >= 0.50`).
  - **Total Groundnut FRR = `(13 + 1) / 712 = 14 / 712 = 0.0197` (`1.97%`).**
- At `tau_margin = 0.30`, `9` Groundnut samples abstain (`6` originally correct + `3` `other_crop_leaf` errors) + the same `1` `non_plant` error = **`10 / 712 = 0.0140` (`1.40%`)**.

---

## 3. Decision & Recommendation

**Verdict: Select `0.30` (`tau_conf = 0.0`, `tau_margin = 0.30`)**

1. **Identical Validation Safety:** `tau_margin = 0.30` achieves the exact same `other_crop_far` (`3 / 886 = 0.0034`) and observed `non_plant_target_leak` (`0 / 163 = 0.0000`) as `0.40` and `0.50`.
2. **Lower Supported-Crop Rejection:** Cuts Groundnut FRR from `1.97%` (`14/712`) to `1.40%` (`10/712`), preserving `4` more originally correct Groundnut samples and raising overall coverage from `97.82%` to `98.53%` (`selective_acc = 0.9878`).
3. **Exported Candidate:** Saved separately as [crop_gate_e5b2_calibrated_v2_config.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/inference_artifacts/configs/crop_gate_e5b2_calibrated_v2_config.json). *(Note: Zero observed validation `non_plant` target leakage on `n = 163` with only `4` `soil_ground` samples does not guarantee zero future leakage on unseen field/soil images.)*

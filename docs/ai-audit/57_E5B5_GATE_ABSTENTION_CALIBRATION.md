# E5-B5.1 Validation-Only Crop/Leaf Gate Abstention Calibration

**Date:** 2026-12-25  
**Calibration Split:** `val/` ONLY (`n = 2,251`; `test/` completely untouched)  
**Model:** Weighted `MobileNetV3-Small` (`T = 1.6212`)  
**Source Data:** [gate_abstention_val_calibration.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/outputs/gate_abstention_val_calibration.json)  
**Versioned Calibrated Config:** [crop_gate_e5b2_calibrated_v1_config.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/inference_artifacts/configs/crop_gate_e5b2_calibrated_v1_config.json) *(original `crop_gate_e5b2_config.json` preserved untouched with `abstention_threshold: null`)*

---

## Part A — Validation Split Analysis (`n = 2,251`)

- **Unabstained Validation Accuracy:** `0.9827` (`39` errors total).
- **Top-1 Confidence (`p_max`):** `min = 0.4188`, `p05 = 0.8813`, `p25 = 0.9947`, `median = 0.9994`, `mean = 0.9799`.
  - **Correct (`n = 2,212`):** `p05 = 0.9136`, `median = 0.9995`, `mean = 0.9835`.
  - **Incorrect (`n = 39`):** `min = 0.4799`, `p05 = 0.5056`, `p25 = 0.6107`, `median = 0.7876`, `mean = 0.7724`.
- **Top-1 vs. Top-2 Margin:**
  - **All (`n = 2,251`):** `min = 0.0012`, `p05 = 0.7820`, `median = 0.9990`, `mean = 0.9621`.
  - **Incorrect (`n = 39`):** `min = 0.0186`, `p05 = 0.0509`, `p25 = 0.2291`, `median = 0.5853`, `mean = 0.5695`.
- **Per-Class Confidence (`min / p05 / median / mean`):**
  - `cotton_leaf` (`n = 490`): `0.5400 / 0.9883 / 1.0000 / 0.9963`
  - `groundnut_leaf` (`n = 712`): `0.4282 / 0.9225 / 0.9993 / 0.9831`
  - `other_crop_leaf` (`n = 886`): `0.4188 / 0.8728 / 0.9990 / 0.9784`
  - `non_plant` (`n = 163`): `0.4583 / 0.6154 / 0.9886 / 0.9243`
- **Validation Confusion Counts:**
  - `non_plant -> other_crop_leaf`: `24` (blocked from disease classifiers)
  - `other_crop_leaf -> cotton_leaf`: `8`
  - `groundnut_leaf -> other_crop_leaf`: `3`
  - `other_crop_leaf -> non_plant`: `2`
  - `groundnut_leaf -> non_plant`: `1`
  - `non_plant -> cotton_leaf`: `1`

---

## Part B — Candidate Policy Comparison (`val/`, `n = 2,251`)

Safety constraints required on `val/`: `cotton_frr <= 0.02`, `groundnut_frr <= 0.02`, `other_crop_far <= 0.01`, `non_plant_target_leak <= 0.01`.

| Policy | Coverage | Selective Acc | Cotton FRR | Groundnut FRR | Other Crop FAR | Non-Plant Target Leak |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Baseline (no abstention)** | `1.0000` | `0.9827` | `0.0000` | `0.0056` | `0.0090` | `0.0061` |
| **Confidence Only (`tau_conf = 0.65`)** | `0.9845` | `0.9878` | `0.0020` | `0.0154` | `0.0034` | `0.0000` |
| **Confidence Only (`tau_conf = 0.70`)** | `0.9800` | `0.9882` | `0.0020` | `0.0197` | `0.0034` | `0.0000` |
| **Confidence Only (`tau_conf = 0.75`)** | `0.9769` | `0.9895` | `0.0020` | `0.0211` *(exceeds 2%)* | `0.0034` | `0.0000` |
| **Margin Only (`tau_margin = 0.40`)** | `0.9805` | `0.9882` | `0.0020` | `0.0183` | `0.0034` | `0.0000` |
| **Margin Only (`tau_margin = 0.50`)** *(SELECTED)* | **`0.9782`** | **`0.9891`** | **`0.0020`** | **`0.0197`** | **`0.0034`** | **`0.0000`** |
| **Margin Only (`tau_margin = 0.60`)** | `0.9698` | `0.9913` | `0.0020` | `0.0253` *(exceeds 2%)* | `0.0034` | `0.0000` |

### Selected Policy & Source-Wise Rejection (`tau_conf = 0.0`, `tau_margin = 0.50`)
- **Per-Class Coverage:** `cotton_leaf = 0.9980`, `groundnut_leaf = 0.9817`, `other_crop_leaf = 0.9774`, `non_plant = 0.9080` (`49` total abstentions).
- **Safety Impact:** Eliminates `non_plant -> target_crop` leakage on `val/` (`0.0061 -> 0.0000`), cuts `other_crop_far` nearly 3× (`0.0090 -> 0.0034`), and keeps `cotton_frr = 0.0020` and `groundnut_frr = 0.0197`.
- **Rejection Rate by Source (on `val/`):** `1.0000` across all Chilli/Tomato/Wheat Mendeley and Wikimedia non-plant sources, `0.9915` on PlantDoc, `0.0000–0.0031` on Cotton sources, and `0.0039–0.0284` on Groundnut sources.

---

## Part C — Safeguards, Limitations & Verdict

- **Safeguards:** `test/` (`n = 3,164`) was never evaluated or inspected during threshold selection; original `crop_gate_e5b2_config.json` remains untouched (`abstention_threshold: null`).
- **Validation Limitation:** `val/` contains only `4` `wikimedia_commons:soil_ground` images (`0` `mendeley_soilclass`) and `12` `wheat_mendeley_nitrogen_leaf_rust` images; therefore, validation calibration does not verify soil-rich edge cases.
- **Decision:** **CONDITIONAL GO** for isolated stack integration testing using `crop_gate_e5b2_calibrated_v1_config.json` (`tau_margin = 0.50`).

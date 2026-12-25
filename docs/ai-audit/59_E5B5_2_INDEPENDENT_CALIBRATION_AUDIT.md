# E5-B5.2 Independent Gate Calibration Audit

**Date:** 2026-12-25  
**Audited Artifacts:**
- [57_E5B5_GATE_ABSTENTION_CALIBRATION.md](file:///c:/Users/Lenovo/smart-crop-health/docs/ai-audit/57_E5B5_GATE_ABSTENTION_CALIBRATION.md)
- [58_E5B5_GATE_CALIBRATION_TEST_REPORT.md](file:///c:/Users/Lenovo/smart-crop-health/docs/ai-audit/58_E5B5_GATE_CALIBRATION_TEST_REPORT.md)
- [calibrate_gate_abstention.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/calibrate_gate_abstention.py)
- [test_gate_calibration.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/test_gate_calibration.py)
- [gate_abstention_val_calibration.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/outputs/gate_abstention_val_calibration.json)
- [crop_gate_e5b2_calibrated_v1_config.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/inference_artifacts/configs/crop_gate_e5b2_calibrated_v1_config.json)

---

## 1. Independent Recalculation & Code Verification

An independent read-only evaluation pass was executed directly from `crop_gate_e5b2_calibrated_v1_config.json` (`T = 1.6212`, `abstention_threshold = 0.0`, `abstention_margin_threshold = 0.5`) on `val/` (`n = 2,251`):

| Metric | Reported (E5-B5.1) | Independently Recalculated | Match? |
| :--- | :---: | :---: | :---: |
| Validation Samples (`val/`) | `2,251` | `2,251` | **Exact** |
| Coverage | `0.9782` | `0.9782` | **Exact** |
| Selective Accuracy | `0.9891` | `0.9891` | **Exact** |
| Abstentions | `49` | `49` | **Exact** |
| Cotton FRR | `0.0020` | `0.0020` | **Exact** |
| Groundnut FRR | `0.0197` | `0.0197` | **Exact** |
| Other-Crop FAR | `0.0034` | `0.0034` | **Exact** |
| Non-Plant Target Leakage | `0.0000` | `0.0000` | **Exact** |

- **Margin, Ordering & Comparison Operators:** Verified in `calibrate_gate_abstention.py` (`order = np.argsort(-probs)`, `margin = probs[top1] - probs[top2]`, `abstain = (p_max < tau_conf) or (margin < tau_margin)`). Boundary equality (`margin == tau_margin`) accepts; strictly `<` abstains.
- **`tau_conf = 0.0` Behavior:** Verified that `p_max >= 0.0` is always `True` (`p_max < 0.0` is always `False`) for valid non-negative probability vectors, genuinely disabling confidence-based rejection.
- **Validation-Only Isolation:** Confirmed `calibrate_gate_abstention.py` filters `gate_manifest.csv` strictly to `r["split"] == "val"` (`test/` was never loaded or referenced).
- **Config Compatibility:** `crop_gate_e5b2_calibrated_v1_config.json` matches the weighted `MobileNetV3-Small` checkpoint (`ef001df6...df051474`), 4-class order, `T=1.6212`, and E1 `224x224` preprocessing, while leaving original `crop_gate_e5b2_config.json` untouched (`abstention_threshold: null`).

---

## 2. Investigation of Groundnut FRR Increase (`0.56% -> 1.97%`) & Margin `0.50` Sensitivity

- **What Changed on `val/` (`n = 712`):**
  - At baseline (`tau_margin = 0.0`), Groundnut had `4 / 712` (`0.0056`) false rejections (`3` -> `other_crop_leaf`, `1` -> `non_plant` at `conf=0.8156, margin=0.6988`).
  - At `tau_margin = 0.50`, **`13` Groundnut images abstained** (`12` from `groundnut_mendeley_10361`, `1` from `groundnut_mendeley_1720`): `10` of these `13` were **originally correct** `groundnut_leaf` predictions (`conf` `0.4282–0.6995`, `margin` `0.1331–0.4124`), plus the `3` `other_crop_leaf` errors (`+1` unabstained `non_plant` error = `14 / 712 = 0.0197`).
- **Is `tau_margin = 0.50` Overly Aggressive?**
  - In `gate_abstention_val_calibration.json`, **`tau_margin = 0.30` and `0.40` already achieve the exact same `other_crop_far = 0.0034` and `non_plant_target_leak = 0.0000`** on `val/` as `0.50`, while keeping `groundnut_frr` lower (`0.0140` at `0.30`, `0.0183` at `0.40` vs `0.0197` at `0.50`) and `coverage` higher (`0.9853` vs `0.9782`).
  - Selecting `0.50` purely to gain `+0.0013` selective accuracy (`0.9878 -> 0.9891`) pushes `groundnut_frr` to `1.97%`, leaving virtually zero safety margin below the `2.0%` limit on `groundnut_mendeley_10361`.

---

## 3. Source Coverage & Zero Non-Plant Leakage Assessment

- **Underrepresented Validation Sources:** `val/` contains only `4` `wikimedia_commons:soil_ground` images (`0` `mendeley_soilclass`) and `12` `wheat_mendeley_nitrogen_leaf_rust` images.
- **Statistical Caveat on `0.0000` Non-Plant Leakage:** Observing `0 / 163` target-crop leaks on `val/` gives a 95% upper confidence bound of ~`1.84%` (`3 / 163`) and relies on only `4` `soil_ground` validation images. It does **not** prove `0%` leakage on unseen soil or cluttered field uploads.

---

## 4. Audit Verdict: **CONDITIONAL PASS**

- **PASS on integrity & reproducibility:** All calculations, validation-only isolation, `tau_conf = 0.0` behavior, and config compatibility are **100% independently verified** with zero test-set leakage.
- **CONDITIONAL on two operational caveats:**
  1. `tau_margin = 0.50` sits at `groundnut_frr = 1.97%` (mostly `groundnut_mendeley_10361`); `tau_margin = 0.30–0.40` offers a safer FRR margin with identical validation FAR/leakage.
  2. `non_plant_target_leak = 0.0000` is bounded by `n = 163` (`soil_ground = 4`) in `val/` and must be re-verified once `soil_ground` `val`/`test` representation is expanded.

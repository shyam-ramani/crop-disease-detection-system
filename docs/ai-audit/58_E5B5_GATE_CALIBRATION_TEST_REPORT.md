# E5-B5.1 Gate Calibration Test Report

**Date:** 2026-12-25  
**Test Suite:** [test_gate_calibration.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/test_gate_calibration.py)  
**Policy Helper:** [calibrate_gate_abstention.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/calibrate_gate_abstention.py)

---

## 1. Test Execution Summary

```powershell
ml\.venv\Scripts\python.exe -m unittest -v ml/experiments/e5b2/test_gate_calibration.py
```

- **Result:** **`7/7` tests passed (`Ran 7 tests in 0.008s - OK`)**.

---

## 2. Test Coverage Matrix

| Test Case | Verified Behavior | Status |
| :--- | :--- | :---: |
| `test_original_e5b5_config_untouched` | Confirms `crop_gate_e5b2_config.json` still has `abstention_threshold: null` while `calibrated_v1` is separate | **PASS** |
| `test_confident_supported_crop` | `[0.95, 0.02, 0.02, 0.01]` -> accepted as `cotton_leaf` (`abstained=False`) | **PASS** |
| `test_low_confidence_prediction` | `[0.52, 0.25, 0.13, 0.10]` with `tau_conf=0.70` -> abstains as `uncertain` | **PASS** |
| `test_low_margin_prediction` | `[0.65, 0.30, 0.03, 0.02]` (`margin=0.35 < 0.50`) -> abstains as `uncertain` | **PASS** |
| `test_unsupported_crop` | `[0.02, 0.03, 0.92, 0.03]` -> `other_crop_leaf` (`abstained=False`) | **PASS** |
| `test_non_plant` | `[0.01, 0.01, 0.06, 0.92]` -> `non_plant` (`abstained=False`) | **PASS** |
| `test_invalid_probabilities` | Rejects sum != 1, negative, NaN, and wrong-length vectors with `ValueError` | **PASS** |

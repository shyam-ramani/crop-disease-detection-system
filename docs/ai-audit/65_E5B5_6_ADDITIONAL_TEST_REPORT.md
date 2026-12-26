# E5-B5.6 Additional Audit Test Report

**Date:** 2026-12-25  
**New Audit Test File:** [test_reliability_pipeline_audit.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/test_reliability_pipeline_audit.py)  
**Command Executed:**
```powershell
ml\.venv\Scripts\python.exe -m unittest -v ml/experiments/e5b2/test_reliability_pipeline.py ml/experiments/e5b2/test_reliability_pipeline_audit.py ml/experiments/e5b2/test_inference_parity.py ml/experiments/e5b2/test_gate_calibration.py
```
**Result:** **`31/31` tests passed (`Ran 31 tests in 5.695s - OK`)**

---

## 1. New Additional Audit Tests (`test_reliability_pipeline_audit.py`)

| Test Method | Coverage | Result |
| :--- | :--- | :---: |
| `test_individual_artifact_hash_mismatches` | Individually tampers with each of the 5 binary artifacts (`cotton_e3a`, `groundnut_e4`, `gate_weighted`, `cotton_e5_ood_params.npz`, `groundnut_e5_ood_params.npz`) and asserts `ValueError` | **PASS** (5/5 subtests) |
| `test_ood_detector_failure_nan_fails_closed` | Injects `NaN` into `ood_arrays["cotton"]["means"]` and verifies `INTERNAL_ERROR` + `disease_prediction=None` | **PASS** |
| `test_disease_classifier_failure_fails_closed` | Injects `RuntimeError` and `NaN` logits into `_disease_and_ood_forward` and verifies `INTERNAL_ERROR` + `disease_prediction=None` | **PASS** |
| `test_unexpected_crop_gate_output_fails_closed` | Injects an unexpected gate class `"unexpected_class"`, asserts `_disease_and_ood_forward` is not called and `status == "REJECTED_UNSUPPORTED_CROP"` | **PASS** |
| `test_empty_and_malformed_image_inputs` | Tests 0-byte `.jpg` file, `None`, `int`, and raw `bytes`; all return `INTERNAL_ERROR` + `disease_prediction=None` | **PASS** |
| `test_no_disease_inference_after_upstream_rejections` | Asserts `_disease_and_ood_forward.assert_not_called()` across `REJECTED_QUALITY`, `REJECTED_UNSUPPORTED_CROP`, `REJECTED_NON_PLANT`, and `REJECTED_LOW_GATE_MARGIN` | **PASS** |

---

## 2. Full Suite Totals

- `test_reliability_pipeline.py`: `14/14` passed
- `test_reliability_pipeline_audit.py`: `6/6` passed
- `test_inference_parity.py`: `4/4` passed
- `test_gate_calibration.py`: `7/7` passed
- **Total:** **`31/31` passed (`OK`)**

# E5-B5.5 Reliability Pipeline Test Report

**Date:** 2026-12-25  
**Command Executed:**
```powershell
ml\.venv\Scripts\python.exe -m unittest -v ml/experiments/e5b2/test_reliability_pipeline.py ml/experiments/e5b2/test_inference_parity.py ml/experiments/e5b2/test_gate_calibration.py
```
**Result:** **`25/25` tests passed (`Ran 25 tests in 3.688s - OK`)**

---

## 1. 14-Scenario Pipeline Test Matrix (`test_reliability_pipeline.py`)

| # | Scenario | Type | Expected Outcome | Result |
| :-: | :--- | :---: | :--- | :---: |
| 1 | Valid Cotton leaf (`test/` image) | **GENUINE** | `ACCEPTED`, `detected_crop="cotton_leaf"`, `disease_prediction != None` | **PASS** |
| 2 | Valid Groundnut leaf (`test/` image) | **GENUINE** | `ACCEPTED`, `detected_crop="groundnut_leaf"`, `disease_prediction != None` | **PASS** |
| 3 | Blurry image (`GaussianBlur(radius=8.0)`) | **GENUINE** | `REJECTED_QUALITY`, `disease_prediction=None` | **PASS** |
| 4 | Invalid / corrupted image bytes | **SIMULATED** | `INTERNAL_ERROR`, `disease_prediction=None` | **PASS** |
| 5 | Unsupported crop (`other_crop_leaf` `test/` image) | **GENUINE** | `REJECTED_UNSUPPORTED_CROP`, `disease_prediction=None` | **PASS** |
| 6 | Non-plant image (`wikimedia_commons:environment` `test/`) | **GENUINE** | `REJECTED_NON_PLANT`, `disease_prediction=None` | **PASS** |
| 7 | Low crop-gate margin (`margin=0.20 < 0.30`) | **SIMULATED** | `REJECTED_LOW_GATE_MARGIN`, `detected_crop="uncertain"`, `disease_prediction=None` | **PASS** |
| 8 | Exact boundary `margin == 0.30` (`0.64 - 0.34`) | **SIMULATED** | Passes Layer 2 (`ACCEPTED`, `detected_crop="cotton_leaf"`) | **PASS** |
| 9 | OOD Cotton-like off-manifold embedding | **SIMULATED** | `REJECTED_OOD`, `disease_prediction=None` | **PASS** |
| 10 | OOD Groundnut-like off-manifold embedding | **SIMULATED** | `REJECTED_OOD`, `disease_prediction=None` | **PASS** |
| 11 | Missing checkpoint | **SIMULATED** | Fails closed (`FileNotFoundError`) | **PASS** |
| 12 | Corrupted / tampered checkpoint (SHA-256 mismatch) | **SIMULATED** | Fails closed (`ValueError`) | **PASS** |
| 13 | Missing OOD `.npz` artifact | **SIMULATED** | Fails closed (`FileNotFoundError`) | **PASS** |
| 14 | Invalid / `NaN` gate probabilities | **SIMULATED** | Fails closed (`INTERNAL_ERROR`, `disease_prediction=None`) | **PASS** |

---

## 2. Existing Parity & Calibration Suites

- **`test_inference_parity.py`:** `4/4` passed (`cpu_crop_gate_parity`, `cpu_disease_and_ood_parity_with_original_experiments`, `quality_gate_threshold_parity`, `missing_or_corrupted_artifacts_fail_safely`).
- **`test_gate_calibration.py`:** `7/7` passed (`original_e5b5_config_untouched`, `confident_supported_crop`, `low_confidence_prediction`, `low_margin_prediction`, `unsupported_crop`, `non_plant`, `invalid_probabilities`).

---

## 3. Unresolved Blockers & Final Verdict

- **Unresolved Blockers for Production (Out of E5-B5.5 Scope):**
  1. `soil_ground` `val`/`test` representation (`n=4` / `n=6`) remains sparse.
  2. `unknown_disease` (`n=0`) real field evaluation has not yet been performed.
  3. FastAPI `/v2/predict/{crop}` route integration is intentionally deferred to a separate approved task.
- **Final Verdict for E5-B5.5 Isolated Pipeline:** **PASS** *(isolated reliability pipeline implementation and all 25 unit/parity/integration tests pass; not promoted to production)*.

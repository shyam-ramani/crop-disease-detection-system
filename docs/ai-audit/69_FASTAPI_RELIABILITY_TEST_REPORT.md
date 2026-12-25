# E5-B6.2 FastAPI Reliability Pipeline Test Report

**Date:** 2026-12-25  
**Command Executed:**
```powershell
ai-service\venv\Scripts\python.exe -m pytest -v ai-service\tests
```
**Result:** **`11/11` tests passed (`11 passed, 1 warning in 7.58s`)**

---

## 1. Exact v1 Regression Results (`8/8` Passed)

- `test_api_integration.py::test_real_checkpoints_lifespan_and_predictions` — **PASSED**
- `test_api_unit.py::test_health_and_models` — **PASSED**
- `test_api_unit.py::test_predict_cotton_and_groundnut_top3` — **PASSED**
- `test_api_unit.py::test_low_confidence_response` — **PASSED**
- `test_api_unit.py::test_invalid_empty_and_corrupt_files` — **PASSED**
- `test_api_unit.py::test_unsupported_format_bmp` — **PASSED**
- `test_api_unit.py::test_oversized_upload` — **PASSED**
- `test_api_unit.py::test_model_unavailable_returns_503` — **PASSED**

---

## 2. Exact v2 Reliability Test Results (`3/3` Test Functions Passed)

| Test Function (`test_v2_reliability.py`) | Scenarios Verified | Result |
| :--- | :--- | :---: |
| `test_v2_disabled_by_default_and_v1_unaffected` | `ENABLE_V2_RELIABILITY_PIPELINE=false` default; `/v2/health` reports `enabled=false, ready=false`; `/v2/predict/cotton` returns `404` | **PASSED** |
| `test_v2_missing_and_corrupted_artifacts_fail_closed` | Tampered gate checkpoint causes `load_all()` to fail closed (`ready=false`), `/v2/predict/cotton` returns `503` | **PASSED** |
| `test_v2_full_pipeline_scenarios_and_lifecycle` | Valid Cotton & Groundnut (`ACCEPTED`), unsupported crop & crop mismatch (`REJECTED_UNSUPPORTED_CROP`), non-plant (`REJECTED_NON_PLANT`), blurry & dark (`REJECTED_QUALITY`), low margin (`REJECTED_LOW_GATE_MARGIN`), OOD (`REJECTED_OOD`), pipeline exception (`INTERNAL_ERROR`, `disease_prediction=null`), `400`/`415`/`404`/`413` validation errors, `8` concurrent requests via `ThreadPoolExecutor`, and shutdown cleanup (`app.state.reliability_manager is None`) | **PASSED** |

---

## 3. Final Verdict

- **Verdict:** **PASS** *(for isolated FastAPI `/v2` reliability integration behind `ENABLE_V2_RELIABILITY_PIPELINE=false`; v1 regression 8/8 passed, v2 integration 3/3 passed; not deployed to production)*.

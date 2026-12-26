# E5-B6.3 Independent Audit Test Report

**Date:** 2026-12-25  
**Command Executed Independently (Read-Only):**
```powershell
ai-service\venv\Scripts\python.exe -m pytest -v ai-service\tests
```
**Result:** **`11/11` passed (`11 passed, 1 warning in 6.54s`)**

---

## 1. Independent Test Verification

| Test File | Test Case | Result |
| :--- | :--- | :---: |
| `test_api_integration.py` | `test_real_checkpoints_lifespan_and_predictions` | **PASSED** |
| `test_api_unit.py` | `test_health_and_models` | **PASSED** |
| `test_api_unit.py` | `test_predict_cotton_and_groundnut_top3` | **PASSED** |
| `test_api_unit.py` | `test_low_confidence_response` | **PASSED** |
| `test_api_unit.py` | `test_invalid_empty_and_corrupt_files` | **PASSED** |
| `test_api_unit.py` | `test_unsupported_format_bmp` | **PASSED** |
| `test_api_unit.py` | `test_oversized_upload` | **PASSED** |
| `test_api_unit.py` | `test_model_unavailable_returns_503` | **PASSED** |
| `test_v2_reliability.py` | `test_v2_disabled_by_default_and_v1_unaffected` | **PASSED** |
| `test_v2_reliability.py` | `test_v2_missing_and_corrupted_artifacts_fail_closed` | **PASSED** |
| `test_v2_reliability.py` | `test_v2_full_pipeline_scenarios_and_lifecycle` | **PASSED** |

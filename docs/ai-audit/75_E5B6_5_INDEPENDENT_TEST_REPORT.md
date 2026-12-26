# E5-B6.5 Independent Test Report

**Date:** 2026-12-25  
**Command Executed Independently (Read-Only):**
```powershell
ai-service\venv\Scripts\python.exe -m pytest -v ai-service\tests
```
**Result:** **`16 passed, 1 skipped` (`17` collected, `9.12s`)**

---

## 1. Test Breakdown

| Test File | Passed | Skipped | Notes |
| :--- | :---: | :---: | :--- |
| `ai-service/tests/test_api_integration.py` | 1 | 0 | Real v1 checkpoints & predictions |
| `ai-service/tests/test_api_unit.py` | 7 | 0 | v1 endpoints, validation & error handling |
| `ai-service/tests/test_security_hardening.py` | 5 | 1 | `test_symlink_escape_rejected` **SKIPPED** (Windows non-elevated symlink privilege limitation) |
| `ai-service/tests/test_v2_reliability.py` | 3 | 0 | v2 flag, fail-closed init, full scenarios & concurrency |
| **Total** | **16** | **1** | **Zero failures** |

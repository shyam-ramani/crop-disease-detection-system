# E5-B6.4 Security Hardening Test Report

**Date:** 2026-12-25  
**Command Executed:**
```powershell
ai-service\venv\Scripts\python.exe -m pytest -v ai-service\tests
```
**Result:** **`16 passed, 1 skipped` (`17` collected, `10.78s`)**

---

## 1. Exact Test Results by Suite

| Suite | Passed | Skipped | Details |
| :--- | :---: | :---: | :--- |
| `test_api_integration.py` | 1 | 0 | v1 real-checkpoint lifespan & Cotton/Groundnut prediction |
| `test_api_unit.py` | 7 | 0 | v1 health, models, top-3, low-confidence, invalid/oversized/503 |
| `test_v2_reliability.py` | 3 | 0 | v2 default disabled (`404`), corrupted artifact (`503`), full 12+ scenario & concurrency test |
| `test_security_hardening.py` | 5 | 1 | `test_valid_relative_paths_and_hashes_succeed`, `test_dotdot_traversal_rejected_and_fails_closed`, `test_absolute_path_outside_root_rejected`, `test_missing_artifact_fails_closed`, `test_health_visibility_across_v2_states` **PASSED**; `test_symlink_escape_rejected` **SKIPPED** (Windows non-elevated account lacks `os.symlink` privilege) |
| **Total** | **16** | **1** | **`16 passed, 1 skipped`** |

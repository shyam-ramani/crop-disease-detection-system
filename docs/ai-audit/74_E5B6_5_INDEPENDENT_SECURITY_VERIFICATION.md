# E5-B6.5 Independent Security Hardening Verification

**Date:** 2026-12-25  
**Audit Type:** Read-Only Independent Verification of E5-B6.4 (`ai-service/`)  
**Inspected Files:**
- [ai-service/app/services/reliability_manager.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/services/reliability_manager.py)
- [ai-service/app/schemas/prediction.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/schemas/prediction.py)
- [ai-service/app/api/routes.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/api/routes.py)
- [ai-service/app/api/v2_routes.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/api/v2_routes.py)
- [ai-service/app/main.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/main.py)
- [ai-service/tests/test_security_hardening.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/tests/test_security_hardening.py)

---

## 1. Independent Verification Matrix (All 10 Checks)

| # | Verification Requirement | Verified Evidence | Finding / Severity |
| :-: | :--- | :--- | :--- |
| 1 | **`realpath()` & `commonpath()` reject traversal and external absolute paths** | `reliability_manager.py` lines 128–137: rejects empty/non-str, `os.path.isabs()`, and `os.path.commonpath([root_real, target_real]) != root_real` or `target_real == root_real`. Verified by `test_dotdot_traversal_rejected_and_fails_closed` and `test_absolute_path_outside_root_rejected`. | **PASS** |
| 2 | **Symlink escape rejection** | `os.path.realpath()` resolves symlinks prior to `commonpath()` by code inspection (`lines 133–135`), **but** `test_symlink_escape_rejected` was **`SKIPPED`** on this non-elevated Windows host because `os.symlink()` raised `OSError` (requires elevated privilege or Developer Mode). Live symlink execution should be re-run in Linux CI. | **INFORMATIONAL** *(Windows test limitation)* |
| 3 | **All checkpoints & OOD artifacts use containment before reading** | Confirmed `_resolve_contained_path()` wraps `self.gate_config_relpath` (`line 169`), `quality_gate_e5b1_config.json` (`line 175`), `cotton_e3a_config.json` / `groundnut_e4_config.json` (`line 180`), `cfg["checkpoint_relpath"]` (`line 147`), `ood_cfg` (`line 185`), and `ood_cfg["params_npz"]` (`line 186`). | **PASS** |
| 4 | **SHA-256 verification intact** | `_sha256_file(ckpt_path) != cfg["checkpoint_sha256"]` (`line 150`) and `_sha256_file(npz_path) != ood_cfg["params_npz_sha256"]` (`line 189`) run immediately after containment and before `torch.load` / `np.load`. | **PASS** |
| 5 | **Legitimate relative paths work** | Verified by `test_valid_relative_paths_and_hashes_succeed` (`ready=True`, `error=None`). | **PASS** |
| 6 | **`/health` & `/v2/health` across v2 states** | `routes.py` lines 13–30 & `v2_routes.py` lines 16–28 verified by `test_health_visibility_across_v2_states` for disabled (`healthy`, `v2_pipeline_ready=False`), enabled+ready (`healthy`, `v2_pipeline_ready=True`), and enabled+failed (`degraded`, `v2_pipeline_ready=False`). | **PASS** |
| 7 | **v1 `/health` & prediction compatibility** | `HealthResponse` adds `v2_pipeline_ready: bool = False` with default; all `8/8` existing v1 tests pass unmodified. | **PASS** |
| 8 | **No secrets, paths, or hashes leaked on health** | Verified in `test_health_visibility_across_v2_states` and code inspection: `/health` and `/v2/health` expose only booleans, status, device, crop names, and model version tags. | **PASS** |
| 9 | **Timeout investigation soundness** | Report 72 correctly identifies that Python/PyTorch worker threads in `anyio.to_thread.run_sync` cannot be preemptively killed and recommends `asyncio.Semaphore` admission control + pre-lock cancellation checks over arbitrary mid-flight timeouts. | **PASS** |
| 10 | **Complete pytest suite runs independently** | `16 passed, 1 skipped` in `9.12s` (see Report 75). | **PASS** |

---

## 2. Final Verdict

- **Verdict:** **PASS** *(zero CRITICAL/HIGH/MEDIUM/LOW defects found; one INFORMATIONAL platform limitation noted for `test_symlink_escape_rejected` skipped on non-elevated Windows, which should be executed in Linux CI before production deployment)*.

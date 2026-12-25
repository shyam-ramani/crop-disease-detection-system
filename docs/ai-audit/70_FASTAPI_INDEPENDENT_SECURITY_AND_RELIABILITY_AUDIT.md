# E5-B6.3 Independent FastAPI Security & Reliability Audit

**Date:** 2026-12-25  
**Audit Type:** Read-Only Independent Audit of E5-B6.2 (`ai-service/`)  
**Inspected Files:**
- [ai-service/app/core/config.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/core/config.py)
- [ai-service/app/schemas/reliability.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/schemas/reliability.py)
- [ai-service/app/services/reliability_manager.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/services/reliability_manager.py)
- [ai-service/app/api/v2_routes.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/api/v2_routes.py)
- [ai-service/app/main.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/main.py)
- [ai-service/app/api/routes.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/api/routes.py)
- [ai-service/tests/test_v2_reliability.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/tests/test_v2_reliability.py)

---

## 1. Audit Matrix (18 Critical Areas)

| # | Audit Area | Findings & Exact Code Evidence | Severity |
| :-: | :--- | :--- | :---: |
| 1 | **V1 Compatibility** | `routes.py` & `schemas/prediction.py` unchanged; `8/8` v1 regression tests pass | **PASS** |
| 2 | **Feature Flag Behavior** | `config.py` lines 25–27: defaults `false`; malformed values (e.g. `"yes"`, `"1"`) safely evaluate to `False` | **PASS** |
| 3 | **Startup & Shutdown Lifecycle** | `main.py` lines 30–44: loads once in `lifespan`, unloads in `finally:` (`app.state.reliability_manager = None`) | **PASS** |
| 4 | **SHA-256 Verification** | `reliability_manager.py` lines 139, 178: verifies Gate, Cotton, Groundnut checkpoints + both OOD `.npz` files before `ready = True` | **PASS** |
| 5 | **Path Traversal / Unsafe Paths** | `reliability_manager.py` lines 136, 158, 175 use `os.path.join(self.artifacts_dir, ...)` without `os.path.commonpath` containment check against `..` in JSON configs (mitigated by SHA-256 + local trusted configs) | **LOW** |
| 6 | **Partial Init Prevention** | `reliability_manager.py` lines 190–194: `load_all()` calls `self.unload()` & sets `ready = False` on any exception; `v2_routes.py` line 47 returns `503` | **PASS** |
| 7 | **Concurrency Safety** | `reliability_manager.py` lines 101, 205, 214: `threading.Lock` serializes `_gate_probs` and `_disease_and_ood_forward` | **PASS** |
| 8 | **Event Loop Non-Blocking** | `v2_routes.py` line 55: offloads `rm.predict` via `await anyio.to_thread.run_sync(...)` | **PASS** |
| 9 | **Timeout & Cancellation** | `anyio.to_thread.run_sync` has no per-request inference timeout; queued requests wait on `self._lock` under heavy load | **INFORMATIONAL** |
| 10 | **Upload Validation** | `v2_routes.py` line 53 -> `validate_and_load_rgb`: `<= 10 MB` (`413`), `JPEG/PNG/WEBP` (`415`), `50 MP` guard, `im.verify()`, `rgb_image.close()` | **PASS** |
| 11 | **Null Disease on Rejection** | All `REJECTED_*` and `INTERNAL_ERROR` paths in `reliability_manager.py` set `"disease_prediction": None` | **PASS** |
| 12 | **No Fabricated Disease Labels** | Confirmed across all 5 rejection branches and exception handlers | **PASS** |
| 13 | **NaN / Inf / Unexpected Outputs** | `reliability_manager.py` lines 69, 343, 355 validate finiteness & unit sum; `NaN` OOD scores raise `ValueError` -> `INTERNAL_ERROR` | **PASS** |
| 14 | **Error Info Disclosure** | Generic error strings in `reliability_manager.py` & `v2_routes.py`; no local paths or secrets exposed in HTTP responses | **PASS** |
| 15 | **Health / Readiness Endpoints** | `/v2/health` exposes only `enabled`, `ready`, `device`, `model_versions`; however `/health` (`routes.py`) does not reflect failed v2 startup when flag is `true` | **LOW** |
| 16 | **Versions, Classes, Preprocessing, Thresholds** | Matches `calibrated_v2` (`T=1.6212`, `tau_margin=0.30`), Cotton `E3-A` (`T=0.6496`), Groundnut `E4` (`T=0.8007`), `Resize(256, BILINEAR)->CenterCrop(224)`, OOD `w=0.50` | **PASS** |
| 17 | **NumPy Laplacian Parity** | `np.pad(gray, 1, mode="symmetric")` matches `scipy.ndimage.convolve(..., mode="reflect")` with `max_abs_diff = 0.0` across 30 real Cotton/Groundnut `test/` images | **PASS** |
| 18 | **Test Genuineness** | Real checkpoints/images used for Cotton, Groundnut, `other_crop_leaf`, `non_plant`, blurry/dark, `400/415/404/413`, tampered `.pt` `503`, `8` concurrent calls; mocks used appropriately for margin `< 0.30`, OOD injection, and exception injection | **PASS** |

---

## 2. Summary of Findings & Verdict

- **CRITICAL / HIGH / MEDIUM Issues:** **`0`**
- **LOW Issues (`2`):**
  1. Add `os.path.commonpath` path-containment check in `reliability_manager.py` (`lines 136, 158, 175`) before production rollout.
  2. Surface `v2_pipeline_ready` on `/health` (`routes.py`) when `ENABLE_V2_RELIABILITY_PIPELINE=true` so container healthchecks detect v2 init failures.
- **INFORMATIONAL (`1`):** Consider an explicit request-level inference timeout before production deployment.
- **Final Verdict:** **PASS** *(isolated FastAPI v2 integration is secure, fail-closed, and backward-compatible; software correctness verified, **not** a claim of production model readiness)*.

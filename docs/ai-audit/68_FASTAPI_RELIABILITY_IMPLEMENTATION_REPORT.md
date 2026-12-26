# E5-B6.2 FastAPI Reliability Pipeline Implementation Report

**Date:** 2026-12-25  
**Scope:** Isolated `/v2` integration inside `ai-service/` (no backend, frontend, Member 2, dataset, or v1 contract changes)  
**Status:** Implemented & Tested (Flag Disabled by Default — Not Deployed to Production)

---

## 1. Files Created & Modified

| File | Action | Purpose |
| :--- | :---: | :--- |
| [ai-service/app/core/config.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/core/config.py) | Modified | Added `ENABLE_V2_RELIABILITY_PIPELINE` (default `false`), `RELIABILITY_ARTIFACTS_DIR`, and `RELIABILITY_GATE_CONFIG_RELPATH` |
| [ai-service/app/schemas/reliability.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/schemas/reliability.py) | Created | Pydantic models `ReliabilityV2Response`, `V2HealthResponse`, `QualityFlagsV2`, `DiseasePredictionV2`, `OodMetricsV2` |
| [ai-service/app/services/reliability_manager.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/services/reliability_manager.py) | Created | Lifecycle-managed, SHA-256-verified, thread-safe 5-stage reliability orchestrator (`Quality -> Gate -> Disease -> OOD`) |
| [ai-service/app/api/v2_routes.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/api/v2_routes.py) | Created | Versioned `GET /v2/health` and `POST /v2/predict/{crop}` endpoints using `anyio.to_thread.run_sync(...)` |
| [ai-service/app/main.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/main.py) | Modified | Lifespan initialization & shutdown cleanup of `app.state.reliability_manager`, plus `v2_router` registration |
| [ai-service/.env.example](file:///c:/Users/Lenovo/smart-crop-health/ai-service/.env.example) | Modified | Documented `ENABLE_V2_RELIABILITY_PIPELINE=false` |
| [ai-service/tests/test_v2_reliability.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/tests/test_v2_reliability.py) | Created | Full v2 integration test suite covering disabled flag, tampered artifacts, all gate/OOD outcomes, concurrency, and lifecycle |

---

## 2. SciPy vs. Pure-NumPy Decision & Parity Evidence

- **Decision:** Implemented **pure-NumPy** 3×3 reflect Laplacian variance in `compute_224_quality_metrics_numpy()` (`np.pad(gray, 1, mode="symmetric")`) rather than adding `scipy` to `ai-service/requirements.txt`.
- **Parity Evidence:** Tested across `30` real `test/` images (`15` Cotton + `15` Groundnut) against `scipy.ndimage.convolve(..., mode="reflect")` in `ml\.venv`:
  - **`n_images = 30`, `max_abs_diff = 0.0`** (exact floating-point parity, including boundary pixels, with zero new dependencies).

---

## 3. Feature Flag, Artifact Verification & Concurrency

- **Feature Flag (`ENABLE_V2_RELIABILITY_PIPELINE=false`):** When disabled (default), `ReliabilityManager` is not loaded, `GET /v2/health` returns `{"enabled": false, "ready": false}`, `POST /v2/predict/{crop}` returns HTTP `404`, and v1 `/predict/{crop}` is 100% unaffected.
- **Artifact Verification:** When enabled, `ReliabilityManager.load_all()` verifies SHA-256 hashes for all 3 checkpoints and both OOD `.npz` files, refuses `null` gate abstention thresholds, and checks class-name ordering before setting `ready=True`. Any failure sets `ready=False` (HTTP `503` on `/v2/predict/{crop}` — never bypasses gates).
- **Concurrency & Lifecycle:** Synchronous PyTorch/PIL inference runs via `anyio.to_thread.run_sync(...)` guarded by a `threading.Lock`; `lifespan` `finally:` calls `reliability_manager.unload()` on shutdown.

---

## 4. Known Limitations & Unresolved Risks

- Real-world `soil_ground` `val`/`test` coverage (`n=4`/`6`) and `unknown_disease` (`n=0`) evaluation remain open dataset gaps outside FastAPI scope.
- Backend `FastApiAiClient` still targets v1 `/predict/{crop}` and was intentionally left untouched.

# E5-B6.4 FastAPI Reliability Security Hardening Report

**Date:** 2026-12-25  
**Scope:** Implemented only the two LOW-priority findings from E5-B6.3 inside `ai-service/` (no backend, frontend, Member 2, dataset, checkpoint, or threshold changes).

---

## 1. Task 1 — Artifact Path Containment (`ai-service/app/services/reliability_manager.py`)

- Added `ReliabilityManager._resolve_contained_path(rel_path)`:
  1. Rejects empty/non-string paths and `os.path.isabs(rel_path)`.
  2. Resolves canonical paths via `os.path.realpath(self.artifacts_dir)` and `os.path.realpath(os.path.join(root_real, rel_path))` (resolving symlinks and `../` segments).
  3. Enforces `os.path.commonpath([root_real, target_real]) == root_real` and `target_real != root_real`, raising `ValueError("Artifact path escapes configured reliability root.")` on any violation.
- Applied `_resolve_contained_path()` to **every** reliability config, checkpoint (`checkpoint_relpath`), and OOD `.npz` (`params_npz`) load in `load_all()` and `_load_and_verify_model()`, preserving existing SHA-256 verification and failing closed (`ready = False`).

---

## 2. Task 2 — Health Endpoint Visibility (`ai-service/app/schemas/prediction.py`, `ai-service/app/api/routes.py`)

- Added `v2_pipeline_ready: bool = False` to `HealthResponse` (backward-compatible default).
- Updated `GET /health`:
  - **v2 disabled (`false`):** `status = "healthy"`, `v2_pipeline_ready = False`.
  - **v2 enabled & ready:** `status = "healthy"`, `v2_pipeline_ready = True`.
  - **v2 enabled & initializing/failed:** `status = "degraded"`, `v2_pipeline_ready = False`.
- Zero filesystem paths, hashes, secrets, or stack traces are exposed on `/health` or `/v2/health`.

---

## 3. Task 3 — Inference Timeout Investigation (Analysis Only — No Behavior Changed)

1. **Current Execution & Lock Behavior:**
   - `POST /v2/predict/{crop}` offloads `rm.predict(...)` via `anyio.to_thread.run_sync(...)` (`v2_routes.py`), while `_gate_probs()` and `_disease_and_ood_forward()` serialize PyTorch forward passes under `self._lock = threading.Lock()` (`reliability_manager.py`).
2. **Client Disconnect & Background Thread Orphan Risk:**
   - If an HTTP client disconnects mid-request, Starlette/AnyIO cancels the async request handler, **but** an already-started worker thread inside `to_thread.run_sync` cannot be preemptively killed in Python/PyTorch. Wrapping `run_sync` in an arbitrary `anyio.fail_after(T)` timeout would return `504` to the caller while leaving the PyTorch forward pass running to completion in the background thread (still holding `self._lock` and GPU memory), risking lock contention or OOM under retry storms.
3. **Recommended Safe Resource-Management Options (Future):**
   - **Bounded Queue / Concurrency Admission Control:** Reject excess concurrent requests early with HTTP `429` / `503` using a non-blocking `asyncio.Semaphore` (e.g., max `2–4` queued requests) **before** entering the worker thread, rather than killing mid-flight PyTorch threads.
   - **Wait-Time Budget Before Lock Acquisition:** Check request cancellation / queue wait time *before* acquiring `self._lock` so disconnected or timed-out requests abort cleanly without running PyTorch.
   - **Worker-Level Timeout:** Use Gunicorn/Uvicorn worker process limits (`--limit-concurrency`) or a dedicated inference worker pool if hard isolation is required in production.

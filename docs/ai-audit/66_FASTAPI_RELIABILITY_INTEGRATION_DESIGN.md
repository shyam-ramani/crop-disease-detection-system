# E5-B6.1 FastAPI Reliability Pipeline Integration Design

**Date:** 2026-12-25  
**Scope:** Design-only integration plan for `ai-service/` + `ml/experiments/e5b2/reliability_pipeline.py`  
**Status:** Design Only — No FastAPI, backend, frontend, or Member 2 files modified.

---

## 1. Current `ai-service/` State & Dependency Findings

- **Entrypoint & Lifecycle:** [ai-service/app/main.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/main.py) initializes `ModelManager` once in `lifespan(app)`, storing it on `app.state.model_manager`.
- **Existing Routes:** [ai-service/app/api/routes.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/api/routes.py) exposes `GET /health`, `GET /models`, `POST /predict/cotton`, and `POST /predict/groundnut`.
- **Upload Validation:** [ai-service/app/utils/image_validation.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/utils/image_validation.py) enforces `JPEG/PNG/WEBP`, `<= 10 MB`, `MAX_IMAGE_PIXELS=50M`, `im.verify()`, and `ImageOps.exif_transpose(im).convert("RGB")` in memory.
- **Dependency Gap Found:** [ai-service/requirements.txt](file:///c:/Users/Lenovo/smart-crop-health/ai-service/requirements.txt) has `numpy`, `pillow`, `torch`, `torchvision`, `fastapi`, `pydantic`, `uvicorn`, **but does NOT include `scipy`**. Because `ml/experiments/e5b1/blur_metrics.py` imports `scipy.ndimage.convolve`, the FastAPI integration should either replace that 3×3 reflect Laplacian with pure `numpy` (exact numerical equivalence, zero new dependencies) or add `scipy` to `ai-service/requirements.txt`.

---

## 2. Proposed Module Structure & Exact Files Requiring Future Changes

```text
ai-service/app/
├── core/config.py                  (MODIFY: add ENABLE_V2_RELIABILITY_PIPELINE=false, RELIABILITY_ARTIFACTS_DIR)
├── main.py                         (MODIFY: load ReliabilityPipeline once in lifespan when flag=true)
├── api/
│   ├── routes.py                   (PRESERVE v1 routes untouched; include v2_router when enabled)
│   └── v2_routes.py                (NEW: POST /v2/predict/{crop}, GET /v2/health)
├── schemas/
│   ├── prediction.py               (PRESERVE v1 PredictionResponse untouched)
│   └── reliability.py              (NEW: ReliabilityV2Response, QualityFlags, DiseasePredictionV2, OodMetricsV2)
└── services/
    ├── model_manager.py            (PRESERVE v1 ModelManager untouched)
    └── reliability_manager.py      (NEW: thread-safe singleton loader + inference lock/async offload)
```

---

## 3. Feature Flag, Startup Lifecycle & Concurrency Design

1. **Feature Flag (`ENABLE_V2_RELIABILITY_PIPELINE`, default `false`):**
   - When `false` (default): `v2` router returns `404` or `503` (`"V2 reliability pipeline is disabled."`), `ReliabilityPipeline` is not loaded, and `/predict/{crop}` behaves **100% identically** to current production.
   - When `true`: `lifespan` initializes `ReliabilityManager` once at startup, verifying all checkpoint and OOD `.npz` SHA-256 digests (`crop_gate_e5b2_calibrated_v2_config.json`, Cotton `E3-A`, Groundnut `E4`).
   - **Fail-Closed Startup:** If any artifact is missing, tampered, or incompatible while `ENABLE_V2_RELIABILITY_PIPELINE=true`, `ReliabilityManager` marks `v2_ready=False` and records a safe error (never silently bypassing gates); `/v2/predict/{crop}` returns HTTP `503` and `/health` reports `"degraded"`.
2. **Concurrency & Thread Safety:**
   - FastAPI `async def` endpoints must offload synchronous PyTorch/PIL CPU/GPU inference via `anyio.to_thread.run_sync(...)` so the event loop is never blocked.
   - Wrap GPU forward passes (`device == "cuda"`) or shared model inference with a lightweight `threading.Lock` (or `asyncio.Semaphore(1)` on GTX 1650 4 GB VRAM) to prevent concurrent CUDA OOM spikes while keeping `torch.no_grad()` and `.eval()` immutable.
3. **Logging & Latency:**
   - Log only `request_id`, `crop`, `gate_status`, `detected_crop`, `inference_time_ms`, and `requires_expert_review` — **never** log raw image bytes, base64 strings, or local filesystem paths.
4. **Performance & Resource Budget:**
   - Adds `~39 MB` disk (`checkpoints/`), `~26 MB` OOD `.npz`, `~150–250 MB` RAM/VRAM on top of v1 models (`~25–45 ms` CPU / `~12–20 ms` GPU per accepted request; `< 12 ms` when rejected early at Layer 1 or Layer 2).

---

## 4. Compatibility Analysis with Existing Backend & Rollback Plan

- **Backend Compatibility ([ai.types.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/integrations/ai/ai.types.ts)):**
  - Existing `FastApiAiClient` calls `POST /predict/{crop}` and validates responses with `fastApiCropResponseSchema` (`success: z.literal(true)`, `predicted_class: z.string().min(1)`).
  - Keeping `/predict/{crop}` completely unchanged and introducing `/v2/predict/{crop}` guarantees **zero breakage** for the Node backend, frontend, and Member 2's recommendation/severity modules.
- **Rollback Plan:**
  - Set `ENABLE_V2_RELIABILITY_PIPELINE=false` and restart `ai-service` (instant rollback to v1-only behavior with zero checkpoint or schema migrations).

---

## 5. Final Verdict: **CONDITIONAL GO** for FastAPI Implementation

- **Verdict:** **CONDITIONAL GO** for isolated `/v2/predict/{crop}` implementation behind `ENABLE_V2_RELIABILITY_PIPELINE=false`.
- **Conditions:** (1) Resolve `scipy` vs pure-`numpy` Laplacian in `ai-service`, (2) keep `/predict/{crop}` untouched, and (3) run all 15+ API integration tests before enabling the flag in staging. **Not ready for production deployment.**

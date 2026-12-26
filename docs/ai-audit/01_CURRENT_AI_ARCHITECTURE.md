# 01 — Current AI Architecture

> **Status:** Verified directly from repository source code. No assumptions made.

> **Updated 2026-12-26:** service startup, model registry, `/ready` and V2 rows. Setup and artifact details are in
> [ai-service/README.md](../../ai-service/README.md).

## 1. End-to-End Inference Flow

Smart Crop Health implements a three-tier inference architecture separating the user-facing web app, the API/persistence backend, and the Python PyTorch inference microservice.

```mermaid
flowchart LR
    UI["React Frontend (DiagnosePage.jsx)"]
    API["Node.js + Express Backend (/api/v1)"]
    DB["PostgreSQL (Prisma)"]
    STORE["Local / S3 Storage"]
    AI["FastAPI AI Service (:8000)"]
    PRED["ml/inference/predictor.py (EfficientNet-B0)"]

    UI -->|"1. POST /api/v1/uploads (multipart 'image')"| API
    API -->|"Store bytes"| STORE
    API -->|"Save CropImage metadata"| DB
    UI -->|"2. POST /api/v1/predictions (imageId, cropName)"| API
    API -->|"Read image buffer"| STORE
    API -->|"3. POST /predict/{cotton|groundnut} (multipart 'file')"| AI
    AI -->|"Validate bytes (Pillow)"| AI
    AI -->|"Run temperature-scaled softmax"| PRED
    PRED -->|"top_3, confidence, low_confidence"| AI
    AI -->|"JSON PredictionResponse"| API
    API -->|"Persist Prediction + Recommendations"| DB
    API -->|"Return persisted prediction"| UI
```

## 2. Verified Components

| Layer | File | Responsibility |
| --- | --- | --- |
| FastAPI App | `ai-service/app/main.py` | Creates FastAPI app, runs `ModelManager.load_all()` once during startup `lifespan`, registers CORS, request timing middleware, and sanitized exception handlers. |
| Config | `ai-service/app/core/config.py` | Reads `AI_MODEL_VERSION` (OpenAPI version only), `AI_MODELS_DIR`, `AI_MODEL_REGISTRY_PATH`, `ENABLE_V2_RELIABILITY_PIPELINE`, `AI_SERVICE_HOST` (`0.0.0.0`), `AI_SERVICE_PORT` (`8000`), `AI_DEVICE` (`auto`), `MAX_UPLOAD_BYTES` (`10 MB`), `CORS_ORIGINS`, `LOG_LEVEL`. |
| Routes | `ai-service/app/api/routes.py` | Exposes `GET /health`, `GET /ready`, `GET /models`, `POST /predict/cotton`, and `POST /predict/groundnut`. |
| Schemas | `ai-service/app/schemas/prediction.py` | Pydantic models `PredictionResponse`, `HealthResponse`, `ModelInfo`, `ModelsListResponse`. |
| Validation | `ai-service/app/utils/image_validation.py` | Reads image in memory (no disk write), enforces `MAX_UPLOAD_BYTES` (413), restricts to `JPEG`/`PNG`/`WEBP` (415), guards against decompression bombs (`Image.MAX_IMAGE_PIXELS = 50_000_000`), applies `ImageOps.exif_transpose()`, converts to RGB. |
| Model Lifecycle | `ai-service/app/services/model_manager.py` | Auto-selects `cuda` if available else `cpu`; checks each checkpoint's SHA-256 and config against `ai-service/model_registry.json`, then loads it once at startup. A mismatch disables only that crop. |
| V2 Pipeline | `ai-service/app/services/reliability_manager.py`, `ai-service/app/api/v2_routes.py` | Off by default. Quality gate, crop/leaf gate, disease model, OOD check. Fails closed. |
| Errors & Logging | `ai-service/app/core/errors.py`, `ai-service/app/core/logging.py` | Stable `error_code` values, safe messages, a request id on every log line. |
| Predictor | `ml/inference/predictor.py` | `CropDiseasePredictor` loads `.pt` checkpoint + `_config.json`, verifies `class_names` match, resizes to `224×224`, normalizes with ImageNet mean/std, runs temperature-scaled softmax, returns `top_3` and `low_confidence` flag (`confidence < 0.70`). |
| Empty Placeholder | `ai-service/app/services/inference.py` | Verified **empty** (0 bytes). Inference is delegated directly to `ml/inference/predictor.py`. |
| Backend Client | `backend/src/integrations/ai/fastapi-ai.client.ts` | Validates supported crop (`cotton` / `groundnut`), posts image buffer as `multipart/form-data` (`file`), enforces timeout via `AbortSignal.timeout`, maps errors (`400`/`413`/`415`/`503`/`504`/`502`), validates JSON against `fastApiCropResponseSchema`. |
| Backend Persistence | `backend/prisma/schema.prisma` | Stores `Prediction` (`farmerId`, `farmId`, `cropId`, `predictedDisease`, `isHealthy`, `confidence`, `severity`, `modelName`, `modelVersion`, `inferenceSource`, `rawResponse` JSON, `processingTimeMs`, `predictedAt`) and `Recommendation` rows. |

## 3. FastAPI Endpoints

| Method | Path | Request | Response / Behavior |
| --- | --- | --- | --- |
| `GET` | `/health` | None | `status` (`healthy`/`degraded`/`unhealthy`), `models_loaded`, `available_crops`, `device`. |
| `GET` | `/models` | None | Metadata list for `cotton` and `groundnut`: `crop`, `architecture`, `num_classes`, `model_version`, `ready`. |
| `POST` | `/predict/cotton` | `multipart/form-data`, field `file` | Cotton EfficientNet-B0 inference (`10` classes). Returns `503` if model not loaded. |
| `POST` | `/predict/groundnut` | `multipart/form-data`, field `file` | Groundnut EfficientNet-B0 inference (`8` classes). Returns `503` if model not loaded. |

## 4. Model Versioning & Metadata

- V1 model versions come from the committed `ai-service/model_registry.json`, tied to a checkpoint SHA-256. They no longer depend on `AI_MODEL_VERSION`.
- Backend hardcodes `modelVersion: "1.0.0"` when mapping `fastApiCropResponseSchema` responses.
- Model names are dynamically formatted in `routes.py` as `f"{crop}_{arch}"` (`cotton_efficientnet_b0`, `groundnut_efficientnet_b0`).
- `ai-service/model_registry.json` lists the approved V1 checkpoint and config for each crop. Files are read from `AI_MODELS_DIR` (default `ml/models`) and refused if they do not match.

## 5. Key Architectural Gaps Observed

1. `ai-service/app/services/inference.py` is empty (leftover file).
2. No automated crop-type classifier exists; the user must explicitly choose `cotton` or `groundnut`.
3. No out-of-distribution (OOD) / unknown-class detector exists in the inference pipeline beyond the scalar confidence threshold (`< 0.70`).
4. Model version metadata is not cryptographically tied to training runs, dataset hashes, or Git commits.
5. `torch.load(..., weights_only=False)` is used in `ml/inference/predictor.py` (acceptable for trusted local checkpoints, but flagged for production hardening).

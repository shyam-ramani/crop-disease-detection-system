# 10 — MLOps & Production Readiness Audit

## 1. Current Maturity Assessment

| Capability | Current Status | Evidence |
| --- | :---: | --- |
| Dataset Versioning | **Partial** | Raw datasets documented in `ml/datasets/reports/*.md` with DOIs & SHA-256 audit CSVs; **no DVC** or automated dataset manifest hashing. |
| Experiment Tracking | **Minimal** | Local CSV logs (`*_history.csv`) and JSON configs (`*_config.json`); **no MLflow / W&B**. |
| Model Versioning | **Weak** | Hardcoded `"1.0.0"` via env var `AI_MODEL_VERSION`; not linked to training run, dataset hash, or git SHA. |
| Reproducible Training | **Partial** | Seed `42` and deterministic cuDNN set in `train_baseline.py`, but no pinned dependency lockfile in `ml/`, no GPU/PyTorch version logging. |
| Automated Evaluation | **Good (Manual Script)** | `evaluate_models.py` and `validate_and_benchmark.py` compute accuracy, macro F1, CM, ECE, NLL, and latency; not run in CI. |
| Model Deployment | **Good Prototype** | FastAPI service loads models once at startup via `lifespan`, returns typed Pydantic responses, validates image bytes in memory. |
| Model Monitoring | **Missing** | Request timing logged; **no drift detection**, confidence histogram monitoring, or error-rate alerting. |
| Prediction Logging | **Good** | Node.js backend saves predictions, confidence, `top_3`, `low_confidence`, `modelName`, `processingTimeMs`, and image references in PostgreSQL. |
| Feedback Collection | **Missing** | No UI/API for farmers or agronomists to mark a prediction correct/incorrect or submit the true label. |
| Retraining Pipeline | **Missing** | Manual script execution only. |
| Model Rollback | **Missing** | Single hardcoded filename per crop (`<crop>_efficientnet_b0_best.pt`). |

## 2. Recommended Low-Budget Tool Stack (Two-Member Student Team)

| Need | Recommended Tool | Why It Fits | Alternative |
| --- | --- | --- | --- |
| **Dataset Versioning** | **DVC** + Google Drive / Cloudflare R2 / S3 free tier | Tracks large `.zip`/`.pt` pointers in Git without bloating GitHub repo. | Git LFS (limited free bandwidth) |
| **Experiment Tracking** | **MLflow** (local SQLite backend / DagsHub free tier) | Logs params, metrics, artifacts, confusion matrices, and model versions cleanly. | Weights & Biases (free student tier) |
| **Model Registry & Rollback** | **MLflow Model Registry** (or versioned folder `ml/models/<crop>/v1.0.0/`) + manifest JSON | Zero-cost rollback by changing `MODEL_MANIFEST_PATH` or symlink. | S3 versioned buckets |
| **Inference Runtime** | **FastAPI + ONNX Runtime** (or PyTorch CPU) | Safer than `torch.load(weights_only=False)`, faster CPU inference, smaller container image. | TorchServe (overkill for 2-person team) |
| **Containerization** | **Docker + docker-compose** | Reproducible deployment of `frontend`, `backend`, `postgres`, and `ai-service`. | Cloud Run / Railway / Render |
| **Monitoring & Metrics** | **Structured JSON logs + PostgreSQL analytics** (later Prometheus + Grafana) | Already have PostgreSQL! Query weekly `low_confidence` rate, class distribution drift, and p95 latency directly. | Evidently AI (for periodic drift reports) |
| **Human-in-the-Loop Feedback** | **New `prediction_feedback` table** in PostgreSQL | Lets farmers/agronomists confirm/correct diagnoses → builds your own real-world field dataset! | Label Studio (when labeling >1k images) |

## 3. Production Hardening Checklist (Prioritized)

1. Pin `ml/requirements.txt` with exact PyTorch/torchvision/Pillow/scikit-learn versions.
2. Add model metadata manifest (`model_version`, `dataset_hash`, `git_commit`, `trained_at`, `temperature`, `metrics`).
3. Switch inference checkpoint loading to `safetensors` or **ONNX Runtime** to eliminate `pickle` (`weights_only=False`).
4. Add `GET /ready` endpoint separate from `GET /health` for container orchestration.
5. Add request-ID propagation from Node.js backend (`x-request-id`) to FastAPI logs.
6. Remove or repurpose the empty `ai-service/app/services/inference.py` file.
7. Run scheduled automated backup of PostgreSQL predictions + feedback.

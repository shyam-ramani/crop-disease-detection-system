# Smart Crop Health — AI Inference Service

Independent FastAPI inference service exposing calibrated **EfficientNet-B0** classifiers for **Cotton** (10 classes) and **Groundnut** (8 classes), reusing `ml/inference/predictor.py`.

## 1. Setup & Virtual Environment

From `ai-service/`:

```powershell
# Activate existing virtual environment
.\venv\Scripts\Activate.ps1

# Or create a fresh one
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 2. Running the FastAPI Service

From `ai-service/`:

```powershell
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

- Interactive Swagger UI: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

## 3. CPU / CUDA Behavior

- By default (`AI_DEVICE=auto`), `ModelManager` selects `cuda` if `torch.cuda.is_available()` else `cpu`.
- Models are loaded **once** at application startup (`lifespan`), never per request.

## 4. API Endpoints

### `GET /health`
Returns service status, per-crop model readiness, available crops, and active device.

### `GET /models`
Returns architecture, number of classes, version, and readiness for Cotton and Groundnut.

### `POST /predict/cotton` & `POST /predict/groundnut`
Accepts `multipart/form-data` (`file` field; JPEG, PNG, or WebP, max 10 MB).

```bash
curl -X POST "http://localhost:8000/predict/cotton" \
  -F "file=@path/to/cotton_leaf.jpg"
```

Example JSON response:

```json
{
  "success": true,
  "crop": "cotton",
  "predicted_class": "bacterial_blight",
  "confidence": 0.9973,
  "low_confidence": false,
  "confidence_note": "Calibrated model confidence (temperature-scaled); not a guaranteed probability of correctness.",
  "top_3": [
    {"class": "bacterial_blight", "confidence": 0.9973},
    {"class": "leaf_hopper_jassids", "confidence": 0.0025},
    {"class": "leaf_reddening", "confidence": 0.0001}
  ],
  "model_name": "cotton_efficientnet_b0",
  "inference_time_ms": 24.51
}
```

## 5. Testing

From `ai-service/`:

```powershell
.\venv\Scripts\python.exe -m pytest -v
```

## 6. Troubleshooting

- **503 Model Unavailable:** Verify `ml/models/cotton_efficientnet_b0_best.pt` and `groundnut_efficientnet_b0_best.pt` exist.
- **415 Unsupported Media Type:** Only actual JPEG, PNG, and WebP image bytes are accepted.
- **413 Content Too Large:** Upload exceeds `MAX_UPLOAD_BYTES` (default 10 MB).

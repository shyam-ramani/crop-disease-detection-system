# Smart Crop Health — AI Service Integration Contract (Phase 1.8)

This document defines the HTTP contract between **Member 2's Node.js Backend** (`backend/src/integrations/ai/`) and **Member 1's Python FastAPI Inference Service** (`ai-service/`).

The React frontend **never** calls FastAPI directly; all requests flow through Node.js.

---

## 1. Switching Between Mock Mode and Live FastAPI

Controlled via `backend/.env`:

```env
# Local development without ML service
AI_PROVIDER=mock
AI_FALLBACK_TO_MOCK=false

# Live integration with Member 1 FastAPI
AI_PROVIDER=fastapi
AI_SERVICE_URL=http://localhost:8000
AI_SERVICE_API_KEY=optional-shared-key
AI_SERVICE_TIMEOUT_MS=10000
```

---

## 2. Health Probe (`GET {AI_SERVICE_URL}/health`)

Expected response: HTTP `200 OK`.

---

## 3. Disease Prediction

Depending on the crop label, `FastApiAiClient` supports both Member 1's crop-specific FastAPI endpoints (`POST /predict/cotton`, `POST /predict/groundnut`) and a generic `POST /predict` endpoint:

- When `cropName` is `"Cotton"` or `"Groundnut"` (case-insensitive), Node.js calls `POST {AI_SERVICE_URL}/predict/cotton` or `POST {AI_SERVICE_URL}/predict/groundnut` with multipart `file` and normalizes Member 1's `predicted_class`, `confidence`, `low_confidence`, `model_name`, and `inference_time_ms` into the database prediction format.
- For all other crops or generic endpoints, Node.js calls `POST {AI_SERVICE_URL}/predict`.

### Request (`multipart/form-data`)

| Field       | Type   | Required | Description                        |
| ----------- | ------ | -------- | ---------------------------------- |
| `file`      | Binary | Yes      | Crop leaf image (`JPEG/PNG/WebP`)  |
| `crop_name` | String | No       | Optional crop hint (e.g. `Tomato`) |

Optional header: `X-API-Key: <AI_SERVICE_API_KEY>` (sent when configured).

### Response (`200 OK`, `application/json`)

Validated strictly by `aiInferenceResponseSchema` in [ai.types.ts](file:///Users/ramit/Desktop/CD%20Project/crop-disease-detection-system/backend/src/integrations/ai/ai.types.ts):

```json
{
  "predictedDisease": "Tomato Early Blight (Alternaria solani)",
  "isHealthy": false,
  "confidence": 0.91,
  "severity": "MEDIUM",
  "modelName": "plant-disease-resnet50",
  "modelVersion": "1.0.0",
  "processingTimeMs": 142,
  "recommendations": [
    {
      "title": "Remove infected lower leaves",
      "category": "TREATMENT",
      "description": "Prune spotted lower foliage and dispose of debris away from the field.",
      "priority": "HIGH",
      "isVerified": true,
      "source": "Agronomy KB"
    }
  ]
}
```

Allowed enum values:

- `severity`: `"NONE" | "LOW" | "MEDIUM" | "HIGH" | "CRITICAL"`
- `recommendations[].category`: `"TREATMENT" | "PREVENTION" | "MONITORING" | "IRRIGATION" | "NUTRITION"`
- `recommendations[].priority`: `"LOW" | "MEDIUM" | "HIGH" | "URGENT"`

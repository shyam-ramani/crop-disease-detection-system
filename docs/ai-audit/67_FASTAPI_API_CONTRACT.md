# E5-B6.1 FastAPI `/v2` Reliability API Contract & Test Matrix

**Date:** 2026-12-25  
**Scope:** Versioned `/v2/predict/{crop}` and `/v2/health` contracts + 16 API integration test scenarios.

---

## 1. Endpoints & HTTP Status Codes

| Endpoint | Method | Status Codes | Purpose |
| :--- | :---: | :--- | :--- |
| `/predict/cotton`, `/predict/groundnut` | `POST` | `200, 400, 413, 415, 500, 503` | **Preserved v1 contract (untouched)** |
| `/v2/predict/{crop}` (`cotton` \| `groundnut`) | `POST` | `200` (accepted OR safe pipeline rejection), `400` (empty/corrupt image), `404` (invalid `{crop}` or flag disabled), `413` (`> 10 MB`), `415` (non-JPEG/PNG/WebP), `500` (internal error), `503` (pipeline unavailable/failed init) | **New 5-stage reliability endpoint** |
| `/health` | `GET` | `200` | Existing v1 health + optional `v2_pipeline_ready` boolean |

*(Returning HTTP `200` with `success: false`, `gate_status`, and `disease_prediction: null` for business-level gate rejections distinguishes clean AI abstentions from HTTP transport/validation errors `400/413/415/503`.)*

---

## 2. `/v2/predict/{crop}` Request & Response Examples

- **Request:** `POST /v2/predict/cotton` (`multipart/form-data`, field `file`).

### 2.1 Accepted Response (`200 OK`, `status: "ACCEPTED"`)
```json
{
  "success": true,
  "crop": "cotton",
  "gate_status": "ACCEPTED",
  "detected_crop": "cotton_leaf",
  "gate_confidence": 0.9961,
  "gate_margin": 0.9932,
  "rejection_reason": null,
  "quality_flags": {
    "laplacian_var": 148.21,
    "mean_luma": 118.4,
    "blur_min": 76.094838,
    "luma_min": 35.0,
    "luma_max": 225.0,
    "passed": true
  },
  "disease_prediction": {
    "predicted_class": "bacterial_blight",
    "confidence": 0.9412,
    "low_confidence": false,
    "top_3": [
      {"class": "bacterial_blight", "confidence": 0.9412},
      {"class": "healthy", "confidence": 0.0411},
      {"class": "alternaria_leaf_spot", "confidence": 0.0102}
    ],
    "confidence_note": "Calibrated model confidence (temperature-scaled); not disease severity or guaranteed correctness."
  },
  "ood_metrics": {
    "energy_t": -3.91,
    "mahalanobis": 2410.5,
    "combined_score": -0.412,
    "threshold": 1.6579,
    "rejected": false
  },
  "model_versions": {
    "quality_gate": "e5b1_v1",
    "crop_gate": "e5b2_weighted_calibrated_v2",
    "disease": "cotton_e3a",
    "ood": "e5a_combined_w050"
  },
  "requires_expert_review": false,
  "inference_time_ms": 26.4
}
```

### 2.2 Rejected Response (`200 OK`, e.g. `REJECTED_UNSUPPORTED_CROP` or `REJECTED_OOD`)
```json
{
  "success": false,
  "crop": "cotton",
  "gate_status": "REJECTED_UNSUPPORTED_CROP",
  "detected_crop": "other_crop_leaf",
  "gate_confidence": 0.941,
  "gate_margin": 0.892,
  "rejection_reason": "Detected 'other_crop_leaf' instead of expected 'cotton_leaf'.",
  "quality_flags": {
    "laplacian_var": 122.0,
    "mean_luma": 114.2,
    "blur_min": 76.094838,
    "luma_min": 35.0,
    "luma_max": 225.0,
    "passed": true
  },
  "disease_prediction": null,
  "ood_metrics": null,
  "model_versions": {
    "quality_gate": "e5b1_v1",
    "crop_gate": "e5b2_weighted_calibrated_v2",
    "disease": "cotton_e3a",
    "ood": "e5a_combined_w050"
  },
  "requires_expert_review": true,
  "inference_time_ms": 11.2
}
```

---

## 3. API Integration Test Scenarios (16 Scenarios)

| # | Scenario | Endpoint / Setup | Expected HTTP | Expected `gate_status` / Behavior |
| :-: | :--- | :--- | :---: | :--- |
| 1 | v1 Cotton regression | `POST /predict/cotton` (flag `false`) | `200` | Exact existing v1 `PredictionResponse` |
| 2 | v1 Groundnut regression | `POST /predict/groundnut` (flag `false`) | `200` | Exact existing v1 `PredictionResponse` |
| 3 | Feature flag disabled | `POST /v2/predict/cotton` (flag `false`) | `404` / `503` | v2 disabled; zero v1 impact |
| 4 | Valid Cotton leaf | `POST /v2/predict/cotton` (flag `true`) | `200` | `success=true`, `ACCEPTED`, `disease_prediction != null` |
| 5 | Valid Groundnut leaf | `POST /v2/predict/groundnut` (flag `true`) | `200` | `success=true`, `ACCEPTED`, `disease_prediction != null` |
| 6 | Unsupported crop (Tomato/Chilli/Wheat) | `POST /v2/predict/cotton` | `200` | `success=false`, `REJECTED_UNSUPPORTED_CROP`, `disease_prediction=null` |
| 7 | Wrong target crop (Cotton on Groundnut) | `POST /v2/predict/groundnut` | `200` | `success=false`, `REJECTED_UNSUPPORTED_CROP`, `disease_prediction=null` |
| 8 | Non-plant upload (soil / hands / sky) | `POST /v2/predict/cotton` | `200` | `success=false`, `REJECTED_NON_PLANT`, `disease_prediction=null` |
| 9 | Blurry image | `POST /v2/predict/cotton` | `200` | `success=false`, `REJECTED_QUALITY`, `disease_prediction=null` |
| 10 | Dark / overexposed image | `POST /v2/predict/groundnut` | `200` | `success=false`, `REJECTED_QUALITY`, `disease_prediction=null` |
| 11 | Low gate margin (`< 0.30`) | `POST /v2/predict/cotton` (mocked probs) | `200` | `success=false`, `REJECTED_LOW_GATE_MARGIN`, `disease_prediction=null` |
| 12 | OOD / unknown disease | `POST /v2/predict/cotton` (mocked OOD) | `200` | `success=false`, `REJECTED_OOD`, `disease_prediction=null` |
| 13 | Corrupt / empty / unsupported file | `POST /v2/predict/cotton` | `400` / `415` | Structured HTTP error |
| 14 | Oversized upload (`> 10 MB`) | `POST /v2/predict/cotton` | `413` | Payload too large |
| 15 | Missing/tampered artifact at startup | `ReliabilityManager` init failure | `503` | Fails closed (`v2_ready=false`, never bypasses gates) |
| 16 | Concurrent requests | 10 parallel `POST /v2/predict/*` calls | `200` | Event loop responsive, no race/OOM |

---

## 4. Additions on 2026-12-26 (backward compatible)

No existing field, type or status code was removed or changed. The backend's Zod schemas ignore unknown keys.

**V1 `200` response, new fields**

| Field | Meaning |
| --- | --- |
| `raw_confidence` | Top-1 softmax before temperature scaling. For diagnostics; show users `confidence` |
| `model_version` | From `model_registry.json` |
| `quality_warnings` | Any of `BLURRY`, `TOO_DARK`, `OVEREXPOSED`. Advisory: the prediction is still returned |
| `requires_expert_review` | `true` when `low_confidence` is true or there is a quality warning |

**V2:** `disease_prediction.raw_confidence`, same meaning as above.
**`GET /ready`:** `errors`, a map of crop to safe reason.
**`GET /models`:** `model_name`, `class_names`, `temperature`, `low_confidence_threshold`, `checkpoint_sha256`.
**Every response:** `X-Request-ID` header. A caller's own id is kept if it matches `[A-Za-z0-9_-]{1,64}`.

**Error bodies** keep `success: false` and `error`, and add a stable `error_code`:

| Status | `error_code` |
| :---: | --- |
| `400` | `NO_IMAGE`, `EMPTY_FILE`, `INVALID_IMAGE`, `IMAGE_TOO_SMALL` (a side under 32 px, new check), `INVALID_DIMENSIONS` (sides differ by more than 20 times, new check), `IMAGE_TOO_LARGE` (over 50 MP) |
| `404` | `UNSUPPORTED_CROP`, `V2_DISABLED`, `NOT_FOUND` |
| `413` / `415` | `FILE_TOO_LARGE` / `UNSUPPORTED_FORMAT` |
| `422` | `INVALID_REQUEST` (keeps FastAPI's `detail` list, without echoing the submitted value) |
| `500` | `INFERENCE_FAILED`, `INTERNAL_ERROR` |
| `503` | `MODEL_UNAVAILABLE` |

Two bodies changed shape: unknown routes (`404`) and `/predict/{unsupported crop}` (`404`) used to return
FastAPI's default `{"detail": "Not Found"}` and now use the error format above.

---

## 5. Reliability additions on 2026-12-26 (backward compatible)

New response fields, error codes (`INVALID_MODEL_OUTPUT`, `INSUFFICIENT_MEMORY`, `INFERENCE_TIMEOUT`) and
`GET /metrics` are described in [04](../ai-reliability/04_FASTAPI_RESPONSE_VALIDATION.md),
[05](../ai-reliability/05_ERROR_HANDLING_POLICY.md) and [06](../ai-reliability/06_AI_OBSERVABILITY_SPECIFICATION.md).

MPO camera photos (JPEG files with extra pictures, usually named `.jpg`) are accepted as JPEG. Only the first picture
is used. See [the MPO report](../ai-reliability/mpo-compatibility/05_FINAL_MPO_COMPATIBILITY_REPORT.md).

---

## 6. Poor photos and crop identity, 2026-12-26 (backward compatible)

No field was removed, renamed or given another type.

| Field, V1 and V2 `200` responses | Meaning |
| --- | --- |
| `crop_identity_checked` | **Always `false`.** The service has not verified that the photo shows the selected crop |
| `do_not_rely_on_prediction` | `true` unless `prediction_status` is `ACCEPTED`. `false` does not mean that the result is correct |

**V1, photo with `BLURRY`, `TOO_DARK` or `OVEREXPOSED`:** `low_confidence` is now always `true`, and `advisory_message`
says what is wrong with the photo. Before, a confident label had `low_confidence: false` and no message. This replaces
"advisory" in section 4: the label is still in the response, but it is held back.

**Error bodies are unchanged.** They contain no prediction and neither of the new fields.

```json
{
  "prediction_status": "REVIEW_REQUIRED",
  "decision_reasons": ["BLURRY"],
  "displayable_class": null,
  "crop_identity_checked": false,
  "do_not_rely_on_prediction": true,
  "low_confidence": true,
  "quality_warnings": ["BLURRY"],
  "predicted_class": "late_leaf_spot",
  "confidence": 0.8994,
  "advisory_message": "The photo is not sharp enough. This result is not reliable. Take another sharp photo of one leaf in daylight, or ask an agricultural expert. Do not spray based only on this result."
}
```

The example is shortened. Details and handling: [implementation report](../ai-reliability/v1-risk-containment-implementation/06_FINAL_IMPLEMENTATION_REPORT.md).

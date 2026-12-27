# Phase 10 — Final AI API contract

For: Member 2 and everybody who calls the AI service. Date: 27 December 2026.

**This page fixes the interface as it is today. Nothing in it is new or changed. Member 2 has not agreed to it yet; until then it is Member 1's
side of the contract.**

## 1. Files for programs

| File | Content |
| --- | --- |
| [ai-service-openapi.json](contracts/ai-service-openapi.json) | Exact schema of all 16 paths, OpenAPI 3.1 |
| [ai-service-error-codes.json](contracts/ai-service-error-codes.json) | All 21 error codes |
| [ai-service-examples.json](contracts/ai-service-examples.json) | 11 requests with the full answer. **Scores and sensor values are made up.** The times are fixed, so if you send a sensor example again, its readings are stale |

A test compares the schema and the error codes with the code, and fails if they differ. After an agreed change, run
`ai-service/tests/contract/export_contract.py`.

## 2. Two layers

| Layer | Path | Owner |
| --- | --- | --- |
| App → backend | `POST /api/v1/predictions` | Member 2 |
| Backend → AI service | `POST /predict/cotton`, `POST /predict/groundnut` (V1) | Member 1 |
| Backend → AI service | `POST /v2/predict/{crop}`. Answers `404 V2_DISABLED` by default | Member 1 |
| Backend → AI service | `POST /v1/recommendations`, `/v1/environmental-assessments`, `/v1/disease-risk-assessments`, `GET /v1/knowledge/...` | Member 1 |

`/v1/` is the version of a path. It has nothing to do with the photo models V1 and V2.

## 3. Prediction

### App to backend, as it is today

`POST /api/v1/predictions` with a login. The photo is uploaded before with `POST /api/v1/uploads`.

| Field | Needed | Notes |
| --- | --- | --- |
| `imageId` or `imageIds` (1 to 5) | Yes | Only the first photo is analysed |
| `farmId`, `cropId` | No | Must belong to the user |
| `cropName` | If there is no `cropId` | Cotton or groundnut. It wins over the crop record |
| `region`, `fieldEvidence` | No | For the backend's own engine and severity |

The answer is `201` with `{"success": true, "message", "data": {"prediction"}}`. The full AI answer is in `prediction.rawResponse`.

### Backend to AI service

`POST /predict/{crop}` with `multipart/form-data`, photo in the field `file`.

| Rule for the photo | Value |
| --- | --- |
| Formats | JPEG (also MPO from cameras), PNG, WebP. The content decides, not the name |
| Size | Up to 10 MB in the AI service. **App and backend allow 5 MB, and that limit stays** |
| Sides | At least 32 pixels, at most 20 times longer than wide, up to 50 megapixels |
| Crops | `cotton`, `groundnut`. Others get `404 UNSUPPORTED_CROP` |

| Field of the answer | Meaning | May a farmer see it? |
| --- | --- | --- |
| **`prediction_status`** | `ACCEPTED`, `LOW_CONFIDENCE`, `AMBIGUOUS`, `REVIEW_REQUIRED`; with V2 also `UNKNOWN` | Decides what is shown |
| **`displayable_class`** | The class if the status is `ACCEPTED`, otherwise null | Yes, as "possible" |
| `advisory_message` | Text in place of a name | Yes, as it is |
| `do_not_rely_on_prediction` | `true` unless `ACCEPTED`. `false` does not mean "correct" | |
| `crop_identity_checked` | Always `false`: nobody checked that the photo shows this crop | Yes, as a note |
| `predicted_class`, `confidence`, `top_3` | Raw result of the model, also if it is held back | Only if `ACCEPTED` |
| `decision_reasons`, `quality_warnings` | Codes such as `BLURRY`, `UNVERIFIED_LABEL` | As a text of your own |
| `requires_expert_review`, `low_confidence` | `true` for every held-back result. **Nobody is informed by this** | |
| `prediction_id`, `model_name`, `model_version` | For records | |
| `success` | The photo was processed. **Not: the answer is right** | |

**No answer confirms a disease**, also not `ACCEPTED`. V1 cannot notice a wrong plant, a photo without a plant or an unknown disease. It then names one of
its own classes, sometimes with high confidence. In our tests 320 of 616 groundnut photos sent as cotton got a name.

| Situation | V1, the default | V2, off |
| --- | --- | --- |
| Poor photo | `REVIEW_REQUIRED`, `quality_warnings` | `REJECTED_QUALITY`, no label |
| Uncertain | `LOW_CONFIDENCE` or `AMBIGUOUS` | The same |
| Wrong crop, no plant | **Not noticed** | `REJECTED_UNSUPPORTED_CROP`, `REJECTED_NON_PLANT`, `REJECTED_LOW_GATE_MARGIN` |
| Unknown disease | **Not noticed** | `REJECTED_OOD`, but not reliably |
| Too slow | `504 INFERENCE_TIMEOUT` after 12 seconds | The same |

A V2 rejection has the HTTP status `200` and `success: false`.

## 4. Recommendation

`POST /v1/recommendations`. Separate from the prediction: it runs no model and changes no result.

| Request field | Needed | Rule |
| --- | --- | --- |
| `prediction_id` | Yes | From the stored AI answer |
| `crop` | Yes | `cotton` or `groundnut` |
| `prediction_status` | Yes, may be null | Only `ACCEPTED` can lead to advice |
| `predicted_class` | No | Null for a rejected photo |
| `low_confidence` | No, please send it | `true` stops all advice |
| `gate_status` | With V2 | Only `ACCEPTED` can lead to advice |
| `state` | No | Only Gujarat is covered. Leave it out if you do not know it |

An unknown field gives `422`. **So nobody can send an approval.** Confidence is not a field either: the status already contains it.

| `recommendation_status` | Meaning | Show |
| --- | --- | --- |
| `AVAILABLE` | Approved steps exist. **Cannot happen today: 0 of 38 entries are approved** | `message`, `recommendations`, `warnings` |
| `NO_APPROVED_GUIDANCE` | Nothing approved, or another state | `message`, `warnings` |
| `REVIEW_REQUIRED` | Uncertain result or disputed label | `message`, `warnings` |
| `NOT_ELIGIBLE` | Healthy, rejected, failed or unknown | `message`, `warnings` |

- `diagnosis_confirmed` is always `false`.
- Each step names its claim, its sources and the area. `knowledge_base_version` and `engine_version` are in every answer.
- Products, doses and spray plans never leave this path. Several checks look for them.
- **On any error, show no advice, and no old advice either.**

## 5. Environmental assessment

`POST /v1/environmental-assessments`. One sensor message in, the state of every reading out.

| Topic | Rule |
| --- | --- |
| Identity | `device_id`, `farm_id`, `sensor_id`: free names of 1 to 64 characters. The service does not check them |
| Time | `timestamp` for the message, `measured_at` for each reading. ISO 8601 with a time zone |
| Measurement | `parameter`, `measurement_type`, `unit` and `value`. Six parameters. Nothing is converted or guessed |
| Calibration | `calibration_status`. Without it, the reading counts as not calibrated |
| **Origin** | `data_origin` is required: `SENSOR`, `SIMULATED` or `MANUAL`. One message has one origin. It is in the answer again, with a warning for the last two |
| State of a reading | `VALID`, `SUSPICIOUS`, `INVALID`, `MISSING`, `STALE`, `UNCALIBRATED`. A bad reading is not an error |
| Description | `DESCRIBED`, `INSUFFICIENT_EVIDENCE` or `NOT_ASSESSED`. Only soil temperature, and humidity for cotton, and only inside the range of a source |
| Display | `approved_for_farmer_display` is always `false` |

The limits for age and for unusual values are technical settings. They are not farming advice.

## 6. Disease risk assessment

`POST /v1/disease-risk-assessments`. Send the sensor message in `environmental_message`, not a finished assessment.

| Topic | Rule |
| --- | --- |
| Place | `location.state` must be `Gujarat`, otherwise nothing is compared. The district is kept, but changes nothing |
| Result | `status` for each disease. Today never a conclusion |
| **Risk level** | `risk_category` is always `NOT_AVAILABLE`. No LOW, MEDIUM or HIGH exists |
| **Diagnosis** | `diagnosis_confirmed` is always `false` |
| Duration and gaps | Readings that lie apart are never turned into a duration. What is missing is in `open_conditions` |
| Evidence | Claims, sources and area for each disease |
| Too little evidence | `INSUFFICIENT_EVIDENCE`, `INSUFFICIENT_DATA` and others. **None of them means "low risk"** |

Details of sections 4 to 6: contracts of [Phase 5](../../agricultural-intelligence/phase-5-recommendation-engine/05_API_CONTRACT.md),
[Phase 6](../../agricultural-intelligence/phase-6-environmental-intelligence/05_API_CONTRACT.md) and
[Phase 7](../../agricultural-intelligence/phase-7-disease-risk-scoring/05_API_CONTRACT.md).

## 7. Errors

`{"success": false, "error": "...", "error_code": "..."}`. Decide by `error_code`, not by the text. `422` also has `detail`.

| Status | Codes | What the backend should do |
| --- | --- | --- |
| `400` | `NO_IMAGE`, `EMPTY_FILE`, `INVALID_IMAGE`, `IMAGE_TOO_SMALL`, `IMAGE_TOO_LARGE`, `INVALID_DIMENSIONS` | Ask for another photo |
| `404` | `UNSUPPORTED_CROP`, `V2_DISABLED`, `NOT_FOUND` | Correct the call |
| `405` | `METHOD_NOT_ALLOWED` | Correct the call |
| `409` | `ENVIRONMENTAL_ASSESSMENT_MISMATCH` | Send again without the ID |
| `413`, `415` | `FILE_TOO_LARGE`, `UNSUPPORTED_FORMAT` | Ask for another photo |
| `422` | `INVALID_REQUEST` | Correct the call. Never repeat it unchanged |
| `500` | `INFERENCE_FAILED`, `INVALID_MODEL_OUTPUT`, `INTERNAL_ERROR` | No result. Do not repeat automatically |
| `503` | `MODEL_UNAVAILABLE`, `INSUFFICIENT_MEMORY`, `KNOWLEDGE_UNAVAILABLE` | Try later. **Do not blame the photo** |
| `504` | `INFERENCE_TIMEOUT` | Try later, once |

## 8. Common rules

| Topic | Rule |
| --- | --- |
| Names | AI service `snake_case`, backend `camelCase`. The backend translates |
| Null | "Not known" or "does not apply". It never means `false`, 0 or "healthy" |
| Unknown field in an answer | Ignore it |
| Unknown status or code | Treat it as "no result" or "no advice" |
| Request ID | Send `X-Request-ID` with 1 to 64 letters, digits, `-` or `_`. Another form is replaced. The answer always carries the ID |
| Same photo twice | A new `prediction_id` each time. The service keeps nothing, so **only the backend can notice a repeated photo** |
| Same advice, readings or risk request | The same ID, as long as the result is the same |
| Order of time limits | AI service 12 seconds, then backend 15, then app. Each one longer than the one before |

## 9. How the contract may change

| Change | Way |
| --- | --- |
| New optional field, new reason or warning code | Allowed. Both members are told, and the files are written again |
| Field removed or renamed, other type or meaning, new required field | Only with a new path version, while the old one stays |
| New crop, class, limit, or V2 as default | Not a contract question. Needs the project lead |

## 10. Known differences between this contract and the backend

| Point | Contract | Backend today |
| --- | --- | --- |
| Field that decides | `prediction_status` | Only `low_confidence` is read |
| Version of the model | `model_version` in the answer | Fixed "1.0.0" |
| Crop in the answer | Must be the crop that was asked | Not checked |
| Error code | Fixed codes | Only the HTTP status is used |
| Wait | More than 12 seconds | 15 in the code, 10 in Compose |

Each one is explained in the [audit](01_INITIAL_INTEGRATION_AUDIT.md#4-backend-member-2-read-only).

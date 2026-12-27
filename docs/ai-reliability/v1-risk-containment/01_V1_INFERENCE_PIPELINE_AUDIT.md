# 01. How V1 handles one photo, step by step

For the AI team and Member 2. 26 December 2026. Checked in the current code, commit `c7e66c8` plus uncommitted work. Nothing was changed.

> **No step in V1 asks "is this a cotton or groundnut leaf?"** The user's crop choice selects the model, and that model must name one of its own classes.
>
> **The AI service holds back uncertain labels, but the app shows them anyway.** Today, every photo that can be read ends with a disease name or "Healthy" on the screen.

## The whole path

```mermaid
sequenceDiagram
    actor F as Farmer
    participant A as App
    participant B as Backend
    participant S as AI service (V1)
    participant M as Model of the chosen crop
    F->>A: Photo and crop type
    A->>A: Type and 5 MB limit
    A->>B: Upload photo
    B->>B: 5 MB limit, file signature, store
    A->>B: Create prediction (crop type)
    B->>S: POST /predict/{crop}
    S->>S: 10 MB limit, format, size, shape, damage
    S->>S: Rotate, convert to RGB
    S->>M: Whole photo squeezed to 224 x 224
    M-->>S: One score for each class, always
    S->>S: Calibrate, compare with 0.70
    S->>S: Quality warnings, rosette rule, status
    S-->>B: Label, status, displayable_class
    Note over B: Reads the label and low_confidence.<br/>Ignores the status.
    B->>B: Advice, severity, save
    B-->>A: Prediction
    A-->>F: Disease name, in every case
```

## Steps in the AI service

| # | Step | Code | In → out | Protection today | Can go wrong |
| --- | --- | --- | --- | --- | --- |
| 1 | Upload | [routes.py:118](../../../ai-service/app/api/routes.py#L118) `_predict_for_crop` | File and crop from the address → file | Only cotton and groundnut. `503` if the model is missing | The crop is believed without a check |
| 2 | File size | [main.py:99](../../../ai-service/app/main.py#L99) `_declared_too_large`, [image_validation.py:65](../../../ai-service/app/utils/image_validation.py#L65) | Bytes → bytes | 10 MB, `413`. Empty file `400` | Without a declared size, up to 10 MB are read first |
| 3 | Format | [image_validation.py:29](../../../ai-service/app/utils/image_validation.py#L29) `decode_rgb` | Bytes → format | Real content decides: JPEG, MPO, PNG, WebP. Else `415` | HEIC from some phones is refused |
| 4 | Decoding | Same | Bytes → pixels | Integrity check and full decoding. Damage gives `400` | – |
| 5 | Size and shape | Same | Pixels → pixels | Side at least 32, ratio at most 20, at most 50 million pixels | 32 pixels is a technical limit. No leaf detail is left |
| 6 | Rotation | [image_validation.py:56](../../../ai-service/app/utils/image_validation.py#L56) | EXIF → upright photo | Applied before the model | A missing or wrong tag cannot be noticed |
| 7 | RGB | Same line | Any mode → RGB | Grey, palette and transparent photos work | Transparency is dropped |
| 8 | Preparation | [predictor.py:71](../../../ml/inference/predictor.py#L71) | RGB → 224 × 224 | Matches V1's training settings | **The whole photo is squeezed.** Proportions change, small leaves nearly disappear |
| 9 | Model input | [predictor.py:94](../../../ml/inference/predictor.py#L94) | → tensor | One prediction at a time, 12 seconds limit | – |
| 10 | Prediction | [predictor.py:97](../../../ml/inference/predictor.py#L97) | Tensor → 10 cotton or 8 groundnut scores | Weights checked by hash at the start | **There is no "none of these" class** |
| 11 | Confidence | [predictor.py:99](../../../ml/inference/predictor.py#L99) | Scores → shares that add up to 1 | Impossible numbers give `500` | **The shares always add up to 1, also for a photo of a car** |
| 12 | Calibration | Same, temperature 1.0989 and 1.4766 | Shares → milder shares | Fitted on validation photos | Only valid for photos like those. It never changes the order |
| 13 | Decision | [predictor.py:118](../../../ml/inference/predictor.py#L118), [decision.py:30](../../../ai-service/app/core/decision.py#L30) `decide` | Confidence, warnings → decision | 0.70 limit, quality warnings, rosette rule | Sure but wrong photos pass |
| 14 | Status | [decision.py:47](../../../ai-service/app/core/decision.py#L47) | → `ACCEPTED`, `AMBIGUOUS`, `LOW_CONFIDENCE` or `REVIEW_REQUIRED` | – | V1 never sends `UNKNOWN` |
| 15 | Label | [decision.py:58](../../../ai-service/app/core/decision.py#L58) | → `predicted_class` always, `displayable_class` only if accepted | Two fields, one of them safe | **Whoever reads the old field gets a label every time** |
| 16 | Severity | None in V1 | – | – | See the backend |
| 17 | Alternatives | [predictor.py:103](../../../ml/inference/predictor.py#L103) | → best 3 classes | Order and names are checked | Sent for held-back results too |
| 18 | Errors | [execution.py:24](../../../ai-service/app/services/execution.py#L24) `to_service_error` | Failure → code | No label with an error | – |
| 19 | Response | [prediction.py:49](../../../ai-service/app/schemas/prediction.py#L49) `PredictionResponse` | → JSON | Strict types, consistent ranking | See gap 1 |

The quality check runs beside step 8: [quality.py:14](../../../ai-service/app/services/quality.py#L14). It gives warnings only.

## What can each step notice?

| Step | Wrong kind of photo? | Uncertainty? | Can it hold back a real crop photo? |
| --- | --- | --- | --- |
| 1 Crop from the address | No | No | No |
| 2–5 File checks | No. Only unusable files | No | Yes: large files, HEIC, damaged files |
| 6–9 Preparation | No | No | No |
| 10–12 Prediction | No | Partly | – |
| 13–14 Limit of 0.70 | **Only by accident**, when the model is unsure | Yes, partly | Yes: 8 of 178 fair photos |
| 13–14 Quality | No. A car can be sharp | No | Yes: 5 of 178 |
| 13–14 Rosette rule | No | Label only | Yes, on purpose |
| 18–19 Errors, response | No | No | No |

"Fair" means photos that neither trained V1 nor resemble its training photos closely.

## What happens after the AI service

This is Member 2's code. We only read it.

| # | Step | Code | What we found |
| --- | --- | --- | --- |
| 20a | App, before sending | [DiagnosePage.jsx:186](../../../frontend/src/pages/DiagnosePage.jsx#L186) | 5 MB limit |
| 20b | Upload | [upload.middleware.ts:13](../../../backend/src/middlewares/upload.middleware.ts#L13), [storage.service.ts:95](../../../backend/src/services/storage.service.ts#L95) | 5 MB limit. The declared type must match the content |
| 20c | Crop choice | [prediction.service.ts:75](../../../backend/src/services/prediction.service.ts#L75), [:101](../../../backend/src/services/prediction.service.ts#L101) | The crop type wins over the crop record, **without a warning when they differ** |
| 20d | Several photos | [prediction.service.ts:113](../../../backend/src/services/prediction.service.ts#L113) | Up to 5 accepted, **only the first is analysed** |
| 20e | Reading the answer | [ai.types.ts:100](../../../backend/src/integrations/ai/ai.types.ts#L100) | Knows `low_confidence`. Does not know `prediction_status`, `displayable_class`, `quality_warnings` or `advisory_message` |
| 20f | Label | [fastapi-ai.client.ts:396](../../../backend/src/integrations/ai/fastapi-ai.client.ts#L396) | Built from `predicted_class`, so always filled |
| 20g | Severity | [prediction.service.ts:151](../../../backend/src/services/prediction.service.ts#L151) | Good: comes from the farmer's observations, not from confidence |
| 20h | Advice | [recommendation-engine.service.ts:174](../../../backend/src/services/recommendation-engine.service.ts#L174) | An uncertain label gets a warning first, **and then the advice for that disease** |
| 20i | Screen | [DiagnosePage.jsx:536](../../../frontend/src/pages/DiagnosePage.jsx#L536) | Name, green or red badge and top 3, always. A warning box if `low_confidence` is set |

## Gaps found in this audit

| # | Gap | Effect | Checked by |
| --- | --- | --- | --- |
| 1 | **A confident label with only a quality warning is held back by the AI service, but nobody notices.** Status is `REVIEW_REQUIRED`, but `low_confidence` is false and `advisory_message` is empty ([decision.py:57](../../../ai-service/app/core/decision.py#L57)) | The app shows it as a normal result with verified advice | Run, see below |
| 2 | The app shows a name for every status | Uncertain labels look like diagnoses with a note | Code, run |
| 3 | An uncertain "healthy" still gets the green badge "Healthy" | The farmer may do nothing | Code |
| 4 | **The quality check and the model look at different parts of the photo.** The check uses the middle square, the model the whole photo | For a 4:3 photo, the check sees about 57% of it, for 16:9 about 43% | Code, calculated |
| 5 | Different crops in the crop record and the crop type go unnoticed | Wrong model, wrong names | Code |
| 6 | `docker-compose.yml` uses **made-up** diagnoses unless `AI_PROVIDER` is set ([line 52](../../../docker-compose.yml#L52)) | An internal test could show invented results. The screen says only "Source: MOCK" | Code |

Gap 1 also corrects our [earlier advice](../07_AI_BACKEND_CONTRACT_TEST_REPORT.md#proposed-changes-for-member-2) to Member 2: "otherwise show `advisory_message`" would show nothing in this case.

## One run through the real chain

The real V1 models, the backend's own client and advice code, and its own knowledge entries. No database, no app. We used the three test photos in the repository, changed copies of them, and generated noise.

| Photo | Crop chosen | AI service | Name for the farmer | Advice |
| --- | --- | --- | --- | --- |
| Cotton leaf | Cotton | `ACCEPTED`, 1.00 | Fusarium Wilt | Verified |
| Groundnut leaf | Groundnut | `ACCEPTED`, 1.00 | Rust | Verified |
| **Tomato leaf** | Groundnut | `ACCEPTED`, 0.89 | **Groundnut - Healthy** | **Verified** |
| Groundnut leaf | Cotton | `ACCEPTED`, 0.99 | **Cotton - Curl Virus** | **Verified** |
| Colour noise | Cotton | `ACCEPTED`, 1.00 | **Cotton - Bacterial Blight** | **Verified** |
| Groundnut leaf with rust, strongly blurred | Groundnut | `REVIEW_REQUIRED`, 0.90 | **Late Leaf Spot** | **Verified.** This is gap 1 |
| Tomato leaf | Cotton | `AMBIGUOUS`, 0.66 | Herbicide Growth Damage | Warning, then advice |
| Cotton leaf | Groundnut | `AMBIGUOUS`, 0.54 | Early Leaf Spot | Warning, then advice |

These are examples, not rates. "Verified" is the backend's word for advice with a source. No expert has approved it.

# 01. How a prediction is made

For developers of the AI service and the backend. 26 December 2026. Commit `c7e66c8` plus uncommitted changes.

This page describes the state **before** the reliability work, and what changed. V1 is the default. V2 is off by default.

## Request path

| Step | Code | Result | If it fails |
| --- | --- | --- | --- |
| 1. Upload | [main.py](../../ai-service/app/main.py), [routes.py](../../ai-service/app/api/routes.py), [v2_routes.py](../../ai-service/app/api/v2_routes.py) | `POST /predict/{crop}` or `/v2/predict/{crop}`, field `file` | `404`, `413`, `422` |
| 2. Decode and check | [image_validation.py](../../ai-service/app/utils/image_validation.py) | Upright RGB image | `400`, `413`, `415` |
| 3. Photo quality | [quality.py](../../ai-service/app/services/quality.py) | V1: warnings only. V2: may reject | V2: `REJECTED_QUALITY` |
| 4. Crop check (V2 only) | [reliability_manager.py](../../ai-service/app/services/reliability_manager.py) | Cotton, groundnut, other crop or not a plant | Three kinds of rejection |
| 5. Disease model | [predictor.py](../../ml/inference/predictor.py) (V1), `reliability_manager.py` (V2) | Class scores, with calibrated confidence | `500`, or `INTERNAL_ERROR` in V2 |
| 6. Unfamiliar photo check (V2 only) | `reliability_manager.py` | Distance from the training photos | `REJECTED_OOD` |
| 7. Decision | [decision.py](../../ai-service/app/core/decision.py) (**new**) | May the label be shown? | Label held back |
| 8. Label safety | [label_safety.py](../../ai-service/app/core/label_safety.py) | Rosette always needs an expert | |
| 9. Response | [prediction.py](../../ai-service/app/schemas/prediction.py), [reliability.py](../../ai-service/app/schemas/reliability.py) | Checked JSON | `500 INVALID_MODEL_OUTPUT` |
| 10. Backend client | [fastapi-ai.client.ts](../../backend/src/integrations/ai/fastapi-ai.client.ts) | Checked again with Zod | `502`, `503`, `504`, `422` |
| 11. Advice and severity | [prediction.service.ts](../../backend/src/services/prediction.service.ts) | Stored result for the app | |

- **The caller chooses the crop.** V1 trusts that choice. Only V2 checks it.
- **Models load once, at startup.** A file that does not match its recorded hash is refused.
- **Severity comes from the backend**, not from the AI service.
- The files `services/inference.py` and `routes/prediction.py` are empty and unused. We left them.

## The three earlier gaps

Earlier reports listed three situations that had not been tested from end to end. A [later report](../ai-audit/87_LIVE_V2_GAP_CLOSURE_REPORT.md) tested them. We checked again.

| Earlier gap | Does it still exist? | What we found instead |
| --- | --- | --- |
| Low margin in the crop check | **No.** Such photos are rejected | The message always blamed the margin, even if another limit had failed. Fixed |
| Unfamiliar photo after the crop check | **No.** V2 rejects it | The only proof needed a dataset photo. A committed photo now proves it in the tests |
| Malformed AI responses | **No, in the backend.** It answers `502` | The AI service itself could **send** invalid V1 results. Fixed |

## New problems found

| # | Problem | Cause | Status |
| --- | --- | --- | --- |
| 1 | V2's low-confidence warning did not reach the backend's advice step | V2 stored the flag one level deeper than the backend looks | Fixed in the AI service |
| 2 | V1 returned `200` for impossible results, such as confidence 1.2 or a repeated class | The response types were too loose | Fixed |
| 3 | No time limit for a prediction | The backend gave up after 15 s, while the AI service kept working through the queue | Fixed |
| 4 | Running out of memory looked like a bad photo or a general error | One catch-all handler | Fixed |
| 5 | A very large upload was written to disk before it was refused | The size was checked after the form was read | Fixed when the size is declared |
| 6 | The reported V1 version could change if the registry file changed after loading | The version was read from the newer file | Fixed |
| 7 | No ID for a single prediction, and no metrics | Not built | Added |
| 8 | V1 names a disease for photos that are not leaves | V1 has no crop check | **Open.** Only V2 solves it |
| 9 | V1 often calls a sick groundnut leaf healthy | The two look alike to the model | **Open.** See [page 02](02_CONFIDENCE_GATE_ANALYSIS.md#sick-groundnut-leaves-called-healthy) |

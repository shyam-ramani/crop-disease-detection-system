# 01. Design of the two changes

For the AI team and Member 2. 26 December 2026. Implemented and tested in the AI service.

> **Two changes, no new status, no new limit.** A poor photo now gets a clear message and a clear flag. Every prediction now says that the crop was not checked.

## What the audit of the code showed

| Question | Answer |
| --- | --- |
| Which checks exist? | File: size, format, damage, at least 32 pixels, shape. Photo: blur, too dark, too bright |
| Which part does the photo check see? | The middle square of 224 × 224, after shrinking the short side to 256 ([quality.py](../../../ai-service/app/services/quality.py)) |
| Which part does V1 see? | The whole photo, squeezed to 224 × 224 ([predictor.py](../../../ml/inference/predictor.py)) |
| Can the check miss a problem? | **Yes**, outside the middle. A test now records this |
| Was a result lost? | **Yes.** A sure label on a poor photo was held back, but without a message, and `low_confidence` was false |
| Did the backend notice? | **No.** It reads only `low_confidence` and treated the photo as normal |

## Decisions

| Decision | Reason |
| --- | --- |
| Keep `REVIEW_REQUIRED` with the reason `BLURRY`, `TOO_DARK` or `OVEREXPOSED` | It already means "held back". A new `IMAGE_QUALITY_INSUFFICIENT` would say the same twice |
| An uncertain label on a poor photo keeps `LOW_CONFIDENCE` or `AMBIGUOUS` | Existing behaviour. The message now explains the photo, because that helps more |
| `do_not_rely_on_prediction` is calculated from the status | It can never contradict the status |
| It is true for **every** held-back result, not only for poor photos | "False" beside an uncertain result would mislead |
| **Set `low_confidence` for poor photos** | See below |
| `crop_identity_checked` accepts only `false` | A wrong `true` becomes an error, not a false claim |
| Rosette on a poor photo: expert warning first, then the photo problem | Neither warning hides the other |
| Error answers stay as they are | They contain no prediction, and an existing test fixes their three fields |
| V2 gets both fields, nothing else | V2 stays off |

### The one existing value that changed

`low_confidence` is now `true` for a poor photo, even if the model is sure. The confidence itself is unchanged.

- **Why:** it is the only flag that the present backend reads. Without it, the new fields would help nobody until Member 2 changes the backend.
- **It follows the existing rule** in [decision.py](../../../ai-service/app/core/decision.py): a held-back label sets this flag. Rosette already did so.
- **One old test expected `false`.** We changed that line to `true`. The test is stricter than before.
- **To undo it:** remove `or bool(quality_warnings)` in `decide()` and change the tests back.

## Not changed, on purpose

- **The checked part of the photo.** See the [measurement](02_POOR_PHOTO_WARNING_BEHAVIOUR.md#why-the-check-still-looks-only-at-the-middle).
- Limits, models, classes, calibration, preparation of photos, advice rules, backend and app.

# 04. Checking what the AI service sends

For developers of both services. 26 December 2026.

## The problem

V1's response types accepted almost anything. With a faulty model result, V1 answered `200` in 8 of 11 test cases. Examples: confidence 1.2, a repeated class, or a disease name that the model does not have.

## The fix

The response is now built and checked before it is sent. A bad result becomes `500 INVALID_MODEL_OUTPUT`, with no disease name.

| Check | V1 | V2 |
| --- | :---: | :---: |
| Confidence is a real number from 0 to 1, not text | Yes | Yes |
| Crop is cotton or groundnut | Yes | Yes |
| Status is one of the known values | Yes | Yes |
| Alternatives are a sorted list without repeats | Yes | Yes |
| The first alternative is the reported class | Yes | Yes |
| The class belongs to the model | Yes | By design: names come from the verified settings |
| A label exists only with `ACCEPTED` | | Yes |

Code: [prediction.py](../../ai-service/app/schemas/prediction.py), [reliability.py](../../ai-service/app/schemas/reliability.py). Tests: [test_error_handling.py](../../ai-service/tests/test_error_handling.py).

## New response fields

Every old field keeps its name, type and meaning, except where noted. The backend ignores fields that it does not know.

| Field | Where | Meaning |
| --- | --- | --- |
| `prediction_id` | V1, V2 | Unique ID, also in the log |
| `prediction_status` | V1, V2 | See [page 02](02_CONFIDENCE_GATE_ANALYSIS.md#what-the-service-now-says). Empty only after `INTERNAL_ERROR` |
| `decision_reasons` | V1, V2 | `LOW_CONFIDENCE`, `TWO_CLASSES_CLOSE`, `UNVERIFIED_LABEL`, `BLURRY`, `TOO_DARK`, `OVEREXPOSED`, or V2's rejection status |
| `confidence_margin` | V1, V2 | Gap between the best two confidences |
| `displayable_class` | V1, V2 | The class, only when `ACCEPTED` |
| `low_confidence` | **V2, top level** | Copy of the flag inside `disease_prediction` |

**One small change of meaning:** `advisory_message` used to be filled only for rosette. It now also has text for `LOW_CONFIDENCE` and `AMBIGUOUS`.

## Example: a held-back V1 result

A tomato leaf sent as cotton, shortened:

```json
{
  "success": true,
  "prediction_id": "e72098704069494c83c0b360e817bfcc",
  "crop": "cotton",
  "prediction_status": "AMBIGUOUS",
  "decision_reasons": ["LOW_CONFIDENCE", "TWO_CLASSES_CLOSE"],
  "predicted_class": "herbicide_growth_damage",
  "displayable_class": null,
  "confidence": 0.6607,
  "confidence_margin": 0.4239,
  "low_confidence": true,
  "requires_expert_review": true
}
```

## Limits

`predicted_class` is still filled for held-back V1 and V2 labels, because the backend refuses a response without it. Removing it would need a new API version, agreed with Member 2.

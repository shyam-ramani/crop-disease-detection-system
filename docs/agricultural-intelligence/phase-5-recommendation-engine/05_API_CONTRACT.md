# 5. API contract

For the backend team. Version 1 of the path, engine version 1.0.0, 26 December 2026.

`POST /v1/recommendations` on the AI service (port 8000). Like the rest of that service it has no login, so call it only from the backend.

**Today it returns no advice for any class.** It returns a safe message and the reasons.

## Request

JSON. Copy the values from the prediction response. Unknown fields are refused.

| Field | Needed | From V1 | From V2 |
| --- | --- | --- | --- |
| `prediction_id` | Yes | `prediction_id` | `prediction_id` |
| `crop` | Yes | `crop` | `crop` |
| `prediction_status` | Yes, may be null | `prediction_status` | `prediction_status` |
| `predicted_class` | No | `predicted_class` | `disease_prediction.predicted_class`, or null |
| `low_confidence` | No, but please send it | `low_confidence` | `low_confidence` |
| `gate_status` | For V2 | Leave out | `gate_status` |
| `state` | No | The farm's state | The farm's state |

```json
{
  "prediction_id": "9f3c",
  "crop": "cotton",
  "predicted_class": "bacterial_blight",
  "prediction_status": "ACCEPTED",
  "low_confidence": false,
  "state": "Gujarat"
}
```

**The service stores no predictions, so it cannot check that these values are true.** It checks their form only. Send the stored prediction, never values from the app.

## Response, 200

This is a real answer from the running service.

```json
{
  "recommendation_id": "bf8e96a3e344576c85b572fbbb3f4200",
  "prediction_id": "9f3c",
  "crop": "cotton",
  "disease_or_class": "bacterial_blight",
  "display_name": null,
  "diagnosis_confirmed": false,
  "recommendation_status": "NO_APPROVED_GUIDANCE",
  "reasons": ["NO_EXPERT_APPROVAL"],
  "message": "We have no approved advice for this result yet. The photo result is only a possible match. Ask your local agriculture office before treating the crop.",
  "recommendations": [],
  "evidence": [],
  "warnings": [
    {"code": "NOT_A_DIAGNOSIS", "message": "A photo cannot confirm a disease."},
    {"code": "CROP_NOT_CHECKED", "message": "The tool has not checked that the photo shows the selected crop."}
  ],
  "requires_expert_review": true,
  "generated_at": "2026-12-26T16:07:13.523040Z",
  "knowledge_base_version": "1.3.0",
  "engine_version": "1.0.0"
}
```

| Field | Use |
| --- | --- |
| `recommendation_id` | The same input and versions give the same ID |
| `disease_or_class` | The class you sent. An identifier; do not show it as a diagnosis |
| `display_name` | Set only when advice is available |
| `diagnosis_confirmed` | Always `false` |
| `recommendation_status`, `reasons` | For your code. [Document 3](03_ELIGIBILITY_AND_SAFETY_RULES.md) lists them |
| `message`, `warnings[].message` | Safe to show to a farmer as they are |
| `recommendations`, `evidence` | Empty unless the status is `AVAILABLE`. [Document 4](04_EVIDENCE_TRACEABILITY.md) shows an item |
| `requires_expert_review` | `false` only for a healthy result, or when no class was sent |

Text is in English only.

## Errors

| Status | Code | When |
| --- | --- | --- |
| 422 | `INVALID_REQUEST` | A missing field, wrong value or unknown field. `detail` names the field but never repeats the value |
| 503 | `KNOWLEDGE_UNAVAILABLE` | The knowledge base did not load. Predictions keep working |
| 500 | `INTERNAL_ERROR` | Unexpected failure. No details are shown |

On any error, show no advice.

## Compatibility

- Existing paths and prediction responses have not changed.
- We may add fields, reason codes and warning codes. Ignore the ones you do not know.
- Treat an unknown `recommendation_status` as "no advice".
- A breaking change would get a new path.

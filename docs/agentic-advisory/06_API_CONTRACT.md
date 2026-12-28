# Agentic advisory: contract

For: Member 2. Date: 27 December 2026.

**`POST /v1/agricultural-advisories` is off by default and only for signed calls of the backend. `/predict` and `/api/v1/predictions` stay as they are.
Member 2 has not reviewed this page.**

Version 2.0, changed by the [audit](11_POST_IMPLEMENTATION_AUDIT.md). New: header `X-Advisory-Nonce`, field `predicted_at`, error 409, `model_version` in the answer. Version 1.0 was never used.

| File | Content |
| --- | --- |
| [advisory-openapi.json](contracts/advisory-openapi.json) | Exact schema |
| [advisory-examples.json](contracts/advisory-examples.json) | 7 full requests and answers, all errors, a test value for the signature |
| [advisory-tools.json](contracts/advisory-tools.json) | Tools and limits |

Tests fail if these files and the code differ.

## Signature

| Header | Value |
| --- | --- |
| `X-Advisory-Timestamp` | Unix time in seconds, at most 5 minutes off |
| `X-Advisory-Nonce` | A new random value for each call: 16 to 64 letters, digits, `_` or `-`. It works once |
| `X-Advisory-Signature` | HMAC-SHA256 in hex of the timestamp, a dot, the nonce, a dot, and the exact bytes of the body |

## Request

```json
{
  "prediction": {
    "prediction_id": "example-prediction-1", "farmer_id": "example-farmer-1", "farm_id": "example-farm-1",
    "predicted_at": "2026-12-26T09:00:00Z", "crop": "cotton", "disease": "bacterial_blight", "confidence": 0.93, "status": "ACCEPTED", "low_confidence": false,
    "requires_expert_review": false, "invalidated": false, "inference_source": "FASTAPI", "model_version": "1.0.0"
  },
  "requester": {"farmer_id": "example-farmer-1"},
  "farm_context": {
    "farm_id": "example-farm-1", "farmer_id": "example-farmer-1", "state": "Gujarat", "district": "Junagadh", "crop_stage": "VEGETATIVE",
    "soil_measurements": [
      {"parameter": "nitrogen", "value": 210.0, "unit": "kg_per_ha", "source": "SOIL_HEALTH_CARD", "measured_on": "2026-05-10"}
    ]
  },
  "preferences": {"language": "en", "include_chemical_information": false},
  "consent": {"district_weather": true}
}
```

| Rule | Reason |
| --- | --- |
| Each value of `prediction` comes from the database, never from the browser | Otherwise anybody could invent a result |
| Ids are opaque. No name, phone number, village or coordinates. Unknown fields give 422 | Nothing here needs them |
| `farm_id` of the prediction is the farm of `farm_context`. Without it there are no steps | Soil and place must belong to the plant on the photo |
| `predicted_at` has a time zone. Older than 14 days: no steps | A plant changes |
| `disease` is the class of the model, such as `bacterial_blight` | A display name is not found |

The task also named a field for the village. It was left out on purpose, because no rule would use it.

## Answer (shortened)

```json
{
  "status": "DRAFT_FOR_EXPERT_REVIEW", "reasons": ["NO_EXPERT_APPROVAL"], "disease": "bacterial_blight", "model_version": "1.0.0",
  "prevention_steps": [{
    "action": "Use healthy, acid-delinted seed", "applicability": "INDIA_INCLUDING_GUJARAT", "evidence_state": "VERIFIED_OFFICIAL",
    "source_ids": ["SRC_CICR", "SRC_T_BLB"], "time_relevance": "ANOTHER_STAGE", "requires_expert_review": true
  }],
  "treatment_information": {"status": "NOT_REQUESTED", "items": [], "message": "Do not use any product based only on this advisory."},
  "expert_review_required": true, "farmer_release_approved": false, "model_prediction_unchanged": true
}
```

| `status` | Meaning |
| --- | --- |
| `AVAILABLE` | Steps of an entry that an expert approved. Does not happen today |
| `DRAFT_FOR_EXPERT_REVIEW` | Steps for the expert, not for the farmer |
| `INSUFFICIENT_EVIDENCE` | No step. Show `message` |
| `EXPERT_REVIEW_REQUIRED` | The photo result is uncertain. No step |
| `NOT_ELIGIBLE` | Healthy, not recognised, withdrawn, made-up or too old result, or no farm. No step |

For the last two, `disease` is `null`, so that a page cannot show the name by mistake.

**`farmer_release_approved` is always `false`. While it is false, show no step to a farmer.**

## Errors

| Status | Code | Try again |
| --- | --- | --- |
| 401 | `NOT_AUTHENTICATED` | No. Check key, clock and bytes |
| 403 | `ADVISORY_NOT_ALLOWED` | No |
| 404 | `NOT_FOUND` | No. Switched off |
| 409 | `REQUEST_REPLAYED` | Once, signed with a new nonce |
| 413, 422 | `REQUEST_TOO_LARGE`, `INVALID_REQUEST` | No |
| 429 | `RATE_LIMITED` | After the seconds in `Retry-After` |
| 500 | `INTERNAL_ERROR` | No. The page must work without the advisory |
| 503 | `ADVISORY_NOT_CONFIGURED`, `KNOWLEDGE_UNAVAILABLE` | After the settings are fixed |

New fields may be added. A removed field or a new meaning gets a new `schema_version` (now `2.0`).

# 07. Do the AI service and the backend understand each other?

For Member 2 and the AI team. 26 December 2026.

> **Yes, for both crops and both versions.** One real mismatch was found and fixed in the AI service. No backend file was changed.

## How it was tested

[test_backend_contract.py](../../ai-service/tests/test_backend_contract.py) runs the backend's own `FastApiAiClient` and its advice step in Node.js. It talks to the real AI service over HTTP, or to a small fake server that sends broken answers.

**Not covered:** Express routes, login, storage and the database. The backend's own 127 tests cover those separately with test doubles.

## Test matrix

"Backend" is the status that the client gives to the rest of the backend.

| # | Case | AI service | Backend | Result |
| --- | --- | --- | --- | --- |
| 1 | Valid cotton, V1 and V2 | `200` | Accepted | Pass, real models |
| 2 | Valid groundnut, V1 and V2 | `200` | Accepted | Pass, real models |
| 3 | Low confidence | `200`, `low_confidence: true` | Advice held back | Pass, after the fix |
| 4 | Ambiguous | Same signal as case 3 | Advice held back | Pass, after the fix |
| 5 | Unsupported crop, V2 | `REJECTED_UNSUPPORTED_CROP` | `422` | Pass, real models |
| 6 | Not a plant, V2 | `REJECTED_NON_PLANT` | `422` | Pass, drawing only |
| 7 | Damaged image | `400` | `400` | Pass |
| 8 | Unfamiliar photo, V2 | `REJECTED_OOD` | `422` | Pass, real models |
| 9 | Model unavailable | `503` | `503` | Pass |
| 10 | Timeout / service absent | None | `504` / `503` | Pass |
| 11 | Empty body, bad JSON, `null`, list, text, HTML | `200` | `502` | Pass |
| 12 | Missing crop, disease or status | `200` | `502` | Pass |
| 13 | Confidence as text, below 0, above 1 | `200` | `502` | Pass |
| 14 | Unknown V2 status | `200` | `502` | Pass |
| 15 | Login failure | `401`, from the fake server | `502` | Pass. The real service has no login |
| 16 | Upload over the limit | `413` | `413` | Pass |

No broken answer became a healthy result. Six rejections in a row do not open V2's circuit breaker, but repeated outages do.

## The mismatch that was fixed

| | |
| --- | --- |
| **Problem** | A V2 label held back as uncertain was treated as certain in the severity step |
| **AI service sent** | `disease_prediction.low_confidence: true` |
| **Backend reads** | `rawResponse.low_confidence`, at the top level ([prediction.service.ts:136](../../backend/src/services/prediction.service.ts#L136)) |
| **Worst case** | Rosette with high confidence. The advice step has its own 0.70 limit, but rosette can pass that |
| **Fix** | V2 now sends the flag at the top level too. Nothing was removed |
| **Proof** | The same test fails with the old AI service (`INSUFFICIENT_FIELD_EVIDENCE`) and passes now (`AI_LOW_CONFIDENCE`) |

## Accepted today, but should be refused

The backend accepts these answers. The AI service cannot send the first four, because it checks itself. A test will fail when the backend starts to refuse any of them, as a reminder to update this list.

| Answer | V1 | V2 |
| --- | :---: | :---: |
| A different supported crop than requested | Accepted | Accepted |
| An unknown crop, such as tomato | Accepted | Refused |
| Repeated alternatives | Accepted | Accepted |
| Missing prediction ID | Accepted | Accepted |
| Unknown model version | Accepted | Accepted |
| Extra nested fields | Ignored | Ignored |
| A 5 MB answer | Accepted | Accepted |

## Proposed changes for Member 2

We made none of these. The first two matter most.

| # | Change | File |
| --- | --- | --- |
| 1 | Show a disease name only when `prediction_status` is `ACCEPTED`. Otherwise show `advisory_message`. Today, a held-back label is still saved as `predictedDisease` | `fastapi-ai.client.ts`, `ai.types.ts`, `prediction.service.ts`, app result page |
| 2 | Check that `crop` equals the requested crop | `fastapi-ai.client.ts` |
| 3 | Read `requires_expert_review` and `quality_warnings` in V1 | `ai.types.ts`, `fastapi-ai.client.ts` |
| 4 | Save the real `model_version`. V1 is fixed as "1.0.0" and V2 as "2.0.0" | `fastapi-ai.client.ts` |
| 5 | Send `X-Request-ID`, so that both logs share one ID | `fastapi-ai.client.ts` |
| 6 | Limit the size of the answer | `fastapi-ai.client.ts` |
| 7 | Count a malformed answer or `INTERNAL_ERROR` as a failure in the circuit breaker. V1 has no breaker | `fastapi-ai.client.ts` |

Old answers without the new fields should still work, so treat a missing `prediction_status` as "use `low_confidence`".

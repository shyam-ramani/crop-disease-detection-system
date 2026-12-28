# Agentic advisory: checklist for the connection

For: Member 2. Date: 27 December 2026.

**Please start with point 0. It is needed even if the advisory is never connected. The rest waits for the project lead
([decisions](19_PROJECT_LEAD_DECISIONS_REQUIRED.md)). Nothing here was applied, and no approval from you is assumed.**

This list replaces the order of steps in the [handoff](09_MEMBER2_INTEGRATION_HANDOFF.md). Exact schema: [advisory-openapi.json](contracts/advisory-openapi.json).

## 0. First: held-back results

- [ ] Review and apply the ready patch, so that uncertain photos are not shown as diseases ([instructions](12_PREDICTION_STATUS_SAFETY_AUDIT.md), part 4).
- [ ] Take the V2 model version from `rawResponse.model_versions.disease` instead of the fixed `2.0.0`.

## 1. Backend

| # | Change | Reason |
| --- | --- | --- |
| 1 | New settings `AGENTIC_ADVISORY_ENABLED` (default `false`) and `AGENTIC_ADVISORY_SHARED_KEY` | Off until approved |
| 2 | New address, for example `POST /api/v1/predictions/:id/advisory`, only for signed-in users | The browser never calls the AI service |
| 3 | Load prediction and farm by id. Stop with 404 or 403 if one is missing or belongs to somebody else | The AI service cannot check this |
| 4 | Build the request as in [advisory-payload.example.ts](proposals/advisory-payload.example.ts) | Right fields for V1 and V2 |
| 5 | Sign and send as in [advisory-client.example.ts](proposals/advisory-client.example.ts) | |
| 6 | Hold everything back while `farmer_release_approved` is `false` | No expert has approved a step |

Both examples were run with Node against the AI service. They were not compiled in your project.

| Case | What happens |
| --- | --- |
| Prediction without a farm | No steps. `Prediction.farmId` may be empty today, so the farmer has to choose a farm before taking the photo |
| Prediction made by an admin for a farm of somebody else | 403, because `Prediction.farmerId` is then the admin |
| An agronomist wants to read a draft | **Not possible yet.** The request must come from the owner. Do not send the owner's id for another user. The project lead has to decide |

## 2. Database fields

| Field | Exists | Needed for |
| --- | --- | --- |
| Farm: soil type | Yes | Shown only |
| Farm: state | No | Without it the answer warns that it is for Gujarat only |
| Farm: district | No | Weather |
| Crop: stage | No | What is useful now |
| Soil test values with unit, source and date | No | Steps about fertiliser |
| Consent for weather | No | Weather |
| Language | No | Gujarati, later |
| Village | | **Not needed. Please do not send it** |

Everything missing is simply left out. The advisory then says so and assumes nothing. Never work out state or district from the coordinates.

## 3. Prisma

- [ ] Look at the [proposal](proposals/schema_proposal.md). It is not a migration, and it was not tested.
- [ ] Wait for decision 8 before you write one.
- [ ] Only add optional fields, so that old rows stay valid.

## 4. App

| Status | Show |
| --- | --- |
| `AVAILABLE` and `farmer_release_approved: true` | Steps. Does not happen today |
| `DRAFT_FOR_EXPERT_REVIEW` | Nothing to the farmer |
| `INSUFFICIENT_EVIDENCE`, `EXPERT_REVIEW_REQUIRED`, `NOT_ELIGIBLE` | Only `message`. No name, no percentage |
| Any error | The page of the prediction as before, without an error message about the advisory |

- [ ] Show `warnings` and the credit of the weather service wherever steps or weather are ever shown.
- [ ] Never show `evidence_state` as a promise.

## 5. Signed request

```
POST /v1/agricultural-advisories
Content-Type: application/json
X-Advisory-Timestamp: 1800000000
X-Advisory-Nonce: example-nonce-0001
X-Advisory-Signature: 4fec1863a1827957eb238f5d1e7e21822234a29676ca0b01f2f3b05ecdf75721

{"example":true}
```

This is the test value of [advisory-examples.json](contracts/advisory-examples.json), with the key that is written there. Your code must give the same signature.
The body is only for the signature test. A full request stands in the same file.

- [ ] Sign the text `timestamp.nonce.body` and send exactly the same body text.
- [ ] Make a new nonce for each call, for example with `randomUUID()`.
- [ ] Keep the clocks of both servers right. More than 5 minutes off means 401.

## 6. Answer

- [ ] Check it with a schema before you use it. `schema_version` must be `2.0`.
- [ ] `prediction_id`, `crop` and `model_version` must be the ones you sent.
- [ ] `disease` is `null` when the photo result may not be shown.
- [ ] Do not store the answer before the time of storage is decided.

## 7. Errors

| Status | Code | Do |
| --- | --- | --- |
| 401 | `NOT_AUTHENTICATED` | Do not repeat. Check key, clock, nonce and bytes |
| 403 | `ADVISORY_NOT_ALLOWED` | Do not repeat |
| 404 | `NOT_FOUND` | Switched off. Go on without it |
| 409 | `REQUEST_REPLAYED` | Repeat once with a new nonce |
| 413, 422 | `REQUEST_TOO_LARGE`, `INVALID_REQUEST` | Do not repeat. This is a fault in the program |
| 429 | `RATE_LIMITED` | Wait as long as `Retry-After` says |
| 500, 503 | `INTERNAL_ERROR`, `ADVISORY_NOT_CONFIGURED`, `KNOWLEDGE_UNAVAILABLE` | Go on without it |

- [ ] Wait at least 12 s. The tools of the advisory stop after 9 s.
- [ ] After a time limit you may ask once more, signed again. The same content within 5 minutes gives the same `advisory_id`, so nothing happens twice.

## 8. Security

- [ ] Key: random, at least 32 characters, only on the two servers. Not in Git, not in a variable that starts with `VITE_`, not in a log.
- [ ] The farmer comes from the login. No value of the prediction comes from the browser.
- [ ] Https between the servers if they are not on the same machine.
- [ ] Do not log the body. It holds farm data.
- [ ] A limit for each user on the new address as well.

## 9. Tests to write

| Test | Expected |
| --- | --- |
| Signature test value | Same signature |
| Own prediction, `ACCEPTED` | Request is sent with values of the database |
| Prediction or farm of another farmer | 403 or 404, nothing is sent |
| Browser sends its own disease, confidence or status | Ignored |
| Each status that is not `ACCEPTED` | No name and no step |
| Prediction without a farm | No step |
| V1 and V2 record | Right class and version |
| AI service off, slow, or with a broken answer | Page works as before |
| `farmer_release_approved: false` | Steps are not in the answer of the backend |
| Key | Not in the answer, the log or the app |

## 10. Way back

| Step | Effect |
| --- | --- |
| Set `AGENTIC_ADVISORY_ENABLED=false` in the backend | No more calls |
| Set the same in the AI service and restart it | Address answers 404. Predictions go on |
| Change the shared key, if somebody else may have seen it | Old key is useless |
| Database | New fields are optional and can stay empty |

- [ ] Try the way back once before the first real use.

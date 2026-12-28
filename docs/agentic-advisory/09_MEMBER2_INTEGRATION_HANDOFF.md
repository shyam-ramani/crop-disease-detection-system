# Agentic advisory: handoff to Member 2

For: Member 2. Date: 27 December 2026.

**Nothing has to be built before the project lead has decided ([decisions](10_PROJECT_LEAD_DECISIONS.md)). No file of Member 2 was changed. This page says
what the backend would do.**

Corrected by the audit. The full list is now the [checklist](16_MEMBER2_FINAL_INTEGRATION_CHECKLIST.md).

## Steps, in this order

| # | Step | Owner |
| --- | --- | --- |
| 1 | Finish the waiting patch, so that held-back results are not shown as diseases | Member 2 |
| 2 | Agree on this contract | Both |
| 3 | Put one secret of at least 32 characters into the settings of both servers. Never into the browser or into Git | Both |
| 4 | Decide on the [new fields](proposals/schema_proposal.md) for state, district, crop stage and soil tests | Member 2, project lead |
| 5 | Add a call such as [advisory-client.example.ts](proposals/advisory-client.example.ts) | Member 2 |
| 6 | Test with [advisory-examples.json](contracts/advisory-examples.json) | Both |

## What the backend must do for each request

1. Take the farmer from the login, not from the request.
2. Read the prediction and the farm from the database. Stop if one of them belongs to somebody else.
3. Fill the fields as below and sign the exact bytes that are sent.
4. Show no step while `farmer_release_approved` is `false`. An internal page for the expert may show the draft.

| Field | From |
| --- | --- |
| `prediction_id`, `farmer_id`, `farm_id` | `Prediction.id`, `.farmerId`, `.farmId` |
| `predicted_at` | `Prediction.predictedAt`, otherwise `.createdAt` |
| `disease` | V1: `rawResponse.predicted_class`. V2: `rawResponse.disease_prediction.predicted_class`. **Not** `predictedDisease`, which is a display name |
| `confidence`, `status`, `low_confidence`, `requires_expert_review` | `rawResponse`: `confidence` (V2: in `disease_prediction`), `prediction_status`, `low_confidence`, `requires_expert_review` |
| `gate_status` | `rawResponse`, V2 only. Otherwise leave it out |
| `invalidated` | `true` unless `Prediction.status` is `COMPLETED` |
| `inference_source` | `Prediction.inferenceSource` |
| `model_version` | V1: `rawResponse.model_version`. V2: `rawResponse.model_versions.disease`. **Not** `Prediction.modelVersion`, where the backend writes a fixed text |
| `crop` | `rawResponse.crop` |
| `soil_type` | `Farm.soilType` |
| `state`, `district`, `crop_stage`, `soil_measurements` | Not stored today. Leave out. **Never work them out from the coordinates** |

If `rawResponse` lacks a value, send `null` where the schema allows it. The advisory then refuses, which is right.

## Good to know

- Wait at least 12 s. The advisory stops its own tools after 9 s.
- If the advisory fails, the prediction page must work as before.
- A prediction without a farm gets no steps.
- Texts are fixed. `message` can be shown as it is.

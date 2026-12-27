# Phase 10 — Integration handoff for Member 2

For: Member 2 (backend, app, database, deployment). Date: 27 December 2026.

**This page brings all earlier handoffs together. We changed none of your files. Please start with the safety points in section 1; they need no new
database and nothing from us. Wait with the rest until the project lead has made the [decisions](08_OPEN_BLOCKERS_AND_PROJECT_LEAD_DECISIONS.md).**

## 1. In this order

| # | Work | Why | Waits for |
| --- | --- | --- | --- |
| 1 | Show and save a disease name only if `prediction_status` is `ACCEPTED`. Otherwise show `advisory_message` | A held-back result looks like a diagnosis today | – |
| 2 | Uncertain result: no steps for a disease, no green "Healthy" | Your roadmap item HIGH-2 | – |
| 3 | Take "verified" away from advice that no expert has approved | The label promises an approval that does not exist | Decision 1 |
| 4 | Compose: real service or a clear "test data" sign, 15 seconds, no default secrets | Made-up results can look real | – |
| 5 | Limit `/intelligence/assess` | Gives "VERIFIED" advice for made-up values | Decision 1 |
| 6 | Take `model_version` from the answer, check `crop`, pass on `X-Request-ID` | Needed to trace a result | – |
| 7 | Close the AI service from outside, send the agreed proof | No protection today | Decision 2 |
| 8 | Call `/v1/recommendations` after saving a prediction | One rule for approvals | Decision 1 |
| 9 | Fields for state, district and sensor history | Needed for readings and risk | Decisions 5, 6 |
| 10 | Sensor readings and risk | Last. Nothing of it may be shown to farmers yet | 9 |

## 2. Files you need

| File | Use |
| --- | --- |
| [Contract](02_FINAL_AI_API_CONTRACT.md) | Fields and rules |
| [Schema](contracts/ai-service-openapi.json) | Create types from it. In the OpenAPI file, look up the schema names below |
| [Examples](contracts/ai-service-examples.json) | Answers for your tests without the AI service |
| [Error codes](contracts/ai-service-error-codes.json) | With a note on whether a repeat can help |

## 3. The 14 steps

M1 = Member 1, M2 = Member 2. **"New" means that it does not exist yet. New paths are proposals.**

| # | Step | Who | Endpoint | Request | Answer |
| --- | --- | --- | --- | --- | --- |
| 1 | Farmer signs in | M2 | `POST /api/v1/auth/login` | Email, password | Access token |
| 2 | Farmer chooses farm and crop | M2 | `GET /api/v1/farms`, `GET /api/v1/crops` | – | Own farms and crops |
| 3 | Farmer sends the photo | M2 | `POST /api/v1/uploads` | Field `image`, farm, crop | Image ID |
| 4 | Backend checks photo and owner | M2 | `POST /api/v1/predictions` | `imageId`, `farmId`, `cropId` | – |
| 5 | Backend asks for a prediction | M2 calls, M1 answers | `POST /predict/{crop}` | Field `file` | – |
| 6 | AI service answers with warnings | M1 | The same | – | `PredictionResponse` |
| 7 | Backend saves the result | M2 | Inside step 4 | – | `201`, own prediction ID |
| 8 | Backend asks for advice | M2 calls, M1 answers | `POST /v1/recommendations` (backend call new) | `RecommendationRequest` | – |
| 9 | Engine checks the approval | M1 | The same | – | `RecommendationResponse` |
| 10 | Backend passes on permitted text only | M2 | `GET /api/v1/predictions/{id}` | – | Permitted fields (new) |
| 11 | Readings arrive on their own way | M2 | New, with the sensor phase | Message of a device or a person | Stored |
| 12 | Readings are checked | M2 calls, M1 answers | `POST /v1/environmental-assessments` (backend call new) | `EnvironmentalAssessmentRequest` | `EnvironmentalAssessmentResponse` |
| 13 | Conditions are compared | M2 calls, M1 answers | `POST /v1/disease-risk-assessments` (backend call new) | `DiseaseRiskRequest` | `DiseaseRiskResponse`, no level |
| 14 | App shows everything apart | M2 | Reads from step 10 | – | – |

| # | Database (M2) | If it fails | Security | Test that is needed |
| --- | --- | --- | --- | --- |
| 1 | User, token | `401` | M2: password, limit of tries | Exists |
| 2 | Farm, crop | `404`, `403` | M2: only own records | Exists |
| 3 | `CropImage` | `400`, `413` | M2: check the content, remove camera data | Exists. Camera data: new |
| 4 | – | `403`, `404`, `400` | M2: owner of photo, farm and crop | Exists |
| 5 | Better: save as `PENDING` first | `503`, `504`: try later | Both: proof of the backend | `401` for a wrong proof (new) |
| 6 | – | `400`, `415`, `500` as in the contract | M1: no personal data in logs | Exists in the AI service |
| 7 | `Prediction` with status, class, versions, IDs | Save as `FAILED`, no disease name | M2: values only from the AI answer | One for each status: only `ACCEPTED` has a name (new) |
| 8 | – | **Keep the prediction, show no advice** | M2: values only from the database | Service off: prediction stays (new) |
| 9 | – | `503 KNOWLEDGE_UNAVAILABLE` | M1: unknown fields are refused | Exists in the AI service |
| 10 | Answer with ID, status and versions | No old advice in its place | M2: no raw answer for farmers | Nothing approved: no steps on the page (new) |
| 11 | Reading with all fields of section 4 | Store the raw value, even if step 12 fails | M2: device belongs to the farm | Unknown device is refused (new) |
| 12 | Answer with time and versions | Try later. Readings stay | M2: farm and crop from the database | All 13 [made-up messages](../../../ai-service/tests/synthetic_telemetry.py) (new) |
| 13 | Answer with all four versions | `409`: send without the ID | The same as 12 | No colour, level or alarm appears (new) |
| 14 | – | Each part has its own error text | M2: hide what is not approved | Look at every status in the app (new) |

**What the app shows in step 14**

| Part | Text |
| --- | --- |
| Result, `ACCEPTED` | "Possible: (name)", and "We did not check that the photo shows this crop" |
| Result, all others | `advisory_message`. No name, no top 3, no percentage |
| Advice | `message` and `warnings`. Steps only for `AVAILABLE` |
| Readings | Value, unit, time, state and origin. "Simulated" clearly visible |
| Risk | **Nothing.** The field `approved_for_farmer_display` is `false` |

## 4. Proposed database fields

Only proposals. All are additions and leave old rows as they are.

| Table | Field | From |
| --- | --- | --- |
| `Prediction` | `aiPredictionId`, `requestedCrop`, `aiStatus`, `predictedClass`, `displayableClass` | AI answer |
| | `alternatives`, `decisionReasons`, `qualityWarnings`, `requiresExpertReview` | AI answer |
| | `modelVersion` | Exists. Fill it from the answer |
| New: one row for each advice answer | `predictionId`, `recommendationId`, `status`, `reasons`, `message`, `knowledgeBaseVersion`, `engineVersion`, `generatedAt`, full answer | `/v1/recommendations` |
| New: one row for each assessment | `kind`, `assessmentId`, `deviceId`, `farmId`, `assessedAt`, `status`, `dataOrigin`, all versions, full answer | Steps 12 and 13 |
| `SensorReading` | `measuredAt`, `receivedAt`, `measurementType`, `unit`, `calibrationStatus`, `errorFlag`, `dataOrigin`. `value` may be empty | Device or person |
| `SensorType` | Soil temperature, leaf wetness | [Phase 6](../../agricultural-intelligence/phase-6-environmental-intelligence/08_MEMBER_2_INTEGRATION_HANDOFF.md) |
| `Farm` | `state`, `district`, from fixed lists. Not worked out from coordinates | Farmer |
| New: log that can only grow | Who, what, when | Backend |

One photo should be allowed to belong to several predictions, or a second prediction for it should be refused.

## 5. Two engines for advice

| | Backend | AI service |
| --- | --- | --- |
| Code | `recommendation-engine.service.ts`, `explanation.service.ts` | `app/services/recommendation_engine/` |
| Texts | Table, filled by `knowledge-seed.ts`, 18 classes | Knowledge base 1.3.0, 38 entries |
| "Verified" means | `isVerified: true` and a source. No person | A named expert, a date, a usable source for Gujarat |
| Confident result today | "VERIFIED" for 16 of 18 classes | Steps for 0 of 18 |
| Uncertain result | Warning, then steps for the disease in 16 of 18 classes | No steps |
| Disputed rosette label | Approved text | Held back |
| Trace to the source | Title and address | Claim, source and area for each step |

We ran both engines with the same 18 classes. The backend used the texts of its seed file, without a database.

**Our recommendation: one authoritative engine, the one in the AI service.** It has the stricter approval rule and the trace. The backend keeps
its "ask an expert" text, its severity and its display. Until an expert approves something, farmers then see less advice.

**We removed and replaced nothing. The project lead and both members must decide this together.** The other options are in the
[Phase 5 handoff](../../agricultural-intelligence/phase-5-recommendation-engine/08_MEMBER_2_INTEGRATION_HANDOFF.md#one-decision-to-make-together).

## 6. Independent of the hardware

The contract knows a device only as a free name. No code of the AI service names a board, a sensor maker or a message system; a test checks this.

| Case | How it works |
| --- | --- |
| Real sensor, simulator, values by hand | `data_origin`: `SENSOR`, `SIMULATED`, `MANUAL`. Same path, same checks |
| Another maker | Other `sensor_model`. The same reading gives the same result (tested) |
| Device replaced | New `device_id`. The history belongs to farm and field, so keep `farm_id` and `field_id` |
| Several places | One message for each device, with `field_id` |
| Other unit | Convert it in your adapter, only if it is exact. The service refuses it otherwise |

Nothing was built for hardware, firmware or message transport.

## 7. Ready when

1. No page shows a name, "Healthy" or steps for a held-back result.
2. If advice, readings or risk fail, the saved prediction stays visible.
3. A call from outside the backend cannot reach the AI service.
4. Your tests use the examples of section 2, and our test with your real client still passes.
5. V1 is still the default, and V2 is still off.

## 8. Earlier handoffs

They still count: [V1 risk](../../ai-reliability/v1-risk-containment/07_MEMBER2_INTEGRATION_HANDOFF.md) (texts for each status),
[Phase 5](../../agricultural-intelligence/phase-5-recommendation-engine/08_MEMBER_2_INTEGRATION_HANDOFF.md),
[Phase 6](../../agricultural-intelligence/phase-6-environmental-intelligence/08_MEMBER_2_INTEGRATION_HANDOFF.md),
[Phase 7](../../agricultural-intelligence/phase-7-disease-risk-scoring/08_MEMBER_2_INTEGRATION_HANDOFF.md),
[Phase 8](../../mlops/phase-8-training-pipeline/12_MEMBER_2_INTEGRATION_HANDOFF.md) and
[Phase 9](../../agricultural-validation/phase-9-gujarat-field-validation/12_MEMBER_2_INTEGRATION_HANDOFF.md) (login for experts).

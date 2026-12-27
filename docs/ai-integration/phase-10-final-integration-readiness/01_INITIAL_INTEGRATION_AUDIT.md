# Phase 10 — Initial integration audit

For: the project lead, Member 1 and Member 2. Date: 27 December 2026. Code: commit `c7e66c8` on `phase-2-field-validation`, plus uncommitted work.

**The AI service is ready to be connected. The application uses one of its four parts today, the prediction, and leaves out the most important
safety fields of that answer. Advice, sensor readings and disease risk are not connected.**

We read the files of Member 2 and changed none of them.

## 1. The three most important findings

| # | Finding | Effect |
| --- | --- | --- |
| 1 | **Two engines give advice, and they disagree.** For a confident result, the backend's own engine calls its advice "VERIFIED" for 16 of 18 classes. The AI service gives none, because no expert has approved anything | Farmers read "Verified Source" on text that no named expert has approved |
| 2 | **The app shows a disease name even if the AI service holds it back.** The backend does not read `prediction_status` or `displayable_class` | A blurred photo or an unverified label still appears as "Disease Detected" |
| 3 | **The AI service checks no key.** The backend can send one, but nothing reads it | Whoever can reach the port can use the service |

## 2. How the parts are connected

| Connection | State |
| --- | --- |
| App → backend, `POST /api/v1/uploads`, then `POST /api/v1/predictions` | Works. This path belongs to the backend |
| Backend → AI service, `POST /predict/cotton` or `/predict/groundnut` | Works |
| Backend → AI service, `POST /v2/predict/{crop}` | Built, off on both sides |
| Backend → `POST /v1/recommendations` | **Not connected.** The backend uses its own engine and its own table |
| Backend → `POST /v1/environmental-assessments`, `POST /v1/disease-risk-assessments` | **Not connected.** No sensor route exists. The lines in `routes/index.ts` are comments |
| Backend → `GET /v1/knowledge` | Not connected. The backend has its own disease table |
| App → AI service | None, as it should be |

**The AI service has no path `/api/v1/predictions`.** The task text names it, but it is the backend's address for the app. We added no second address.

## 3. AI service (Member 1)

| Topic | State |
| --- | --- |
| Start | Loads two V1 models once and compares their checksums and five settings with the approved list. A wrong file switches off only that crop |
| Settings | Environment variables only. A wrong time limit stops the start |
| Health | `/health` always answers `200`. `/ready` answers `503` if a model is missing. **`/ready` does not look at the knowledge base** |
| Prediction | One photo at a time. Limit 12 seconds |
| Advice, readings, risk | Each has its own path. None runs a model or changes a prediction |
| Errors | One format with a fixed `error_code`. 21 codes |
| Logs, metrics | A request ID on every line. No photo, file name, user, farm or device |
| Packages | All versions fixed in `requirements.txt` |
| Container | **No Dockerfile**, and not in `docker-compose.yml` |
| Left over | `app/routes/prediction.py` and `app/services/inference.py` are empty and unused |

## 4. Backend (Member 2, read only)

Severity is our view of the possible harm to a farmer or to the data.

| ID | Finding | Place | Severity |
| --- | --- | --- | --- |
| B1 | Saves and returns `predicted_class` as the disease, whatever `prediction_status` says | `fastapi-ai.client.ts`, `prediction.service.ts` | **High** |
| B2 | Own advice engine with own approval word. "Verified by" is a website name, not a person. It also covers the disputed rosette label, the combined leaf spot class and the nutrient class | `recommendation-engine.service.ts`, `knowledge-seed.ts` | **High** |
| B3 | An uncertain result still carries the steps for that disease in 16 of 18 classes, after a warning | `buildEvidenceBackedRecommendations` | **High** |
| B4 | `POST /api/v1/intelligence/assess` takes disease and confidence from the caller and answers with "VERIFIED" advice. No photo or prediction is needed. `GET /api/v1/intelligence/diseases/...` counts as fully certain | `intelligence.controller.ts` | **High** |
| B5 | Compose uses made-up predictions by default, also with `NODE_ENV=production` | `docker-compose.yml` | **High** |
| B6 | Compose waits 10 seconds, the AI service up to 12. The backend can give up while the AI service is still working. The backend's own default of 15 is right | `docker-compose.yml` | Medium |
| B7 | Does not check that the answer is for the crop it asked about | `predictDisease` | Medium |
| B8 | A failed or rejected photo leaves no record. The status `FAILED` is never used | `createDiseasePrediction` | Medium |
| B9 | The same photo can be sent again and again, and each time gives a new prediction. The photo can belong to only one prediction, so by the database design **the older one loses its photo**. Read from the code, not tried with a database | `CropImage.predictionId`, `createPrediction` | Medium |
| B10 | `model_version` is written as "1.0.0" and not taken from the answer | `fastapi-ai.client.ts` | Medium |
| B11 | "AI status" asks `/health`, which is `200` even without a model | `checkHealth` | Medium |
| B12 | The request ID is not passed on. The two sides also allow different characters and lengths | `request-id.middleware.ts` | Low |
| B13 | Only the first of up to five photos is analysed | `createDiseasePrediction` | Low |
| B14 | The V1 path has no pause after repeated failures; the V2 path has one | `predictDisease` | Low |
| B15 | The page `backend/docs/ai-integration-contract.md` describes an answer and a general `/predict` path that the AI service never had | That page | Low |

What works well: login on every route, owner checks for farm, crop and photo, file type checked by content, safe error texts, clear mapping of
AI errors, no repeated call after an error, and severity that never comes from confidence.

**Which side is authoritative?** That is open for advice ([decision 1](08_OPEN_BLOCKERS_AND_PROJECT_LEAD_DECISIONS.md#1-decisions)). For predictions there is no
overlap. For severity only the backend has a calculation, with point values that name no source.

## 5. App (Member 2, read only)

| Question | Answer |
| --- | --- |
| Which AI functions are visible? | Prediction, history, summary, and the backend's own advice |
| Is uncertainty shown? | Partly. There is a warning for low confidence, but name, "Disease Detected" or a green "Healthy" stay visible |
| Are all warnings shown? | **No.** `advisory_message`, `quality_warnings` and "crop not checked" are never shown |
| Is advice apart from the prediction? | It is under a heading of its own, in the same card |
| Are risk levels shown wrongly? | No risk is shown. **But the start page shows a missing severity as a red "NONE"**, and "NONE" means "healthy" elsewhere (`DashboardPage.jsx:191`). The other pages say "Unavailable" |
| Can sensor data be mistaken for a diagnosis? | No sensor data is shown yet |
| Are made-up predictions marked? | Only by the small text "Source: MOCK" |

## 6. Database (Member 2, read only)

| Information | Can it be stored today? |
| --- | --- |
| Prediction ID | Own ID yes. The ID of the AI service only inside `rawResponse` |
| Crop | Link to the crop record. The crop that the farmer chose only inside `rawResponse` |
| Prediction status | `status` says only whether the job is finished. The AI status only inside `rawResponse` |
| Disease class | As display text, such as "Cotton - Bacterial Blight" |
| Confidence | Yes |
| Alternatives, warnings, expert review | Only inside `rawResponse` |
| Model version | Column exists, but holds a fixed value (B10) |
| Advice | Single steps only. No status, reason, engine version or knowledge base version |
| Assessment of sensor data, disease risk | **No** |
| Sensor readings | Value and time only |
| Origin of the data | **No.** Only "MOCK" or "FASTAPI" for predictions |
| State and district of the farm | **No.** Free text and coordinates |
| Who did what, and when | **No** |

`rawResponse` keeps the whole AI answer, so nothing is lost today. It cannot be searched or checked well. Proposed fields:
[handoff, section 4](07_MEMBER_2_INTEGRATION_HANDOFF.md#4-proposed-database-fields).

## 7. Which roadmap counts?

**The "Member 1 Final Master Development Roadmap" was not found**, neither in the repository nor in the personal folders of this computer. No other
roadmap has a "Phase 10" for the AI interface. The files that exist use different numbers for the same words:

| Roadmap | Date, author | Its phases | Next task for Member 1 |
| --- | --- | --- | --- |
| `README.md`, section Roadmap | 14 December, both members | 1 to 7. Phase 7 is the field pilot | – |
| `docs/ai-audit/12_FINAL_IMPLEMENTATION_ROADMAP.md` | 21 December, Member 1 | 1 to 8. Phase 8 is the field pilot | Field photos (its phase 2) |
| `backend/docs/development-roadmap.md` | 25 December, Member 2 | 1.1 to 1.12, and 2 | None, it is for Member 2 |
| `docs/FINAL_SOFTWARE_REMAINING_ROADMAP.md`, with the status audit and the team dashboard | 26 December, not committed, no author named | 0 to 7, and task numbers | MED-1, field photos |

- No file says which one is binding, and none carries an approval by the project lead.
- One dataset report has a chapter called "Phase 10". It is about datasets, not about this work.
- The task text of 27 December names Phase 10 "Final AI API Integration Readiness". The Phase 9 report names field photos (P2-13, MED-1) as the next task.
- These two do not exclude each other. Field photos are blocked by permissions, and this audit needs none.

We did this audit as asked, replaced no roadmap and collected no photo. **The binding roadmap is an open decision of the project lead.**

## 8. Start state

| Item | Value |
| --- | --- |
| Changed files, untracked files, staged files | 20, 402, 0 |
| Checksums taken before the work | 973 files |

The comparison at the end is in [the test report](06_FINAL_INTEGRATION_TEST_REPORT.md#6-protection-of-models-and-files).

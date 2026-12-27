# Integration — Database and interface

For: Member 2 (owner of the database) and the project lead. Date: 27 December 2026.

**The interface fits: a real answer passes through the backend and is stored completely. Some important values have no field of their own in the database. All
proposed changes are additions. We tried them on a temporary database and took them back without changing an old row. Nothing was added to the
project.**

## 1. At a glance

| Item | Answer |
| --- | --- |
| Findings | Interface works. Database fields are missing. One photo can belong to only one prediction |
| Evidence | [Results](e2e/results_today.json), topic "database" |
| Owner | Member 2. Member 1 may not change the Prisma schema |
| Required action | Member 2 checks the proposal and writes the migration with Prisma |
| Implementation status | Proposal only |
| Test evidence | Four checks on a temporary PostgreSQL 16, all passed |
| Remaining blockers | Decisions 4, 5 and 6. Written agreement to the interface (13) |
| Approval status | None received |

## 2. Interface

The interface is described in the [Phase 10 contract](../ai-integration/phase-10-final-integration-readiness/02_FINAL_AI_API_CONTRACT.md). This task did not change it.

| Call | Backend today | Fits |
| --- | --- | --- |
| `POST /predict/{crop}` | Calls it | Yes. The backend ignores `prediction_status` |
| `POST /v1/recommendations` | Does not call it | Yes, with values from the stored prediction |
| `POST /v1/environmental-assessments` | Does not call it | Yes, with a made-up message |
| `POST /v1/disease-risk-assessments` | Does not call it | Yes, with a made-up message. The risk is always `NOT_AVAILABLE` |
| `POST /v2/predict/{crop}` | Off | Not part of this work |

Three errors in the use of the interface, all for Member 2:

| # | Error | Change |
| --- | --- | --- |
| 1 | An answer for the wrong crop is stored | Compare `crop` with the crop that was asked for. In the patch |
| 2 | The model version is always written as "1.0.0" | Take `model_version` from the answer. In the patch |
| 3 | The request ID stops at the backend | Send `X-Request-ID` with each call. Not in the patch |

## 3. Fields

| Value | Stored today | Proposal |
| --- | --- | --- |
| Prediction ID of the AI service, crop that was asked for | Only inside the full answer | `ai_prediction_id`, `requested_crop` |
| Status, raw class, displayable class | Only inside the full answer | `ai_status`, `predicted_class`, `displayable_class` |
| Alternatives, reasons, photo warnings, expert needed | Only inside the full answer | `alternatives`, `decision_reasons`, `quality_warnings`, `requires_expert_review` |
| Model version | Yes, but a fixed text | Fill it from the answer |
| Photo of a prediction | One prediction for each photo | New table `prediction_images` |
| Advice | No | New table `advice_answers` |
| Checked readings and risk | No | New table `field_assessments`, with origin |
| Sensor reading | Value and time | Measured and received time, unit, origin, calibration, error. The value may be empty |
| State and district | No | `farms.state`, `farms.district`. Waits for decision 6 |
| Who opened what | No | New table `access_log` |
| Soil temperature, leaf wetness | No | Not included. PostgreSQL cannot remove a new type again, so decide it separately |

Prediction and advice stay in separate tables. If advice fails, the prediction stays.

Text of the proposal: [additions](proposals/proposed_schema_additions.sql), [way back](proposals/proposed_schema_rollback.sql).

## 4. What we tried

The test program creates its own database server in a temporary folder, runs the real migrations and the seed, and deletes everything at the end. **Your
own database was not used.**

| Check | Result |
| --- | --- |
| Additions change no old row | Passed. The same number of rows in four tables |
| Backend works with the added fields | Passed. A new prediction is stored |
| Real answers for advice, readings and risk fit | Passed |
| Everything can be taken back | Passed |

Not tried: a large database, and the time that the change needs there.

## 5. Order for Member 2

1. Agree to the interface, or name what must change.
2. Copy the prediction fields and `prediction_images` into `schema.prisma`. Let Prisma create the migration.
3. Try it on a copy of the development database. Make a backup before the real one.
4. Fill the new fields for new predictions. Old rows stay empty, and an empty status means "held back".
5. Add the tables for advice after decision 1, and those for readings after decision 5.

**The way back deletes everything that was stored in the new fields.** It also stops if a reading without a value exists.

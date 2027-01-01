# Approved integration: what was applied and what was checked

For: Member 2 and the project lead. Date: 27 December 2026.

**The four approved patches are in the working folder of branch `phase-2-field-validation`. All test suites pass there: 2,394 passed, 2 skipped, 0 failed. The advisory
chain passed 35 of 35 checks. The general run with the real app passed 68 of 78 checks. The 10 open points are listed in section 7.**

**Nothing is committed, pushed, merged or deployed. The advisory is off by default. Even switched on, it gives a farmer no step, because no expert has approved one.**

Member 1 reported the approval of Member 2 for these backend and frontend changes. This report replaces the status "not applied" in documents 20 to 23. Those documents stay as they were.

## 1. Patches

| Order | Patch | Files | Conflicts | Checked after it |
| --- | --- | --- | --- | --- |
| A | [Prediction safety, revision 3](../integration-resolution/proposals/member2-prediction-safety-rev3.patch) | 19 | None | With B: backend 155, frontend 23, types and lint clean |
| B | [Contract tests after revision 3](../integration-resolution/proposals/member1-contract-tests-after-rev3.patch) | 2 | None | 14 contract tests with the real models |
| C | [Crop choice check](../integration-resolution/proposals/member2-crop-choice-check.patch) | 5 | None | Backend 156, frontend 25, types and lint clean |
| D | [Advisory connection](proposals/member2-advisory-connection.patch) | 9 | None | Backend 179, types, build settings and lint clean |

Before D, these were confirmed: the acceptance rule of A is present, the contract files exist, and the AI service offers the advisory address with contract 2.0.

**One change is not in the four patches.** The full run found a test that still expected the old, weaker behaviour: a poor photo keeps its name and loses only its severity.
`ai-service/tests/test_poor_photo_and_crop_transparency.py` belongs to Member 1. It now expects no name, no verdict and no severity for a poor photo. This is stricter than before.

## 2. Files and reasons

| Files | Why |
| --- | --- |
| `backend/src/integrations/ai/prediction-decision.ts` (new) | One place decides if a result may be shown |
| `backend/src/integrations/ai/fastapi-ai.client.ts`, `ai.types.ts` | No name for a result that is not accepted. An answer for another crop is an error. The real model version is stored |
| `backend/src/controllers/prediction.controller.ts`, `repositories/prediction.repository.ts` | Older stored results, search and numbers follow the same rule |
| `backend/src/services/agricultural-intelligence.service.ts` | Texts that no expert approved are not used and not called verified |
| `backend/src/services/prediction.service.ts` | Refuses a crop choice that contradicts the chosen field record |
| `backend/src/controllers/advisory.controller.ts`, `services/advisory.service.ts`, `integrations/advisory/` (new), `routes/prediction.routes.ts` | The signed advisory call |
| `backend/src/config/env.ts`, `config/logger.ts`, `backend/.env.example` | Two switches, both off. The key and the signature stay out of the log |
| `frontend/src/pages/DashboardPage.jsx`, `DiagnosePage.jsx`, `HistoryPage.jsx`, `frontend/src/services/predictionDisplay.js`, `cropChoice.js` (last two new) | Same wording on all pages. Message for a contradicting crop choice |
| 6 changed or new test files in `backend/tests` plus `setup.ts`, 2 new in `frontend/tests`, 3 changed in `ai-service/tests` | Tests for the new rules |

## 3. What a farmer sees

| Result | Shown | Name, percentage, severity, advice |
| --- | --- | --- |
| Accepted | "Possible: Cotton - Bacterial Blight" and the note that the crop was not checked | Name and percentage. Severity unavailable. General advice to ask an expert, no treatment |
| Uncertain (low confidence, or two classes close together) | "No reliable result", "Uncertain" | None |
| Review required (for example a blurred photo) | "No reliable result", "Needs expert review", and what to do | None |
| Unknown (only the optional V2) | "Not recognised" | None |
| Status missing or contradicting | "Result held back" | None |
| Stored row with status failed | "Check failed" | None |
| Failed inference, or an answer that cannot be read | Error message. Nothing is stored | None |
| Crop choice contradicts the field record | Refused with a message before the model runs | None |

The complete AI answer stays in the database for checks. It does not leave the backend for a held-back result.

**The crop choice check does not look at the photo.** It compares two entries of the farmer. V1 still named a disease for 126 of 240 photos of the wrong crop
([document 21](21_V1_WRONG_CROP_VALIDATION_REPORT.md)). Names such as "Kapas" or "Bt cotton" in a field record are not compared.

## 4. Security of the advisory

"Chain" is a run with the real app, backend, PostgreSQL, V1 and advisory. "Test" is an automated test.

| Situation | Result | Shown by |
| --- | --- | --- |
| Signature missing, wrong, or older than 5 minutes | 401 | Chain and test |
| Request changed after signing | 401 | Chain and test |
| Same request a second time | 409 | Chain and test |
| Repeat by the backend after 409 | One more try with a new one-time value. No further tries | Chain and test |
| Prediction of another farmer, also as agronomist or administrator | 403, nothing sent | Chain and test |
| Farm of another farmer | 403, nothing sent | Chain and test |
| Unknown prediction, invalid ID | 404, 400 | Chain and test |
| Prediction older than 14 days | No advice, reason `PREDICTION_TOO_OLD` | Test |
| Advisory switched off | 404, nothing sent | Chain and test |
| Drafts that wait for an expert | 3 drafts came from the advisory, 0 were passed on | Chain and test |
| Uncertain, unknown, held-back or unfinished prediction | Nobody is asked for advice | Test. Chain with a blurred photo |
| Advisory slow, absent, or with a made-up answer | 504, 503, 502. No advice | Chain and test |
| More than 6 calls a minute | 429 | Chain and test |
| Key, signature or farm data in a log or in the built app | Not found | Chain and test |

## 5. Agricultural safety

| Rule | Result |
| --- | --- |
| Steps only for an accepted prediction | Passed |
| Each step is word for word a sourced claim. Sources keep their kind and verification status | Passed |
| Weather is context. It changes no step and proves no disease | Passed |
| Fertiliser step only with a soil test. Each soil value says where it comes from | Passed |
| Another state gets no Gujarat advice. No district claim is made | Passed |
| No product and no dose, also not when asked for | Passed |
| No automatic purchase or treatment | No such function exists |

These are software checks. **They do not show that the advice is right.** An agriculture expert has approved 0 of 23 steps.

## 6. Tests

| Suite | Passed | Failed | Skipped |
| --- | --- | --- | --- |
| AI service, with advisory, contract and security tests | 1,237 | 0 | 2 (no right to create links on this computer, no CUDA) |
| Knowledge base and field validation | 557 | 0 | 0 |
| ML pipeline, V3 and experiments, part 1 | 226 | 0 | 0 |
| ML experiments, part 2 | 170 | 0 | 0 |
| Backend, with 23 advisory tests | 179 | 0 | 0 |
| Frontend | 25 | 0 | 0 |
| **Total** (before: 2,324 passed, 2 skipped) | **2,394** | **0** | **2** |

The backend had 186 tests in the earlier copy. The 7 missing ones belong to the patch for trace, photo privacy and access log, which is not among the approved ones.

Types, lint of `src`, `tests` and `prisma`, frontend lint and the build of the app are clean. `npx eslint .` in `backend` also reads a local folder `.agents` that Git ignores, and reports 560 errors there. No project file is affected.

The first full run of the AI service had 3 failures:

| Failure | Kind | What was done |
| --- | --- | --- |
| Poor photo test expected the old behaviour | 1, caused by patch A | Test made stricter, see section 1 |
| Two time-outs of the model | 3, environment. Another test run used the computer at the same time | Same tests passed without that load. No code changed |

Commands, from the folder of each part:

```
ai-service:  venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests
ml:          ../ai-service/venv/Scripts/python.exe -m pytest knowledge_base/validation field_validation/tests
ml:          .venv/Scripts/python.exe -m pytest pipeline/tests v3_candidate/tests experiments/e7_missing_diseases experiments/e8_advanced_analysis
ml:          .venv/Scripts/python.exe -m pytest experiments/e6_field_collection experiments/e5b1 experiments/e5b2
backend:     npx vitest run --maxWorkers=1
backend:     npx tsc --noEmit --incremental false
backend:     npx eslint src tests prisma
frontend:    node --test tests/*.test.js
frontend:    npx eslint .
ai-service:  venv/Scripts/python.exe tests/e2e/run_advisory_e2e.py --backend ../backend --frontend ../frontend --out <file>
ai-service:  venv/Scripts/python.exe tests/e2e/run_e2e.py --out <file>
```

The suites of the AI service and ML were started in parts, some at the same time. Every test ran.

## 7. Runs with the real app

Both runs used made-up users and a temporary database.

[Advisory chain](e2e/applied_advisory_chain_results.json): **35 of 35**. [General run](e2e/applied_general_results.json): **68 of 78**. The 10 open points:

| Open points | Kind | What is needed |
| --- | --- | --- |
| 3: AI service answers without a key, with a wrong key, with an empty key | 2, known | Approval of `member1-service-key.patch` |
| 1: Same photo sent twice, the older prediction loses its photo | 2, known | Database decision |
| 1: An agronomist can open the records of every farmer | 2, known | Decision of the project lead |
| 2: Request ID does not reach the AI service, so one request cannot be found in both logs | 4, missing | Trace patch, or the branch of Member 2 |
| 2: Opened and refused records are not logged | 4, missing | Trace patch |
| 1: A photo from the backend still holds place and camera name | 4, missing | Trace patch |

The last 5 points are solved by `member2-trace-photo-privacy-access-log.patch`. It was not among the approved patches, so it was not applied.

## 8. Database

**No migration and no change in `backend/prisma`.** Predictions stored earlier stay as they are.

| Missing in the database | Effect today |
| --- | --- |
| State and district of the farm | Named as missing. No local advice, no weather |
| Crop stage | Named as missing |
| Soil test values with unit, source and date | No soil step |
| Consent to use the place for weather | No weather is looked up |

Already present: soil type, planting date, language of the user. No missing value is guessed. New fields need a migration, and that needs the approval of the project lead. Proposed: `state` and `district` for the farm,
`cropStage` for the crop, an own table for soil tests, and a consent with date.

## 9. Protected parts

| Part | Result |
| --- | --- |
| 52 model and settings files of V1 and V2 | Same checksums as before |
| Defaults | V1 with version 1.0.0. V2 off. V3 not used |
| Earlier uncommitted work | Compared by checksum: of 1,182 files, only the 20 changed files of the patches and the one test of section 1 differ |
| Training, downloads, hardware | None |
| Branch and commit | `phase-2-field-validation`, `8a02fed`, nothing staged |

## 10. Handoff to Member 2

**1. Merge with your two new branches.** `feat/ai-iot-foundation` (`b6d7100`) contains `feat/stabilization-security-storage` and changes the same backend files. It does not contain the safety rules.
A trial merge in a separate copy gave 4 conflicts:

| File | How to solve it |
| --- | --- |
| `backend/.env.example` | Keep both blocks |
| `backend/src/config/logger.ts` | Keep both lists of hidden fields |
| `backend/src/integrations/ai/fastapi-ai.client.ts` | Take your error handling. Keep the crop check, the empty name and the model version of patch A |
| `backend/src/repositories/prediction.repository.ts` | Keep the rule for shown results and your search by idempotency key |

- After this, 197 of 198 backend tests passed. The last one, in `tests/unit/ai-reliability-hardening.test.ts`, uses an AI answer without a status. The rule holds such an answer back. With `prediction_status: "ACCEPTED"` and `displayable_class: "healthy"` in its test answer, all 198 passed.
- Please do not solve this by loosening the rule. The real AI service sends a status with every V1 answer, and the class to show when it is accepted.
- In the merged code, a repeated request with the same idempotency key also passes through the rule.
- Not checked: types and real runs of the merged code. They need the database client of your two migrations. The migrations need the approval of the project lead.

**2. Review the changed files** in section 2.

**3. Settings.** Leave all as they are for normal use:

| Setting | Where | Value |
| --- | --- | --- |
| `ENABLE_BACKEND_DISEASE_ADVICE` | Backend | `false` until an expert has approved the texts |
| `AGENTIC_ADVISORY_ENABLED` | Backend and AI service | `false` |
| `AGENTIC_ADVISORY_SHARED_KEY` | Backend and AI service | Only for an internal test: the same new secret of at least 32 characters in both. Never in Git and never in the frontend |

**4. Still to do on your side**

- Decide on the trace patch, or carry its photo privacy and access log into your branch. In the reviewed code, your audit log records logins and changes, but not who opened a record.
- Decide with the project lead on agronomist access, the same photo sent twice, and the missing fields of section 8.
- No page of the app calls the advisory yet. Build one only after the expert approval.
- Before more than one server process runs, the one-time values and call limits need shared storage. Between two servers, use https.

## 11. Open gates

| Kind | Open |
| --- | --- |
| Code | Merge with the branches of Member 2. Service key. Trace, photo privacy and access log. V1 cannot recognise a wrong crop |
| Decision | Project lead: enabling the call, agronomist access, migrations, [other decisions](19_PROJECT_LEAD_DECISIONS_REQUIRED.md) |
| Expert | 0 of 23 steps approved. Gujarati texts not reviewed |
| Data | State, district, crop stage, soil tests, consent. No field test |
| Outside services | The free weather service is for non-commercial use only. Limits and licences are in [document 14](14_EXTERNAL_PROVIDER_READINESS.md) |

**Expert approval and release to farmers are two separate gates. This work opens neither of them.**

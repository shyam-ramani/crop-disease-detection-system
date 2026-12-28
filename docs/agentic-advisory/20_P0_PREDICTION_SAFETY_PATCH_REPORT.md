# Uncertain results shown as a disease: the patch

For: Member 2 (owner of the files) and the project lead. Date: 27 December 2026.

**Not fixed in the project yet. The app still shows uncertain results as a disease. An improved patch is ready and tested in a separate copy. It waits for the
approval of Member 2, who owns `backend/` and `frontend/`.**

## 1. Why the patch was not applied

| Checked | Found |
| --- | --- |
| [CODEOWNERS](../../.github/CODEOWNERS) | `backend/` and `frontend/` belong to Member 2 |
| Task text | "Do not assume authorization from this prompt alone" |
| Project documents | No approval of Member 2 is written down |

No file in `backend/` or `frontend/` was changed.

## 2. What to use now

**Use [member2-prediction-safety-rev3.patch](../integration-resolution/proposals/member2-prediction-safety-rev3.patch).** It contains all of revision 2. Do not apply
revision 2 as well. This replaces step 0 of the [checklist](16_MEMBER2_FINAL_INTEGRATION_CHECKLIST.md) and part 4 of the [status audit](12_PREDICTION_STATUS_SAFETY_AUDIT.md).

| New in revision 3 | Why |
| --- | --- |
| Each state has its own label in the app | Revision 2 wrote "Result held back" for all of them |
| V2 stores the real model version, for example `cotton_e3a` | Before, always the fixed text `2.0.0` |
| A row with `PENDING` or `FAILED` never shows a stored name | Revision 2 looked only at the AI answer |
| A missing or unknown status is passed on as `null` | Revision 2 turned it into `UNKNOWN`, which means "not recognised" |

## 3. What the app shows

No new status value was invented. These are the values that exist.

| Real value | Title | Label | Name, percentage, severity, advice |
| --- | --- | --- | --- |
| `ACCEPTED` | "Possible: ..." | "Possible Disease" or "Healthy" | Name and percentage, with the note that the crop was not checked. No approved advice |
| `LOW_CONFIDENCE`, `AMBIGUOUS` | "No reliable result" | "Uncertain" | None |
| `REVIEW_REQUIRED` | "No reliable result" | "Needs expert review" | None |
| `UNKNOWN` (V2 only) | "No reliable result" | "Not recognised" | None |
| Status missing, unknown, or `ACCEPTED` that contradicts itself | "No reliable result" | "Result held back" | None |
| Database `FAILED` | "Check failed" | "Failed" | None |
| Database `PENDING` | "Not finished" | "In progress" | None |
| V2 photo rejected, AI service off or slow | Error message, nothing stored | | None |

The text below the title comes from the AI service. It asks for a sharp new photo or an expert. If there is no text, a fixed one is used.

**The complete AI answer stays in the database for checks.** Only the answer to the app is reduced. This also covers rows that were stored earlier, so no
database change is needed.

## 4. Files

| Part | Files |
| --- | --- |
| Backend rule | `integrations/ai/prediction-decision.ts` (new) |
| Backend, changed | `fastapi-ai.client.ts`, `ai.types.ts`, `prediction.service.ts`, `prediction.controller.ts`, `prediction.repository.ts`, `agricultural-intelligence.service.ts`, `env.ts`, `.env.example` |
| App rule | `services/predictionDisplay.js` (new) |
| App, changed | `DiagnosePage.jsx`, `HistoryPage.jsx`, `DashboardPage.jsx` |
| Tests | 2 new files, 4 changed |

It assumes that the AI service sends `prediction_status`, `displayable_class` and `low_confidence`. The present service does. An older service would be held back.

The patch also turns off the backend's own disease advice (`ENABLE_BACKEND_DISEASE_ADVICE=false`), because no expert has approved those texts.

**One existing test was changed:** it expected the fixed version `2.0.0` for V2. It now expects the version that the AI service sent.

## 5. How to apply it

```bash
git switch -c fix/prediction-safety
git apply --check docs/integration-resolution/proposals/member2-prediction-safety-rev3.patch
git apply docs/integration-resolution/proposals/member2-prediction-safety-rev3.patch
git apply docs/integration-resolution/proposals/member1-contract-tests-after-rev3.patch
cd backend && npm run typecheck && npm run lint && npm test
cd ../frontend && npm run lint && npm test && npm run build
```

The second patch belongs to Member 1. Some tests of the AI service describe today's faulty backend on purpose, and three of them fail as soon as the fault is
gone. The patch corrects them. Member 1 has to agree to it.

| Order | Patch | Needed? |
| --- | --- | --- |
| 1 | `member2-prediction-safety-rev3` | **Yes, urgent** |
| 2 | `member1-contract-tests-after-rev3` | Together with 1 |
| 3 | `member2-crop-choice-check` | Recommended, see [wrong crop](21_V1_WRONG_CROP_VALIDATION_REPORT.md) |
| 4 | [member2-advisory-connection](proposals/member2-advisory-connection.patch) | Only after decision 9, see [connection](22_MEMBER2_INTEGRATION_EXECUTION_REPORT.md) |
| 5, 6 | `member2-trace-photo-privacy-access-log`, `member1-service-key` | From earlier work, unchanged |

All six were applied in this order without a conflict. Patch 1 was also checked against the real files, without writing: it fits.

## 6. Test results, in the copy

| Check | Result |
| --- | --- |
| Backend with revision 3 only | 155 passed |
| App with revision 3 only | 23 passed |
| Backend and app with patches 1 and 3 to 5 | 186 and 25 passed. Lint and app build without errors |
| Contract tests against the changed backend, with real V1 and V2 weights | 14 passed |
| Whole way with real app, backend, PostgreSQL and V1 | 73 of 78. The 5 gaps are older and not part of this patch, see [tests](23_REGRESSION_TEST_REPORT.md) |

## 7. Answer of Member 2

| Question | Answer | Date |
| --- | --- | --- |
| May revision 3 be applied? By whom? | | |
| May patch 3 be applied? | | |

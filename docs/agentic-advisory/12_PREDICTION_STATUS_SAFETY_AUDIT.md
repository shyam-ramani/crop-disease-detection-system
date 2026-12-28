# Prediction status: is an uncertain result shown as a disease?

For: Member 2 (owner of the fix) and the project lead. Date: 27 December 2026.

**Yes. Today the backend stores every V1 answer as a finished diagnosis and the app shows it as one, even when the AI service says the photo is uncertain. A
fix is ready in one file, still fits the present code, and waits for Member 2.**

## 1. The values that really exist

The task named eight words. Some of them are not values in this project. No new value was invented.

| Word in the task | Real value | Where |
| --- | --- | --- |
| ACCEPTED | `prediction_status: ACCEPTED` | AI service |
| UNCERTAIN | `LOW_CONFIDENCE` or `AMBIGUOUS` | AI service |
| REVIEW_REQUIRED | `REVIEW_REQUIRED` | AI service |
| UNKNOWN | `UNKNOWN` | AI service, V2 only |
| REJECTED | `gate_status`: `REJECTED_QUALITY`, `REJECTED_LOW_GATE_MARGIN`, `REJECTED_NON_PLANT`, `REJECTED_UNSUPPORTED_CROP`, `REJECTED_OOD` | AI service, V2 only |
| FAILED | `gate_status: INTERNAL_ERROR`, or an error answer | AI service |
| | `Prediction.status: FAILED` | Database. The backend never writes it |
| HELD_BACK | No value. Our word for everything that is not `ACCEPTED` | |
| INVALID | No value. A broken photo gets an error and is not stored | |

The database value `COMPLETED` only means that the AI service answered. **It says nothing about certainty.**

## 2. What happens today

V1 is the default.

| AI answer | Backend | App shows | Safe? |
| --- | --- | --- | --- |
| `ACCEPTED` | Stores name, confidence, `COMPLETED` | Name, "Disease Detected", percentage | Yes, as a possible match |
| `LOW_CONFIDENCE` | **The same** | **The same**, plus a warning | **No** |
| `AMBIGUOUS` | **The same** | **The same**, plus a warning | **No** |
| `REVIEW_REQUIRED` | **The same** | **The same**, plus a warning | **No** |
| V2 rejected | Error 422, nothing stored | Error | Yes |
| V2 internal error, V1 error, time limit | Error, nothing stored | Error | Yes |

Uncertain results also get the backend's own advice texts, marked `isVerified: true`. No expert has approved them.

| Place | Lines |
| --- | --- |
| Name always built | [fastapi-ai.client.ts](../../backend/src/integrations/ai/fastapi-ai.client.ts), 254 and 402 |
| Advice marked as verified | the same file, 52 to 87 |
| Always `COMPLETED` | [prediction.service.ts](../../backend/src/services/prediction.service.ts), 147 |
| Name and percentage shown | [DiagnosePage.jsx](../../frontend/src/pages/DiagnosePage.jsx), 536 and 561. [HistoryPage.jsx](../../frontend/src/pages/HistoryPage.jsx), 286, 311, 376, 415. [DashboardPage.jsx](../../frontend/src/pages/DashboardPage.jsx), 183 and 195 |

No file in `backend/src` or `frontend/src` reads `prediction_status`. The backend also writes the model version itself (lines 259 and 407) instead of taking it
from the AI answer.

## 3. What the advisory does

| Value | Steps | Disease name | Message |
| --- | --- | --- | --- |
| `ACCEPTED`, confidence 0.70 or more, not older than 14 days | Drafts for the expert | Yes, not as a diagnosis | Draft |
| `LOW_CONFIDENCE`, `AMBIGUOUS`, `REVIEW_REQUIRED` | None | None | Result is uncertain. New photo or expert |
| `UNKNOWN`, any `REJECTED_...`, `INTERNAL_ERROR` | None | None | Photo could not be used |
| Missing status, withdrawn, made up, no model version, no farm, too old | None | None | No advice |

Tests cover every value in this table. One rule decides: anything but `ACCEPTED` stops.

## 4. What Member 2 needs to do

1. Read the [report of the fix](../integration-resolution/13_HELD_BACK_PREDICTION_FIX_REPORT.md).
2. Apply it. Checked again today: it fits commit `8a02fed`.

```bash
git switch -c fix/held-back-results
git apply --check docs/integration-resolution/proposals/member2-held-back-results-rev2.patch
git apply docs/integration-resolution/proposals/member2-held-back-results-rev2.patch
cd backend && npm test
cd ../frontend && npm test
```

3. Do not use the older `member2-held-back-results.patch`.

| Rule in the patch | Effect |
| --- | --- |
| A name appears only if `prediction_status` is `ACCEPTED`, `displayable_class` equals the class, and `low_confidence` is `false` | Everything else is held back |
| Held back: name, healthy, confidence, severity, explanation and advice are `null` or empty | The page has nothing to show by mistake |
| Older rows are held back too when they are read | No database change |
| Message of the AI service, otherwise a fixed text | "Take another sharp, well-lit photo of one leaf, or ask a local agriculture expert." |

4. Please also check three points in review:

| Point | Reason |
| --- | --- |
| V2 model version | The patch takes the version from the AI answer for V1 only. V2 still writes `2.0.0`. The right field is `rawResponse.model_versions.disease` |
| An empty confidence must not appear as 0% | The pages use `confidence ?? 0` today. The patch changes these pages |
| Severity and "Disease Detected" | Must not appear for a held-back result |

Earlier results of the patch in a separate copy: backend 153 passed, app 21 passed, 35 of 35 end-to-end checks. **These were not repeated today.**

## 5. What the fix does not solve

V1 does not check whether the photo shows the chosen crop, or a plant at all. A wrong photo can still come back as `ACCEPTED`. This is an open blocker for the
project lead.

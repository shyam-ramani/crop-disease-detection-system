# Agentic advisory: is it ready?

For: the project lead, Member 1 and Member 2. Date: 27 December 2026.

**Ready for Member 2 to review. Not ready for farmers.** The advisory is switched off, nothing was committed, and no expert has approved a step.

| Area | Class | Reason |
| --- | --- | --- |
| Code | `CODE_VERIFIED` | All tests pass. 13 of 13 broken rules were noticed |
| Security | `SECURITY_PARTIALLY_VERIFIED` | The AI service side is tested. The backend side does not exist yet |
| Evidence | `EVIDENCE_NOT_APPROVED` | 23 steps agree with their source, but 0 are approved |
| Connection | `INTEGRATION_READY_FOR_MEMBER2_REVIEW` | Contract, examples and checklist are ready. No review yet |
| Farmers | `FARMER_RELEASE_NOT_APPROVED` | No expert, no field test, no release |

One class does not lead to the next.

## What the audit changed

Nine faults were found in the advisory. Eight are fixed. For the ninth, the wrong step is held back until the knowledge base is corrected.

| Most important | Now |
| --- | --- |
| A captured request could be used again | Works once |
| Old predictions and predictions without a farm gave steps | No steps |
| Errors could put farm values into the log | Only the kind of error is logged |
| One step said something else than its source | Held back |

The [audit](11_POST_IMPLEMENTATION_AUDIT.md) lists all of them, and which claims of the first report were wrong.

## Blockers

| # | Blocker | Stops | Who |
| --- | --- | --- | --- |
| 1 | **The app shows uncertain results as diseases.** The fix is ready and still fits | Safe use of the app, with or without the advisory | Member 2 |
| 2 | V1 does not check whether the photo shows the chosen crop or a plant | The same | Project lead, Member 1 |
| 3 | No agriculture expert | Any step for a farmer | Project lead |
| 4 | Backend has no owner check and signature for the advisory | Connection | Member 2 |
| 5 | No fields for state, district, stage and soil tests | Weather and fertiliser steps | Project lead, Member 2 |
| 6 | Free weather service only for non-commercial use | Weather in a product | Project lead |
| 7 | 63 of 67 sources not free for use in a product | Texts in a product | Project lead |
| 8 | Gujarati not read by a native reader | Gujarati | Project lead |
| 9 | No field test | Release | Project lead, expert |

## Next steps

| Who | First |
| --- | --- |
| Member 2 | Apply the [fix for uncertain results](12_PREDICTION_STATUS_SAFETY_AUDIT.md), then read the [checklist](16_MEMBER2_FINAL_INTEGRATION_CHECKLIST.md) |
| Project lead | Name an expert, then the other [decisions](19_PROJECT_LEAD_DECISIONS_REQUIRED.md) |
| Member 1 | Correct the leafhopper entry in the knowledge base together with the expert |

## Documents

[Status safety](12_PREDICTION_STATUS_SAFETY_AUDIT.md), [evidence](13_AGRICULTURAL_EVIDENCE_AUDIT.md), [outside services](14_EXTERNAL_PROVIDER_READINESS.md),
[agent and signature](15_AGENT_RELIABILITY_AUDIT.md), [tests](17_FINAL_REGRESSION_REPORT.md), [privacy](18_PRIVACY_AND_DATA_SAFETY.md)

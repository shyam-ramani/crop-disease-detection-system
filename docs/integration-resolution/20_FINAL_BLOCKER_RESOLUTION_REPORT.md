# Integration — Final report on the blockers

For: the project lead, Member 1 and Member 2. Date: 27 December 2026.

**Status: `BLOCKED_PENDING_PROJECT_LEAD_DECISIONS`. No blocker is solved in the project itself. 0 of 4 decisions are made, and Member 2 has not reviewed
the patches. Everything that Member 1 can prepare alone is ready. The app must not go to farmers yet.**

## 1. The fastest way forward

| # | Step | Who | Closes |
| --- | --- | --- | --- |
| 1 | Review and apply the [held-back patch](proposals/member2-held-back-results-rev2.patch) | Member 2 | 30 of 40 gaps |
| 2 | Review and apply the [patch for request ID, photos and access log](proposals/member2-trace-photo-privacy-access-log.patch) | Member 2 | 5 |
| 3 | Decision 2, then the [key check](proposals/member1-service-key.patch) | All, then Member 1 | 3 |
| 4 | Decision 4, then the rights for agronomists | All, then Member 2 | 1 |
| 5 | Rules for repeated requests, then the new tables | Member 2, project lead | 1 |
| 6 | Decision 1, then connect the advice engine | All, then Member 2 | Real advice, once an expert approves some |
| 7 | Decision 3, then Compose and CI | All, then Member 2 | Safe shared installation |

**Steps 1 and 2 need no project decision.**

## 2. State of each area

| Area | State |
| --- | --- |
| Project decisions | 0 of 4 made |
| Prediction safety | **Not safe.** Patch ready |
| Recommendation safety | AI service: safe. App: **not safe**, unapproved "verified" steps. Patch ready |
| AI authentication | None. Patch waits for decision 2 |
| Database readiness | Additions tried on a temporary database. Not built |
| Authorization | Farmers are separated. Agronomists see everything |
| Image privacy | Photos keep the place. Patch ready |
| CI readiness | AI tests are ready, but do not run in CI |
| End-to-end readiness | 38 of 78 checks pass |
| Agricultural approval | 0 of 38 entries. No expert named |
| Gujarat field validation | Not started. No field data |
| Production release | **Not allowed** |

## 3. The 15 conditions

| # | Condition | State |
| --- | --- | --- |
| 1 | Held-back results fixed in the real project | **No.** Waits for Member 2 |
| 2 | Advice engine approved | **No.** Decision 1 |
| 3 | No contradicting unapproved advice for farmers | **No.** Waits for Member 2 |
| 4 | Key check built and tested | **No.** Tested, but not built in. Decision 2 |
| 5 | Agronomist access limited | **No.** Decision 4 |
| 6 | Photo privacy built and tested | **No.** Tested, but not built in |
| 7 | Database and interface fit | Partly. The interface fits, new fields are missing |
| 8 | Request ID and repeated requests tested | Partly. Tested, but gaps remain in the project |
| 9 | Access logs checked | **No.** Only in the copy |
| 10 | Compose and CI changed | **No.** Decision 3 |
| 11 | Complete end-to-end test passes | **No.** 40 gaps |
| 12 | All 38 entries stay blocked | Yes, in the AI service. The backend has its own texts, see condition 3 |
| 13 | V1, V2 and model files protected | Yes |
| 14 | Limits between the members respected | Yes. No file of Member 2 was changed |
| 15 | All approvals are real and written down | Yes, there are none |

## 4. New in this round

| Item | For |
| --- | --- |
| Better version of the held-back patch, after our own review | Member 2 |
| Patch for request ID, photo data and access log | Member 2 |
| Rules and table for repeated requests | Member 2, project lead |
| 10 more end-to-end checks, 3 more example answers | Both |
| Pages 12 to 20 | All |

## 5. Next task

No binding roadmap exists. The newest plan is from 26 December 2026 and is not approved. Its items HIGH-2, CRIT-4 and CRIT-5 are steps 1, 3 and 7 above.
**The next task is step 1.** Send Member 2 [page 13](13_HELD_BACK_PREDICTION_FIX_REPORT.md), and the project lead [page 12](12_FINAL_PROJECT_DECISIONS.md).

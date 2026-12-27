# Integration — Final report

For: the project lead, Member 1 and Member 2. Date: 27 December 2026.

**Status: `BLOCKED_PENDING_PROJECT_LEAD_DECISIONS`. In the project itself, none of the six blockers is solved. The parts work together, tested changes
for the two most dangerous problems are ready, and we know exactly what is missing. The application must not be given to farmers yet.**

Decisions are not the only thing that is missing. The most important fix, B1, needs no decision, only the review of Member 2.

## 1. At a glance

| Item | Answer |
| --- | --- |
| Findings | 34 of 68 checks pass today. With both proposals 63 of 68 |
| Evidence | [Page 07](07_END_TO_END_INTEGRATION_TEST_REPORT.md) |
| Owner | See section 3 |
| Required action | Section 5 |
| Implementation status | Member 1: tests and proposals finished. Member 2: not started |
| Test evidence | 1,062 existing and new tests passed in AI service, backend and app, 2 skipped, none failed |
| Remaining blockers | B1 to B6 |
| Approval status | 0 of 15 decisions received. No agreement from Member 2 |

## 2. State of each part

| Part | State |
| --- | --- |
| AI service | Works with V1. Gives the right status. Does not check the caller |
| Backend | Works. Does not use the status, and gives unapproved advice |
| App | Works. Shows held-back results like a diagnosis |
| Database | Works. Proposed additions are tested, not added |
| Proof of the backend (authentication) | Key is sent, but not checked. Patch waits for decision 2 |
| Access rights (authorization) | Farmers are separated. Agronomists see everything |
| Advice | Two engines. Decision 1 is open |
| End-to-end test | Exists and runs. Does not pass yet |
| CI | Not ready. The AI tests could run, a job is proposed |
| Agricultural approval | 0 of 38 entries approved. No expert named |
| Gujarat | No field data. No statement about accuracy in the field is possible |
| Production release | **Not allowed** |

## 3. The 18 conditions

| # | Condition | State | Owner |
| --- | --- | --- | --- |
| 1 | Only accepted results show a diagnosis | **Not met.** Patch ready | Member 2 |
| 2 | No unapproved advice reaches farmers | **Not met.** Patch ready | Member 2 |
| 3 | One advice engine is approved | **Not met** | Decision 1 |
| 4 | The AI service checks the caller | **Not met.** Patch ready | Decision 2, Member 1 |
| 5 | Secrets of the backend are safe | Partly. No key in the logs. Compose has default secrets | Member 2 |
| 6 | Access to farms is checked | Partly. Correct for farmers, not for agronomists | Member 2 |
| 7 | Reviewers have limited rights | **Not met** | Decision 15, Member 2 |
| 8 | Photos show no place | **Not met** | Member 2 |
| 9 | Database and interface fit | Partly. Interface yes, fields only proposed | Member 2 |
| 10 | Prediction and advice are separate | Partly. Yes in the AI service. The backend joins its own advice to the result | Decision 1, Member 2 |
| 11 | Failures of the AI service are handled safely | Met for time-out, no service, errors and unreadable answers. An answer for another crop is part of the patch | Member 2 |
| 12 | The complete end-to-end test passes | **Not met.** 34 gaps today | Both |
| 13 | CI runs the AI tests, if approved | **Not met.** No approval | Decision 14, Member 2 |
| 14 | Models and default settings are unchanged | Met | Member 1 |
| 15 | No invented evidence | Met. Made-up test data is marked | Both |
| 16 | Each member changes only own files | Met | Both |
| 17 | Decisions are written down | Partly. The questions are, but no answer exists | Project lead |
| 18 | Changes in Git are checked and kept | Met. Nothing staged, committed or pushed | Member 1 |

## 4. What was delivered

| Item | For |
| --- | --- |
| [Patch: held-back results](proposals/member2-held-back-results.patch) | Member 2 |
| [Patch: key check](proposals/member1-service-key.patch) | Member 1, after decision 2 |
| [Additions to the database](proposals/proposed_schema_additions.sql) and [way back](proposals/proposed_schema_rollback.sql) | Member 2 |
| [21 cases for tests](contracts/display-rule-cases.json) | Both |
| [End-to-end test](../../ai-service/tests/e2e/run_e2e.py) | Both |
| Pages 01 to 11 | All |

## 5. Next steps

| # | Step | Who |
| --- | --- | --- |
| 1 | Check and apply the patch for held-back results | Member 2 |
| 2 | Decide 1, 2, 14 and 15, then 4, 12 and 13 | Project lead with both members |
| 3 | Apply the key check, set the key, close the port | Member 1 and Member 2 |
| 4 | Remove the place from photos, limit agronomists | Member 2 |
| 5 | Run the end-to-end test again, until no gap is left | Both |
| 6 | Only then: containers, limits for speed, release | After decisions 8 and 9 |

**Next task of the project:** no binding roadmap exists (decision 12). In the newest plan, which is not approved, the open items that fit are HIGH-2,
CRIT-4 and CRIT-5. They are the same as steps 1 to 3 here. Field photos (MED-1) wait for permission, consent, experts and safe storage.

## 6. Limits of this report

- Everything ran on one Windows computer, without containers and without real users.
- Speed was not measured again. The numbers of [Phase 10](../ai-integration/phase-10-final-integration-readiness/05_PERFORMANCE_AND_RESOURCE_READINESS.md) still count, and no limits are agreed.
- The patches were tested by the member who wrote them. Another person should check them.
- Nothing here says whether an agricultural text is right.

# Integration — The four project decisions

For: the project lead, Member 1 and Member 2. Date: 27 December 2026.

**0 of 4 decisions are made. We found no written answer: not in the project, not in Git, and not in the task itself, which holds recommendations of
Member 1 only. Nothing that depends on a decision was built into the project.**

| Item | Answer |
| --- | --- |
| Where we looked | [Page 10](10_PROJECT_LEAD_DECISIONS.md), [page 09](09_MEMBER_2_COMPLETION_REPORT.md), all branches on GitHub |
| Newest work of Member 2 on GitHub | 25 December 2026, before the patches existed |
| Newest change of `main` | 26 December 2026: only the merge of our own branch (pull request 23) |

**Two number systems:** this page follows the task. In page 10 the same decisions have other numbers.

| Here | Page 10 | Question |
| --- | --- | --- |
| 1 | 1 | Which engine gives advice? |
| 2 | 2 | How is the AI service protected? |
| 3 | 14 | Who changes Compose and CI? |
| 4 | 15 | What may an agronomist see? |

## Decision 1. Which engine gives advice?

| | |
| --- | --- |
| Problem | Two engines contradict each other. The backend calls texts "verified" that no expert approved, for 16 of 18 classes |
| Options | A: only the engine of the AI service. B: only the engine of the backend. C: a joint solution |
| Recommendation of Member 1 | **A** |
| Reasons | Each text leads to its source. A named expert must approve it. It checks the area. Without approval it gives no advice |
| Risks | A: no steps for farmers until an expert approves some. One more call that can fail. Member 1 built this engine and also recommends it |
| Project lead | *open* |
| Member 1 | Recommends A. No signature yet |
| Member 2 | *open* |
| Date of the approval | *none* |
| Who builds it | Member 2 connects it. Member 1 keeps the contract and tests it |
| State | Not started. [Plan](15_RECOMMENDATION_ENGINE_INTEGRATION_REPORT.md) |

## Decision 2. How is the AI service protected?

| | |
| --- | --- |
| Problem | The AI service answers everybody who can reach it |
| Options | A: key, also inside a private network. B: private network only. C: a stronger design, for example short-lived tokens |
| Recommendation of Member 1 | **A as the minimum, together with a private network** |
| Reasons | The backend already sends a key. If one protection fails, the other still works |
| Risks | A: a stolen key works until it is changed. The key does not encrypt. B: every program inside the network gets in. C: more work, more mistakes |
| Project lead | *open* |
| Member 1 | Recommends A. No signature yet |
| Member 2 | *open* |
| Date of the approval | *none* |
| Who builds it | Member 1: check. Member 2: key in the backend, network |
| State | Check is written and tested, not switched on. [Report](14_AI_SERVICE_AUTHENTICATION_REPORT.md) |

## Decision 3. Who changes Compose and CI?

| | |
| --- | --- |
| Problem | Both files affect everybody. They are unsafe today, and nobody is named for changes |
| Options | A: Member 2 changes them, the project lead approves. B: both members. C: another arrangement |
| Recommendation | **A**, with Member 1 giving commands, settings and needs of the AI service |
| Reasons | One person knows the whole file. A second person checks it |
| Risks | A: work waits if the project lead has no time. B: changes can contradict each other |
| Project lead | *open* |
| Member 1 | Recommends A. In page 10 we suggested a check by Member 1. We follow the version of this task now |
| Member 2 | *open* |
| Date of the approval | *none* |
| Who builds it | Member 2 |
| State | Not started. [Proposed text](18_CI_AND_SHARED_INFRASTRUCTURE_REPORT.md) |

## Decision 4. What may an agronomist see?

| | |
| --- | --- |
| Problem | The role `AGRONOMIST` opens every farm, photo, prediction and profile |
| Options | A: only assigned farms. B: everything. C: an own role for expert reviews, with less access |
| Recommendation | **A and C together** |
| Reasons | A farmer's phone number and place reach only people who need them. A reviewer judges the photo without knowing the farmer |
| Risks | A and C: a new table and a check for each request. B: loss of privacy |
| Project lead | *open* |
| Member 1 | Recommends A and C. No signature yet |
| Member 2 | *open* |
| Date of the approval | *none* |
| Who builds it | Member 2 |
| State | Not started. [Design](17_AUTHORIZATION_AND_PRIVACY_FIX_REPORT.md) |

## Answer

Please write the letter, not only "yes". A decision counts when all three have answered.

| # | Choice | Conditions | Project lead, date | Member 1, date | Member 2, date |
| --- | --- | --- | --- | --- | --- |
| 1 | | | | | |
| 2 | | | | | |
| 3 | | | | | |
| 4 | | | | | |

The other eleven questions of page 10 stay open as well. Number 4 there, who stores predictions, is needed for the new database fields.

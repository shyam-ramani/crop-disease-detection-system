# Integration — Current state and blockers

For: Member 1, Member 2 and the project lead. Date: 27 December 2026.

**The chain from login to stored prediction works with the real V1 model. Six groups of problems remain, and each one is confirmed by a test. In the
project itself, none of them is solved yet. For two of them a tested change is ready and waits for its owner or for a decision.**

## 1. At a glance

| Item | Answer |
| --- | --- |
| Findings | 34 of 68 checks fail in the project as it is today |
| Evidence | [Results of today](e2e/results_today.json), [test program](../../ai-service/tests/e2e/run_e2e.py) |
| Owner | See section 3 |
| Required action | See section 3 |
| Implementation status | Audit finished. No file of the backend, the app, the database, Compose or CI was changed |
| Test evidence | [Page 07](07_END_TO_END_INTEGRATION_TEST_REPORT.md) |
| Remaining blockers | B1 to B6 below |
| Approval status | No approval from the project lead or Member 2 has been received |

## 2. Starting point

| Item | Value |
| --- | --- |
| Branch | `phase-2-field-validation` |
| Commit | `c7e66c898a8e5e24936b1c09900911bb8fb24c55` |
| Before this task | 20 changed files, 418 new files, nothing staged, no stash |
| Prediction | V1 is the default, V2 is off |
| Knowledge base | 1.3.0, 38 entries, 0 approved |
| Phase 10 | `PARTIALLY_READY_WITH_BLOCKERS`, [final report](../ai-integration/phase-10-final-integration-readiness/09_FINAL_PHASE10_REPORT.md) |

The changed and new files are earlier work of Member 1 and the project. They are kept.

## 3. Blockers

| # | Blocker | Level | Owner | Approval needed | Safe to start |
| --- | --- | --- | --- | --- | --- |
| B1 | Held-back results look like a diagnosis | P0 | Member 2 | No | **Yes, now** |
| B2 | "Verified" advice that no expert approved | P0 | Member 2, after decision 1 | Decision 1 | Hiding it: yes. Choosing the engine: no |
| B3 | The AI service accepts every caller | P0 | Member 1 checks, Member 2 sends | Decision 2 | No |
| B4 | Important AI fields have no own database field | P1 | Member 2 | Decisions 4 to 6 | Prediction fields: after decision 4 |
| B5 | Agronomists open everything, photos keep the place | P1 | Member 2 | Decision 15 for access | Photo: yes. Access: no |
| B6 | Compose and CI are not safe for a shared installation | P1 | Member 2 | Decision 14 | Default secrets: yes, after agreement |

### B1. Held-back results

| | |
| --- | --- |
| Today | The backend does not read `prediction_status`. In 12 of 12 held-back cases the app gets the name, "diseased" or "healthy", and steps |
| Files | [ai.types.ts](../../backend/src/integrations/ai/ai.types.ts) (100 to 117), [prediction.service.ts](../../backend/src/services/prediction.service.ts) (129 to 161), [DiagnosePage.jsx](../../frontend/src/pages/DiagnosePage.jsx) (536 to 543), [HistoryPage.jsx](../../frontend/src/pages/HistoryPage.jsx) (286 to 308, 376 to 385), [DashboardPage.jsx](../../frontend/src/pages/DashboardPage.jsx) (183 to 192), [PredictionIntelligencePanel.jsx](../../frontend/src/components/PredictionIntelligencePanel.jsx) (75 to 82) |
| Risk | A farmer sprays, or does nothing, because of a guess |
| Change | Show a name only if the status is `ACCEPTED`, a displayable name exists and `low_confidence` is false |
| Depends on | Nothing |
| Tests | [21 cases](contracts/display-rule-cases.json) |
| Ready | [Patch for Member 2](proposals/member2-held-back-results.patch), tested, not applied |

### B2. Two engines for advice

| | |
| --- | --- |
| Today | The backend gives "verified" steps for 16 of 18 classes. The AI service gives steps for 0 of 18, because nothing is approved |
| Files | [recommendation-engine.service.ts](../../backend/src/services/recommendation-engine.service.ts) (154 to 208), [agricultural-intelligence.service.ts](../../backend/src/services/agricultural-intelligence.service.ts) (151 to 272), [explanation.service.ts](../../backend/src/services/explanation.service.ts) (36 to 101) |
| Risk | A farmer trusts text that nobody approved |
| Change | One engine. Until then no steps from either engine |
| Depends on | Decision 1. The first approved advice also needs decision 3 |
| Tests | All 38 entries without approval give no advice (done) |
| Ready | [Decision record](03_RECOMMENDATION_ENGINE_DECISION.md). The patch for B1 also switches off the unapproved steps |

### B3. Access to the AI service

| | |
| --- | --- |
| Today | Calls without a key, with a wrong key and with an empty key get `200`. The backend already sends its key, but nobody checks it |
| Files | [main.py](../../ai-service/app/main.py), [config.py](../../ai-service/app/core/config.py), [fastapi-ai.client.ts](../../backend/src/integrations/ai/fastapi-ai.client.ts) |
| Risk | Strangers use or overload the service |
| Change | Check the key on every path except `/health` and `/ready` |
| Depends on | Decision 2. A private network (Member 2) is needed as well |
| Tests | Missing, wrong, correct, empty and malformed key, key change, log |
| Ready | [Patch of Member 1](proposals/member1-service-key.patch), tested, not applied. [Design](04_AI_SERVICE_AUTHENTICATION_DESIGN.md) |

### B4. Database

| | |
| --- | --- |
| Today | The full AI answer is stored as one block. Status, raw class and reasons have no own field. No place for advice, readings with origin, or risk |
| Files | [schema.prisma](../../backend/prisma/schema.prisma) |
| Risk | Results cannot be searched or traced. A second prediction takes the photo away from the first |
| Change | Only additions |
| Depends on | Decisions 4, 5 and 6 |
| Tests | Tried and taken back on a temporary database, old rows unchanged |
| Ready | [Proposal](02_DATABASE_AND_API_COMPATIBILITY.md) |

### B5. Access and photos

| | |
| --- | --- |
| Today | The role `AGRONOMIST` opens every farm, photo, prediction and profile. Nothing is written down. Photos keep place and camera name |
| Files | [storage.service.ts](../../backend/src/services/storage.service.ts) (39 to 51), [farm.service.ts](../../backend/src/services/farm.service.ts) (58 to 70), [user.service.ts](../../backend/src/services/user.service.ts) (103 to 113) |
| Risk | Phone number and position of a farm reach people without a reason to know them |
| Change | Access only with an order. Remove place and camera data, keep the rotation |
| Depends on | Decision 15 |
| Tests | [Page 05](05_AUTHORIZATION_AND_IMAGE_PRIVACY_AUDIT.md) |
| Ready | Audit and test. No code |

### B6. Compose and CI

| | |
| --- | --- |
| Today | Compose has default secrets and uses made-up predictions by default. It does not start the AI service. CI does not run the AI tests |
| Files | [docker-compose.yml](../../docker-compose.yml), [ci.yml](../../.github/workflows/ci.yml) |
| Risk | Forged logins, invented results, broken contracts that nobody notices |
| Change | [Page 06](06_SHARED_INFRASTRUCTURE_HANDOFF.md) |
| Depends on | Decision 14 |
| Tests | AI tests pass in a fresh checkout without model files (done, on Windows) |
| Ready | Proposed text. Shared files are unchanged |

## 4. What works today

- Login, farm, crop, upload, real V1 prediction and storage
- Another farmer opens nothing. Without a login nothing opens
- If the AI service fails, is too slow or answers nonsense, the user gets an error and nothing false is stored
- The stored prediction holds enough to ask the AI service for advice. The answer is "no approved guidance"
- Made-up sensor messages never lead to a risk level

# Phase 10 — Final report

For: the project lead, Member 1 and Member 2. Date: 27 December 2026. Branch `phase-2-field-validation`, commit `c7e66c8`, nothing committed.

**Final status: `PARTIALLY_READY_WITH_BLOCKERS`**

**The AI service can be connected: its interface is written down, tested and unchanged. The whole system is not ready. The app shows disease names
that the AI service holds back, the AI service checks no caller, and two engines give different advice.**

**A technically ready interface does not mean that the system is approved for farmers.**

## 1. Status of each part

| Part | Status | Reason |
| --- | --- | --- |
| AI interface contract | **Ready on Member 1's side** | 16 paths, 21 error codes, 11 examples, checked by tests. Member 2 has not agreed yet |
| Backend integration | **Partly** | Prediction works, but leaves out the safety status. Advice, readings and risk are not connected |
| Frontend integration | **Not ready** | Shows a name or "Healthy" for uncertain results. Warnings are missing |
| Database | **Partly** | Keeps the whole answer as raw data. Fields for status, versions, origin and sensor history are missing |
| Security | **Not ready** | No check of the caller, default secrets, "verified" without an expert |
| Speed | **Measured, not judged** | 25 ms for a small photo on one laptop. No limits agreed |
| Tests | **Ready for the parts, open for the whole** | 1,939 passed, 0 failed, 2 skipped. No test with app and database together |
| Approval by farming experts | **None** | 0 of 38 entries |
| Field validation in Gujarat | **Not started** | No photo, no permission. All five Phase 9 gates are blocked |
| Production release | **Not approved** | Nobody has allowed it, and we do not recommend it |

## 2. What we did

| Page | Content |
| --- | --- |
| [01](01_INITIAL_INTEGRATION_AUDIT.md) | Audit of AI service, backend, app, database and roadmaps |
| [02](02_FINAL_AI_API_CONTRACT.md) | Contract, with three [files for programs](contracts/ai-service-openapi.json) |
| [03](03_SECURITY_AND_TRUST_BOUNDARY.md) | Security and trust |
| [04](04_FAILURE_AND_RESILIENCE_AUDIT.md) | What happens when something fails |
| [05](05_PERFORMANCE_AND_RESOURCE_READINESS.md) | Speed and memory |
| [06](06_FINAL_INTEGRATION_TEST_REPORT.md) | Tests, and protection of the models |
| [07](07_MEMBER_2_INTEGRATION_HANDOFF.md) | Handoff for Member 2, in 14 steps |
| [08](08_OPEN_BLOCKERS_AND_PROJECT_LEAD_DECISIONS.md) | 12 decisions and 12 blockers |

New code: 30 tests, one export program for the contract and one speed measurement. **No existing file was changed.** The behaviour of the AI service is
the same as before.

## 3. The 14 acceptance points

"Met" speaks about the work of this phase, not about a release.

| # | Point | Result | Proof |
| --- | --- | --- | --- |
| 1 | Every AI service has a contract | Met | Page 02 |
| 2 | Schemas are consistent | Met in the AI service. Differences to the backend are listed | Page 02, section 10 |
| 3 | Integration points in the backend are understood | Met, by reading the code | Page 01 |
| 4 | Duties of Member 2 are written down | Met | Page 07 |
| 5 | No code of Member 2 changed | Met | Page 06, section 6 |
| 6 | Security and trust are written down | Met. **The gaps are still open** | Page 03 |
| 7 | Behaviour in failures is checked | Met for the AI service. Backend and app: read, and partly tested | Page 04 |
| 8 | Tests are repeatable and honest | Met | Page 06 |
| 9 | V1 and V2 are protected | Met. V1 is the default, V2 is off | Page 06, section 6 |
| 10 | Approval gates for advice are intact | Met in the AI service. **The backend's own engine has no such gate** | Pages 01 and 06 |
| 11 | Uncertainty of readings and risk is visible | Met. No risk level is ever given | Page 02 |
| 12 | Independent of hardware | Met | Page 07, section 6 |
| 13 | Open decisions are written down | Met | Page 08 |
| 14 | No claim without evidence | Met | This page |

All 14 points of the audit are met. The status is still "partially ready", because the blockers on [page 08](08_OPEN_BLOCKERS_AND_PROJECT_LEAD_DECISIONS.md#3-blockers) stop a complete integration.

## 4. What this phase does not show

- Whether the models are right on photos from Gujarat
- Whether any advice is right
- How the system behaves on a server, under long load or under attack
- Whether app, backend, database and AI service work together in one run
- Whether all findings about the backend happen in practice. We read the code; only the advice comparison, the client and the existing tests were run

## 5. What was not touched

No model, class, limit, dataset, knowledge base entry or default was changed. Nothing was trained, promoted, downloaded, committed, pushed or deployed.
No expert, farmer, author or lawyer was contacted. No approval, reading or field result was invented.

## 6. Next step

The "Member 1 Final Master Development Roadmap" **was not found**, so we cannot name a next task from it. What can be said from the files that exist:

| Order | Step | Who |
| --- | --- | --- |
| 1 | Name the binding roadmap (decision 12) and decide on advice and protection (decisions 1 and 2) | Project lead, both members |
| 2 | Show no disease name for held-back results. Needs no decision | Member 2 |
| 3 | Agree to the contract, or send changes | Member 2 |
| 4 | Build the key check | Both, after decision 2 |
| 5 | MED-1, field photos: the next task of Member 1 in the [roadmap of 26 December](../../FINAL_SOFTWARE_REMAINING_ROADMAP.md). **Blocked** by permission, consent, experts and storage | Project lead, institution |

We did not start field collection.

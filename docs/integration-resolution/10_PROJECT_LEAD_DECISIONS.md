# Integration — Decisions of the project lead

For: the project lead, with Member 1 and Member 2. Date: 27 December 2026.

**No decision has been received. Four come first: 1 (advice), 2 (key), 14 (shared files) and 15 (agronomists). The suggestions are the view of Member 1
only.**

## 1. At a glance

| Item | Answer |
| --- | --- |
| Findings | 15 decisions are open: 12 from Phase 10 and 3 new ones |
| Evidence | [Phase 10, page 08](../ai-integration/phase-10-final-integration-readiness/08_OPEN_BLOCKERS_AND_PROJECT_LEAD_DECISIONS.md) |
| Owner | Project lead. Shared ones need both members |
| Required action | Fill in section 3 |
| Implementation status | Nothing that depends on a decision was built into the project |
| Test evidence | Proposals for 1, 2 and 4 are tested in a separate copy or database |
| Remaining blockers | All decisions |
| Approval status | **0 of 15 received** |

The numbers 1 to 12 are the same as in Phase 10.

## 2. What to decide first

| # | Question | Options | Suggestion | Without it |
| --- | --- | --- | --- | --- |
| 1 | Which engine gives advice? | A: AI service. B: backend. C: joint. [Details](03_RECOMMENDATION_ENGINE_DECISION.md) | A, or C with a clear border | No disease steps for farmers |
| 2 | How does the backend prove itself? | A: network. B: key. C: short-lived token. D: certificates. [Details](04_AI_SERVICE_AUTHENTICATION_DESIGN.md) | A and B together | The AI service stays on one computer |
| 14 (new) | Who changes Compose and CI? | A: Member 2 alone. B: Member 2, checked by Member 1 | B | Default secrets and missing AI tests stay |
| 15 (new) | What may an agronomist see? | A: everything. B: only with an order. C: only photos without a farmer | B. For reviewers of photos C | Do not create such users |

Then:

| # | Question | Suggestion |
| --- | --- | --- |
| 13 (new) | Is the interface of Phase 10 frozen as version 1? | Yes, after Member 2 has read it. Later changes only as additions, or with a new version |
| 4 | Who stores predictions? | The backend, as today |
| 12 | Which roadmap is binding? | See section 4 |
| 3 | How are experts and approvals verified? | Login and signature in the backend |
| 5, 6 | Raw sensor readings, state and district | Keep raw values. The farmer chooses from a list |
| 7 | Version of the AI interface | V1 paths |
| 8, 9 | Speed limits, release | Set them for the real computer. Two different persons for building and allowing |
| 10, 11 | Start in Gujarat, licences | Permission and legal advice first |

## 3. Record

Please write the choice, not only "yes". An empty line means: not decided.

| # | Choice | Conditions | Project lead, date | Member 1, date | Member 2, date |
| --- | --- | --- | --- | --- | --- |
| 1 | | | | | |
| 2 | | | | | |
| 3 | | | | – | |
| 4 | | | | – | |
| 5 | | | | – | |
| 6 | | | | – | |
| 7 | | | | | |
| 8 | | | | – | – |
| 9 | | | | – | – |
| 10 | | | | – | – |
| 11 | | | | – | – |
| 12 | | | | – | – |
| 13 | | | | | |
| 14 | | | | | |
| 15 | | | | – | |

## 4. About the roadmap (decision 12)

The file "Final Master Development Roadmap" is not in the project. Four other plans exist, and none says that it is binding:

| File | Date |
| --- | --- |
| [README](../../README.md) | 14 December 2026 |
| [Implementation roadmap](../ai-audit/12_FINAL_IMPLEMENTATION_ROADMAP.md) | 21 December 2026 |
| [Backend roadmap](../../backend/docs/development-roadmap.md) | 25 December 2026 |
| [Remaining work](../FINAL_SOFTWARE_REMAINING_ROADMAP.md) | 26 December 2026, not committed, no name |

The newest one already asks for the key check (CRIT-4), the AI tests in CI (CRIT-5) and no steps for uncertain results (HIGH-2). It also asks for V2 in
a test installation (HIGH-6). **This contradicts the present rule that V2 stays off.** Please settle this point too.

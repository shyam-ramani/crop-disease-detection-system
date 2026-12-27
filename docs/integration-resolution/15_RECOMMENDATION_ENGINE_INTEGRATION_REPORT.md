# Integration — Connecting the advice engine

For: Member 2, Member 1 and the project lead. Date: 27 December 2026.

**Not connected. Decision 1 is open. The part of Member 1 is checked: none of the 38 entries is approved, and none of them gives advice. The backend
still shows its own "verified" steps to farmers.**

| Item | Answer |
| --- | --- |
| Owner | Member 2: connection. Member 1: contract and check |
| State | Not started in the project |
| Fast safety stop without a decision | Included in the [patch for held-back results](proposals/member2-held-back-results-rev2.patch): disease steps of the backend off |

## 1. Checked by Member 1

| Check | Result |
| --- | --- |
| Entries with an approval | 0 of 38 |
| Entries that give advice | 0 of 38, also with an accepted result and Gujarat as the place |
| Text of an entry in the answer | None |
| Answer names the reason | Yes, `NO_EXPERT_APPROVAL` for each entry |
| Uncertain result | No advice, even for a test copy in which everything is approved |
| Names or amounts of chemicals in advice | None |
| Prediction and advice | Separate calls, separate IDs |
| Area | Entries without a source for Gujarat stay marked. The answer warns if the state is missing |
| Invented approvals | None. Tests use a copy in memory that is clearly marked as made up |

Tests: [test_integration_resolution.py](../../ai-service/tests/test_integration_resolution.py) and
[test_recommendation_engine.py](../../ai-service/tests/test_recommendation_engine.py).

## 2. Advice today and with the safety stop

| Case | Today | With the patch |
| --- | --- | --- |
| 18 classes, accepted | "Verified" steps for 16 | None |
| Values typed in by a user | "Verified" steps | None |
| Page about a disease | "Verified" | No such mark |

## 3. Plan for Member 2 after a yes to A

| # | Step | Ready when |
| --- | --- | --- |
| 1 | Store the prediction first | It stays, whatever happens next |
| 2 | Call `POST /v1/recommendations` with values from the database only | Values from the app are never used |
| 3 | Store the full answer in its own table ([proposal](proposals/proposed_schema_additions.sql)) | Every answer can be traced |
| 4 | Show steps only for the status `AVAILABLE`, otherwise the field `message` | All 38 entries show no steps |
| 5 | If the call fails, say that no advice is available | Prediction is visible, no old advice in its place |
| 6 | Keep the old engine and its data, but show them to no farmer | The switch stays off |

Fields: [contract](../ai-integration/phase-10-final-integration-readiness/02_FINAL_AI_API_CONTRACT.md). Examples for tests without the AI service:
[ai-service-examples.json](../ai-integration/phase-10-final-integration-readiness/contracts/ai-service-examples.json).

**What farmers will see at first:** a possible disease and "ask an expert", but no steps. This changes only when a named expert approves an entry. For
that, the question of how approvals are confirmed must also be answered (number 3 on [page 10](10_PROJECT_LEAD_DECISIONS.md)).

## 4. Not done, on purpose

- No connection in the backend, because the decision is missing.
- No test approval in the real knowledge base.
- The old engine was not removed.

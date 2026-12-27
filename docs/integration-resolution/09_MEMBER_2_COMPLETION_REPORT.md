# Integration — State of the work of Member 2

For: Member 2 and the project lead. Date: 27 December 2026. Prepared by Member 1. Member 2 has not confirmed it.

**No work of Member 2 is finished in this task. Member 2 was not available, and we changed none of these files. One tested patch is ready. It removes
the most dangerous problem for farmers and needs no decision.**

## 1. At a glance

| Item | Answer |
| --- | --- |
| Findings | B1, B2, B4, B5 and B6 are open |
| Evidence | [Results of today](e2e/results_today.json) |
| Owner | Member 2 |
| Required action | Section 2, in this order |
| Implementation status | **Not started.** Proposals are ready |
| Test evidence | Only for the patch, in a separate copy: section 4 |
| Remaining blockers | Your review. Decisions 1 to 6, 14 and 15 |
| Approval status | You have not agreed to anything yet |

## 2. Work in this order

| # | Work | Waits for | State |
| --- | --- | --- | --- |
| 1 | Check and apply the patch for held-back results | Nothing | Ready for you |
| 2 | Read the [interface](../ai-integration/phase-10-final-integration-readiness/02_FINAL_AI_API_CONTRACT.md) and say yes, or name changes | Nothing | Open |
| 3 | Correct the format of five files, [page 06](06_SHARED_INFRASTRUCTURE_HANDOFF.md#4-a-check-that-will-fail) | Nothing | Open |
| 4 | Send `X-Request-ID` to the AI service | Nothing | Open |
| 5 | Remove place and camera name from new photos | Nothing | Open |
| 6 | Compose without default secrets, AI tests in CI | Decision 14 | Open |
| 7 | Key, private network | Decision 2 | Open |
| 8 | Prediction fields, photo for several predictions | Decision 4 | Open |
| 9 | Connect the chosen advice engine | Decision 1 | Open |
| 10 | Orders for agronomists, record of access | Decision 15 | Open |
| 11 | State and district, readings and risk | Decisions 5 and 6 | Open. Nothing of it is for farmers yet |

## 3. The patch

[member2-held-back-results.patch](proposals/member2-held-back-results.patch), 18 files, no change of the database.

```bash
git apply --check docs/integration-resolution/proposals/member2-held-back-results.patch
git apply docs/integration-resolution/proposals/member2-held-back-results.patch
```

To take it back, use `git apply -R` with the same file.

| Part | Change |
| --- | --- |
| Backend, result | One place decides whether a name may be shown. Without "accepted", name and "healthy" are empty |
| Backend, old rows | The same rule applies when a stored result is read. Old results without a status count as held back |
| Backend, answer | An answer for another crop is an error. The model version comes from the answer |
| Backend, advice | Own disease texts are off (`ENABLE_BACKEND_DISEASE_ADVICE=false`). Decision 1 stays open |
| App | "No reliable result" and the message of the AI service. No name, no percentage, no top 3 |
| App, accepted | "Possible: (name)" and "We did not check that the photo shows the selected crop." |
| App, test data | Results of the test provider are marked "TEST DATA" |

**Please look at three effects:**

1. Farmers see fewer names and no disease steps. This is intended.
2. Old results without a status lose their name in the history. The stored data stays.
3. Test data from `mock` still counts in the summary and in the search.

## 4. Tests of the patch in the separate copy

| Test | Result |
| --- | --- |
| Backend | 150 passed. 127 before, 23 new |
| App | 19 passed. 7 before, 12 new |
| Code style check (ESLint) of both | No message |
| End to end with this patch alone | 60 passed, 8 gaps. Today: 34 and 34 |

The old tests for the disease texts still run, with the switch turned on. The test data of some old tests got the two missing AI fields.

## 5. To be filled in by Member 2

| Question | Answer |
| --- | --- |
| Patch accepted, changed or refused? | |
| Agreed to the interface? | |
| Do agronomist accounts exist in a real database? | |
| Were the default secrets of Compose ever used outside a test? | |
| Date | |

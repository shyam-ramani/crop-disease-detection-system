# Integration — Report of Member 1

For: the project lead and Member 2. Date: 27 December 2026.

**Everything that Member 1 could do without a decision is done: audit, tests, interface files and tested proposals. The running AI service is unchanged.
The key check waits for decision 2.**

## 1. At a glance

| Item | Answer |
| --- | --- |
| Findings | The AI service gives the right status, message and "no advice" for all cases. It does not check who calls |
| Evidence | [Page 07](07_END_TO_END_INTEGRATION_TEST_REPORT.md) |
| Owner | Member 1 |
| Required action | After decision 2: apply the patch with the key check |
| Implementation status | Tests and proposals finished. Key check ready, not applied |
| Test evidence | Section 3 |
| Remaining blockers | Decisions 1, 2, 9 and 13 |
| Approval status | None received |

## 2. Work

| Work | State |
| --- | --- |
| Meaning of the status fields checked for B1 | Done. The rule "only `ACCEPTED`" agrees with the contract |
| [21 cases](contracts/display-rule-cases.json) for the tests of Member 2 | Done |
| All 38 entries tested without approval | Done. 38 of 38 give no advice |
| End-to-end test | Done |
| Key check in the AI service | [Patch](proposals/member1-service-key.patch), waits for decision 2 |
| Fix for B1 as a help for Member 2 | [Patch](proposals/member2-held-back-results.patch), belongs to Member 2 |
| Additions to the database | [Proposal](proposals/proposed_schema_additions.sql), belongs to Member 2 |
| AI tests ready for CI | Done. One of our tests failed without model files. It is corrected and just as strict as before |
| Dockerfile for the AI service | Not started. Waits for decision 9 |

## 3. Tests

| Test | Result |
| --- | --- |
| AI service, whole test suite | 928 passed, 2 skipped, none failed |
| Of these, new in this task | 56 |
| AI service in a fresh copy without model files, after the correction | 894 passed, 36 skipped |
| AI service with the key check, in a separate copy | 881 passed, 17 skipped, none failed |
| End to end with both proposals | 63 passed, 5 gaps, all of them in work of Member 2 |

## 4. Files in the AI service

| File | Change |
| --- | --- |
| [test_integration_resolution.py](../../ai-service/tests/test_integration_resolution.py) | New: 56 tests |
| [display_cases.py](../../ai-service/tests/contract/display_cases.py) | New: writes the 21 cases |
| [run_e2e.py](../../ai-service/tests/e2e/run_e2e.py), [browser.mjs](../../ai-service/tests/e2e/browser.mjs) | New: end-to-end test |
| [test_staging_trial.py](../../ai-service/tests/test_staging_trial.py) | One comparison corrected |

No file in `ai-service/app` was changed in this task.

## 5. After Member 2 applies the patch

Three of our tests in [test_backend_contract.py](../../ai-service/tests/test_backend_contract.py) describe the old gaps and will then fail. **That is a
good sign.** Member 1 then changes them in the same pull request:

- `test_known_backend_gaps_still_exist` (V1 and V2)
- `test_a_held_back_label_reaches_the_backend_as_low_confidence` (V2)

## 6. Protected

| Item | State |
| --- | --- |
| Model files, class lists, limits, calibration | Unchanged, checked with checksums |
| Default | V1. V2 stays off |
| Knowledge base | Unchanged. No approval added |
| Phase 9 and Phase 10 reports | Unchanged |
| Sensors, field collection | Not started |

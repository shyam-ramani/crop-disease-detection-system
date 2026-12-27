# Integration — Regression test

For: Member 1, Member 2 and the project lead. Date: 27 December 2026.

**All 1,998 existing tests that could run on this computer passed. But the end-to-end test shows 40 gaps in 78 checks, because the fixes are not
applied. With all proposals in a separate copy, 2 gaps remain.**

## 1. Tests of the project as it is

| Part | Passed | Skipped | Failed |
| --- | --- | --- | --- |
| AI service | 931 | 2 | 0 |
| Knowledge base and collection tools | 227 | 0 | 0 |
| Training pipeline | 177 | 0 | 0 |
| Field validation tools | 456 | 0 | 0 |
| Experiments | 73 | 0 | 0 |
| Backend | 127 | 0 | 0 |
| App | 7 | 0 | 0 |
| **Total** | **1,998** | **2** | **0** |

Skipped: one test needs a graphics card, one needs special Windows rights.

## 2. End to end

| Topic | Today: passed / gaps | With the held-back patch | With all three patches |
| --- | --- | --- | --- |
| Login to stored prediction, with real V1 | 5 / 0 | 5 / 0 | 5 / 0 |
| Request ID | 0 / 2 | 0 / 2 | 2 / 0 |
| Key | 2 / 3 | 2 / 3 | 5 / 0 |
| Advice | 1 / 3 | 4 / 0 | 4 / 0 |
| Made-up sensor messages and risk | 4 / 0 | 4 / 0 | 4 / 0 |
| Held-back results, backend | 8 / 20 | 28 / 0 | 28 / 0 |
| No secrets in logs | 2 / 0 | 2 / 0 | 2 / 0 |
| Failures and repeated requests | 4 / 1 | 4 / 1 | 4 / 1 |
| Access | 5 / 3 | 5 / 3 | 7 / 1 |
| Photo data | 2 / 1 | 2 / 1 | 3 / 0 |
| Pages of the app | 0 / 7 | 7 / 0 | 7 / 0 |
| Proposed database tables | 5 / 0 | 5 / 0 | 5 / 0 |
| **Total** | **38 / 40** | **68 / 10** | **76 / 2** |

Results: [today](e2e/round2_today.json), [held-back patch](e2e/round2_with_held_back_patch.json), [all three](e2e/round2_with_all_proposals.json).

**The project did not get worse.** The last report showed 34 gaps in 68 checks. The test now asks ten more questions, and six of them show a gap: two new
kinds of status, a missing field, search and numbers, the same ID in both logs, and refused tries in the log. All old gaps are still there.

## 3. The two gaps that remain with all patches

| Gap | Needs |
| --- | --- |
| An agronomist opens everything | Decision 4 |
| The same photo twice: the older prediction loses its photo | New tables, [rules](16_DATABASE_AND_E2E_GAP_CLOSURE.md#2-the-same-photo-twice) |

## 4. Tests of the patches in the separate copy

| Test | Result |
| --- | --- |
| Backend, held-back patch | 153 passed |
| Backend, both patches for Member 2 | 160 passed |
| App | 21 passed |
| AI service, tests around the key and the contract, all patches | 154 passed. 3 fail as expected, [page 13](13_HELD_BACK_PREDICTION_FIX_REPORT.md#6-for-member-2) |
| All three patches, applied to untouched files in this order | Works. The result is the same as the tested copy |

## 5. Protected files

| Item | State |
| --- | --- |
| 52 model and data files, 32 files of the backup | Unchanged, checksums compared |
| V1 is the default, V2 is off | Yes |
| Knowledge base | Unchanged, 0 of 38 approved |

| V1 model file | Start of the checksum (SHA-256) |
| --- | --- |
| `cotton_efficientnet_b0_best.pt` | `f88e6e5e528f` |
| `cotton_efficientnet_b0_config.json` | `14f0619f03aa` |
| `groundnut_efficientnet_b0_best.pt` | `2945f7618795` |
| `groundnut_efficientnet_b0_config.json` | `f54f6574512c` |

## 6. Limits

- Users, scores, places and sensor values were made up. Nothing here says how good a prediction is in a field.
- One Windows computer. No container, no Linux, no load test.
- Member 1 wrote and tested the patches. A second person has not looked at them.

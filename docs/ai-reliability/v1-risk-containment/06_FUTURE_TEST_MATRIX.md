# 06. Test plan

For the AI team, Member 2 and the project lead. 26 December 2026. A plan. Section 1 lists what exists already.

> **Files and errors are well tested. Real wrong photos, poor photos and Gujarat are not**, because the photos do not exist.

"Blocks" means: blocks the closing of Phase 1. **M1** and **M2** are Member 1 and Member 2, **PL** is the project lead.

## 1. Software tests

| Type | Test | Expected | Evidence needed | Available? | Owner | Pass | Blocks? |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Unit | JPEG, PNG, WebP, MPO | Read, same result as the plain photo | Generated files, 1 real camera set | **Yes, tested** | M1 | All pass | Done |
| Unit | Damaged, empty, too large, too thin, wrong type | Clear error, no label | Generated | **Yes, tested** | M1 | All pass | Done |
| Unit | Status for each mix of confidence, quality and rosette | As in [05](05_PROPOSED_AI_DECISION_CONTRACT.md) | None | Partly. Poor photo with high confidence expects today's gap | M1 | Every mix | **Yes** |
| Unit | Crop record against crop type | Question if different, none if equal or missing | None | No test | M2 | All cases | **Yes** |
| Integration | Real V1 with test photos | Known labels unchanged | 3 photos in the repository | **Yes, tested** | M1 | Identical | Done |
| Integration | Second photo after an uncertain one | One repeat, then a person | None | Not built | M2 | Stops after two | No |
| Contract | Every status through the backend's own client | No name unless accepted | None | Partly. `low_confidence` only | M1 and M2 | Every status, V1 and V2 | **Yes** |
| Contract | Unknown or missing status | Treated as uncertain | None | No test | M2 | No name | **Yes** |
| Contract | Answer for another crop than asked | Refused | None | Known gap, accepted today | M2 | Refused | **Yes** |
| Contract | App, history and dashboard for held-back results | No name, no green badge, no advice, no top 3 | None | No test | M2 | All three pages | **Yes** |
| Contract | 5 MB and 10 MB, MPO through the app | Same limit and message everywhere | 1 small MPO file | AI service only | M2 | Agreed limit | No |
| Regression | Labels and confidence of V1 | Identical after software changes | Stored results | **Yes** | M1 | No difference | At each change |
| Regression | Known limit: noise is named with confidence 1.00 | Stays visible as a known limit | Generated | **Yes, tested** | M1 | Test stays until a crop check works | No |
| Performance | One photo, normal and 12 megapixels | No clear slowdown | Test photos | **Yes**, one computer | M1 | Within normal variation | No |
| Performance | Many users, Linux | Error codes instead of a crash | Test server | No | M1 and M2 | To be agreed | No. Before a pilot |

**Rule:** drawings and noise test the software. They are never evidence for real photos.

## 2. Model tests with independent sources

They need photos from new places. The limits are in the [crop check plan](../generalizable-crop-check/05_ACCEPTANCE_LIMITS_AND_SAMPLE_SIZE.md), still unapproved. Counts are for the locked test.

| Photos | Expected | Evidence needed | Available? | Pass | Owner |
| --- | --- | --- | --- | --- | --- |
| Valid cotton, valid groundnut | Crop accepted | 300 plants from 30 farms, for each crop | **No.** Only used sources | At least 95%, lower limit 90% | M1 |
| Wrong crop chosen | No disease name | Same photos | No new ones | At most 2% accepted, upper limit 5% | M1 |
| Other crops, weeds | No disease name | 600 from 60 fields | No | At most 1.5%, upper limit 3% | M1 |
| Real non-plants | No disease name | 600 from 60 places | **None** | At most 1.5%, upper limit 3% | M1 |
| Healthy, and sick | Same acceptance | 150 each, for each crop | No | At least 90%, lower limit 80% | M1 |
| Unknown diseases | No name, or uncertain | Expert-checked photos | **None from India** | To be set before the test | M1, expert |
| Low light, blur, shadow | Uncertain, with a tip | 90 for each kind, 30 farms | **No real ones** | False statements at most 5% | M1 |
| Hidden or partial leaf, several leaves | Right crop or uncertain | 90 for each kind | No | Report, limit after the pilot | M1 |
| Several crops | Uncertain | 90 | No | Report, limit after the pilot | M1 |
| New backgrounds | Same as others | 90 for each, 30 farms | No | At least 90%, lower limit 80% | M1 |
| New farms, new districts | Same as others | 30 farms, 3 districts | **None** | As above | M1 |
| New phones | Same as others | 10 new models | **None** | At least 90%, lower limit 80% | M1 |

These tests decide about a **crop check**, not about the software. **They do not have to be finished for a limited closing of Phase 1**, if the project lead accepts in writing that V1 stays unprotected and internal. Without that decision, they block.

## 3. People and fields

| Type | Test | Expected | Available? | Owner | Pass | Blocks? |
| --- | --- | --- | --- | --- | --- | --- |
| Expert review | Uncertain early leaf spot labels | Confirmed, changed or removed | **No expert** | PL | Two independent reviewers | Yes, unless accepted as open |
| Expert review | Rosette label | Same | No expert | PL | Virologist | No. The label is held back |
| Expert review | Messages for farmers in Gujarati | Correct and clear | No | PL, M2 | Fluent speaker | Before a pilot |
| User test | Do farmers understand "uncertain" and "crop not checked"? | They do not spray | No | M2, PL | To be set before | Before a pilot |
| Field validation | V1 on Gujarat photos with expert labels | Known error rates | **None** | PL, institution | Set before the test | No. Later phase. Blocks any use by farmers |

## 4. Order

1. Unit and contract tests for each approved change, written before the change.
2. Regression: same labels as before.
3. App tests for all statuses.
4. Everything else when photos and people exist.

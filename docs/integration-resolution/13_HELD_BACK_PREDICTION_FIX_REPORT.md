# Integration — Fix for held-back results

For: Member 2 (owner), Member 1 and the project lead. Date: 27 December 2026.

**Not yet fixed in the project. The fix is ready and tested, and needs no project decision. It waits for one thing: the review by Member 2. While
checking the first patch line by line we found four weak points of our own, so please use the new version.**

| Item | Answer |
| --- | --- |
| Owner | Member 2 |
| Use this file | [member2-held-back-results-rev2.patch](proposals/member2-held-back-results-rev2.patch) |
| Do not use any more | `member2-held-back-results.patch`. We kept it unchanged as a record |
| State | Not applied. No review received |
| Database | No change |

## 1. Problem

The AI service says for each result whether a name may be shown. The backend does not read this. So the app shows a disease or "Healthy" for uncertain
results. With the present code this happens for all 15 held-back test cases.

## 2. The rule

A name appears only if all three are true: `prediction_status` is exactly `ACCEPTED`, `displayable_class` is the same as the class, and
`low_confidence` is `false`. **The app never decides from the percentage or the name.**

| Case | Result with the patch |
| --- | --- |
| Accepted | "Possible: (name)", percentage, and "We did not check that the photo shows the selected crop." |
| Low confidence, two similar diseases, poor photo, unknown disease | "No reliable result" and the message of the AI service |
| `REJECTED`, `ERROR`, missing, empty or unknown status | The same |
| Contradicting fields | The same |
| Answer for another crop, unreadable answer, AI service fails | Error. Nothing is stored |

**A wrong plant that the AI service does not notice is not solved.** V1 does not check the plant. This is the open blocker K8 of Phase 10.

## 3. Review of the first patch

| Check | Result |
| --- | --- |
| Fits the present code | Yes, no conflict |
| Unrelated changes | Only line breaks in `fastapi-ai.client.ts`, made by your own format tool |
| Dependencies, database, Compose, CI | Not touched |

| # | Weak point in the first patch | New version |
| --- | --- | --- |
| 1 | A missing `low_confidence` counted as accepted | It must be `false` |
| 2 | Known name fields were removed. A new field with a name would have reached the app | Only a short fixed list of harmless fields leaves the backend, with the status and the message |
| 3 | A search for "blight" still found held-back results stored earlier | They are not found |
| 4 | The dashboard still counted them as healthy or diseased | They are not counted |

The test file of cases grew from 21 to 24: `REJECTED`, `ERROR` and a missing `low_confidence`. No test was weakened.

## 4. Tests of the new version, in a separate copy

| Test | Result |
| --- | --- |
| Backend | 153 passed. 127 before |
| App | 21 passed. 7 before |
| Style check of both | No message |
| End to end | 35 of 35 checks for held-back results and app pages pass. Today: 8 |
| Applied to untouched project files and taken back | Works. Taking it back can change line ends, nothing else |

Changes in old tests: the example answers got the two fields that the real AI service always sends. The tests for the old disease texts run with the
switch turned on.

## 5. What stays the same

- The complete AI answer stays in the database, with the real status. Nothing old is changed or deleted.
- Results stored earlier follow the same rule when they are read. Without a status they count as held back.
- If a status is missing or contradicts itself, the app gets `UNKNOWN`. The real value stays in the database.

## 6. For Member 2

```bash
git apply --check docs/integration-resolution/proposals/member2-held-back-results-rev2.patch
git apply docs/integration-resolution/proposals/member2-held-back-results-rev2.patch
cd backend && npm test
cd ../frontend && npm test
```

The patch also switches off the backend's own disease steps, with `ENABLE_BACKEND_DISEASE_ADVICE=false`. Without that, held-back results would lose the
name, but accepted ones would still show unapproved steps as "verified". Nothing is removed, and decision 1 stays open.

**After you apply it, three tests of Member 1 fail on purpose**, because they describe the old gap. Member 1 changes them in the same pull request:
`test_known_backend_gaps_still_exist` (V1 and V2) and `test_a_held_back_label_reaches_the_backend_as_low_confidence` (V2), both in
[test_backend_contract.py](../../ai-service/tests/test_backend_contract.py).

| Review | Answer of Member 2 |
| --- | --- |
| Accepted, changed or refused? | |
| Remarks | |
| Date | |

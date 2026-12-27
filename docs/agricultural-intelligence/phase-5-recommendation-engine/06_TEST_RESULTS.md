# 6. Test results

For the project lead and developers. Run on 26 December 2026, after all changes.

**All tests passed: 779 passed, 0 failed, 2 skipped.**

| Suite | Passed | Failed | Skipped |
| --- | ---: | ---: | ---: |
| AI service | 479 | 0 | 2 |
| of which recommendation engine (new) | 97 | 0 | 0 |
| ML and knowledge base | 300 | 0 | 0 |
| Knowledge base validator | 38 entries | 0 errors | |

Before phase 5 the AI service had 382 passed and 2 skipped. No existing test was changed or removed.

## Commands

From the repository root in PowerShell. Node.js must be on the path, or 15 backend contract tests are skipped. We ran each suite in two parts at once.

```powershell
cd ai-service
venv\Scripts\python.exe -m pytest -q -rs
venv\Scripts\python.exe -m pytest -q tests\test_recommendation_engine.py   # only phase 5, about 6 seconds

cd ..\ml
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe knowledge_base\validation\validate_kb.py
```

The two skipped tests need Windows administrator rights and a graphics card. Both were skipped before.

## What the new tests cover

They are in [test_recommendation_engine.py](../../../ai-service/tests/test_recommendation_engine.py).

| Area | Checks |
| --- | --- |
| Real knowledge base | No advice for any class with any status |
| Eligibility | Every status, rejected and failed photos, unknown class, missing entry, and each entry check alone |
| Evidence | Missing or unknown source, extract, commercial source, foreign source, open question, changed text |
| Output | Several categories, repeated advice, same result each time, nothing changed in the knowledge base |
| Chemicals | No product, dose or schedule, even if every entry and product were approved |
| Safety check | Changed text, claim, source, category or place is refused, even if the earlier steps allowed it |
| Special classes | Variegation, nutrition deficiency, rosette, combined leaf spot |
| API | Valid, invalid and missing fields, fallback, errors, and real V1 and V2 responses for all 18 classes |

Tests that need advice use a **copy with a made-up approval**. The real files hold none.

## Live check

We ran the real service with its real V1 models loaded.

| Check | Result |
| --- | --- |
| 18 classes with 6 statuses each | 108 of 108 answered 200, none with advice |
| Speed on this computer | Median 2 ms, slowest 27 ms |
| Bad request | 422 with a clear message |

## Not tested

- Whether the advice is right. Only an expert can say.
- The call from the backend, which does not exist yet.
- Farmers' understanding of the messages.
- Linux.

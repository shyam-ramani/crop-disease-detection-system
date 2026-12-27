# Phase 7 — Test results

For: the project team. Date: 26 December 2026. Computer: Windows 11, processor only.

**All tests pass: 842 in the AI service and 300 in the ML code. All readings are made up. The tests check the software. They say nothing about
real farms, diseases or Gujarat.**

## 1. Results

| Suite | Command | Result |
| --- | --- | --- |
| New tests | `cd ai-service`, then `venv\Scripts\python -m pytest -q tests/test_disease_risk.py` | 169 passed |
| Whole AI service | `cd ai-service`, then `venv\Scripts\python -m pytest -q -rs` | 842 passed, 2 skipped (before: 673 passed, 2 skipped) |
| Whole ML code | `ml\.venv\Scripts\python -m pytest -q` | 300 passed (unchanged) |
| Knowledge base check | `ml\.venv\Scripts\python ml/knowledge_base/validation/validate_kb.py` | 38 entries, 67 sources, 0 errors, 0 approved by an expert |

Both suites were run in two halves at the same time. The numbers are the sums. The two skipped tests need the right to create symbolic links and a
graphics card. No existing test was changed or removed.

## 2. What the new tests cover

| Group | Examples |
| --- | --- |
| Evidence | Every number stands in its statement; every entry has a rule or a reason; 12 ways in which evidence can become unusable |
| Entries without a rule | All 33 are never compared. Rosette, leaf variegation, iron shortage, model labels, combined classes, the other crop |
| Sensors | Missing, stale, invalid, suspicious, uncalibrated, wrong unit or type, disagreeing sensors, old value next to a bad new one |
| Logic | High humidity alone, high soil temperature alone, all values fit, all values outside, edges of every range |
| Duration | Series with and without gaps never change the result |
| Place | No state, other state, district |
| Safety | 11 changed results and 6 bad rule texts or numbers are blocked; no level, no probability, no advice; no call to a model or to the recommendation engine |
| API | 13 made-up scenarios for both crops, broken requests, wrong ID, no knowledge base, logs and metrics |

## 3. Synthetic scenarios

| Scenario | Result |
| --- | --- |
| Normal values, high humidity only, high soil temperature only, several factors together | `INSUFFICIENT_EVIDENCE`, or `CONFLICTING_EVIDENCE` for root rot. Never a level |
| Missing leaf wetness | No change: no rule can use this value |
| Stale reading | `STALE_ENVIRONMENTAL_DATA` |
| Gaps in the readings | No duration is claimed |
| Disputed evidence | `CONFLICTING_EVIDENCE` |
| Other state | `GEOGRAPHIC_SCOPE_MISMATCH` |
| Unknown disease | `UNSUPPORTED_DISEASE` |

## 4. Do the tests notice mistakes?

23 mistakes were put into the code on purpose, one at a time, and taken out again. 19 were noticed. Four tests were added for the others, and
now all 23 are noticed.

## 5. Found and corrected during development

| Finding | Correction |
| --- | --- |
| The safety check blocked two of our own sentences ("apply", "treated") | Sentences changed, check kept. A test now covers all fixed texts |
| The overall status of cotton was always "conflicting" because of root rot | Order changed. The status of each disease is unchanged |
| The audit first said that no source gives a duration | Two were found. Neither can be used. Audit corrected |

## 6. Live check

A temporary server on this computer answered 126 requests. Half took less than 13 milliseconds, 95 percent less than 32. This is no load test.

## 7. Not tested

Real sensors, real disease records, whether a match says anything about disease in a field, the backend, Linux, Docker, many users at once, and
review by an expert.

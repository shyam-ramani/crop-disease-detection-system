# Phase 6 — Test results

For: the project team. Date: 26 December 2026. Computer: Windows 11, processor only.

**All tests pass: 673 in the AI service and 300 in the ML code. All sensor values in the tests are made up. No sensor, field or farm was
involved.**

## 1. Results

| Suite | Command | Result |
| --- | --- | --- |
| New tests | `cd ai-service`, then `venv\Scripts\python -m pytest -q tests/test_environmental_intelligence.py` | 194 passed |
| Whole AI service | `cd ai-service`, then `venv\Scripts\python -m pytest -q -rs` | 673 passed, 2 skipped (before: 479 passed, 2 skipped) |
| Whole ML code | `ml\.venv\Scripts\python -m pytest -q` | 300 passed (unchanged) |
| Knowledge base check | `ml\.venv\Scripts\python ml/knowledge_base/validation/validate_kb.py` | 38 entries, 67 sources, 0 errors, 0 approved by an expert |

To save time, both suites were run in two halves at the same time. The numbers are the sums. The two skipped tests need the right to
create symbolic links and a graphics card. No existing test was changed or removed.

## 2. What the new tests cover

| Group | Examples |
| --- | --- |
| Single readings | Missing, null, text, true/false, NaN, infinity, very large numbers, wrong unit or type, impossible, unusual, sensor fault, calibration |
| Limits | Every lower and upper limit of all eleven measurement types, exactly at the limit and just beyond |
| Time | Each age limit to the second, future, no time zone, other time zones, late arrival, clock errors |
| Several readings | Wrong order, copy, contradiction, two sensors, bad newest reading |
| Interpretation | Edges of each rule, no evidence, other crop, other state, ten ways in which evidence can become unusable |
| Separation | No words about disease, risk or treatment; no such field; no import of or call to the recommendation engine or a model |
| API | All 13 made-up scenarios for both crops, 24 broken messages, strange values and times, no knowledge base, logs and metrics |

## 3. Do the tests notice mistakes?

16 mistakes were put into the code on purpose, one at a time, and taken out again. 15 were noticed. One was not: a rule using evidence from
the other crop. A test for it was added.

## 4. Live check

A temporary server was started on this computer and answered 126 requests. Half of the answers took less than 3 milliseconds, and 95 percent
less than 23. A message with 96 readings took about 6 milliseconds. This is no load test.

## 5. Found and corrected during development

| Finding | Correction |
| --- | --- |
| A fourth rule called cotton soil of 28 to 32 °C "warm". The source does not use this word | Rule removed |
| The first texts said "hot" and "humid". The sources say "high" | Texts and codes changed to "high" |

## 6. Not tested

Real sensors, real field data, MQTT, the backend, Linux, Docker, many users at the same time, and review by an agricultural expert.

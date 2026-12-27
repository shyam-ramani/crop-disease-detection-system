# Phase 8 — Test results

For: the project team. Date: 26 December 2026.

**Result: all tests pass. 177 new tests, 300 older ML tests and 842 AI service tests. Two tests were skipped, for known reasons.**

**All pictures in the new tests are artificial coloured noise. No number from them says anything about the quality of a model.**

## Commands and results

| Part | Command | Result |
| --- | --- | --- |
| Pipeline | From `ml/`: `.venv/Scripts/python -m pytest -q pipeline` | 177 passed, 0 skipped |
| Older ML tests | From `ml/`: `.venv/Scripts/python -m pytest -q knowledge_base experiments` | 300 passed |
| AI service | From `ai-service/`: `venv/Scripts/python -m pytest -q -rs` | 842 passed, 2 skipped |
| Knowledge base | `ml/.venv/Scripts/python ml/knowledge_base/validation/validate_kb.py` | 38 entries, 0 errors |

We ran the suites in parts, two or three at the same time, to save time. Together the parts contain every test.

Skipped in the AI service, as before: one test needs the right to create symbolic links on Windows, and one needs a graphics card in that Python
environment.

On a computer without the V1 and V2 files, the tests that use them are skipped or run without a comparison.

## New tests

| File in `ml/pipeline/tests/` | Tests | Subjects |
| --- | --- | --- |
| `test_datasets.py` | 65 | Valid, empty, broken and foreign files, classes, copies, licence, unsafe paths, links, limits, review |
| `test_splits.py` | 21 | Same result twice, farms, near copies, frozen split, test photos, older split |
| `test_training.py` | 24 | Settings, same model twice, interruption, failure, no test photos, no download |
| `test_evaluation.py` | 16 | Results with known answers, calibration, error list, fair comparison, limits |
| `test_runs.py` | 51 | Whole run, failure, retry, list, approval, package, protection of V1 and V2 |

`ml/pytest.ini` now also finds this folder. No older test was changed.

## Do the tests notice mistakes?

We planted 37 mistakes, one at a time, in a copy of the code. **35 were noticed at once.**

| Not noticed | What we did |
| --- | --- |
| Temperature fitted on test photos | The test was too weak. We wrote a stronger one, and it now notices the mistake |
| Check for `..` in a path removed | No danger: a second check stops the same paths. Both stay |

## Checks outside the test files

| Check | Result |
| --- | --- |
| Real cotton and groundnut research photos registered and checked, only reading | Same usable photos as the V2 lists: 3,251 and 4,753 |
| V1 and V2 measured again with the new code | Same results as the earlier reports, for both crops |
| Same training twice on the graphics card, artificial pictures | Same model, both designs |
| Complete run from the command line, artificial pictures, 224 × 224 | 27 seconds, ended with `APPROVAL_PENDING` |

## Mistakes found and corrected while testing

1. Pillow has no separate reader for two-picture camera files (MPO). Our format list made every photo "unreadable".
2. The V2 files could not be opened with the strict safe loader. We now allow the same harmless type as the AI service.
3. Windows calls its empty input a terminal. The question for a person then ended with an error instead of a clear refusal.

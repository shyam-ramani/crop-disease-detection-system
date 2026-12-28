# Tests of 27 December 2026

For: the team. Date: 27 December 2026.

**In the project: 2,324 tests passed, 2 were skipped, none failed. All were run again today. The number is the same as before, because the changes are patches in
a separate copy.** There, all tests passed too. Tests show that the program follows its rules. They do not show that a diagnosis or a step is right in a field.

## 1. The project as it is

| Suite | Passed | Skipped | Failed |
| --- | ---: | ---: | ---: |
| AI service, with 218 advisory tests | 1,237 | 2 | 0 |
| Knowledge base and field validation | 557 | 0 | 0 |
| Data pipeline, V3, experiments e7 and e8 | 226 | 0 | 0 |
| Experiments e5 and e6 | 170 | 0 | 0 |
| Backend | 127 | 0 | 0 |
| App | 7 | 0 | 0 |
| **Total** | **2,324** | **2** | **0** |

Skipped: one test needs a graphics card, one needs the right to make symbolic links in Windows. A first run without Node.js on the path skipped 15 more tests.
It was repeated with Node.js, and the table shows that run.

## 2. The copy with the proposed patches

| Check | Result |
| --- | --- |
| Backend, revision 3 only | 155 passed |
| Backend, revision 3 and advisory | 178 passed, 23 of them new for the advisory |
| Backend, revision 3, crop choice, advisory and the earlier privacy patch | 186 passed |
| App, the same | 25 passed |
| Lint of both, build of the app | No error |
| Type check of the backend | One message, about the path of the linked packages folder in the copy. The real project has none |
| Contract tests against the changed backend, with real weights | 14 passed |
| [Real chain with the advisory](e2e/advisory_chain_results.json) | 35 of 35 |
| [Real chain, general](e2e/all_proposals_results.json) | 73 of 78 |

The 5 gaps of the general chain are known and not caused by these patches:

| Gap | Needs |
| --- | --- |
| The AI service answers without a key (3 checks) | `member1-service-key.patch`, not applied. The run used the present AI service |
| The same photo sent twice: the older prediction loses its photo | A decision about the database |
| An agronomist can open the records of every farmer | A decision of the project lead |

## 3. The 18 required cases

**Project** means tested in the present code. **Copy** means that it is only true once the patch is applied.

| # | Case | Expected | Where tested |
| --- | --- | --- | --- |
| 1 | V1 accepted | Name as "possible", request to the advisory | Project: AI service. Copy: real chain |
| 2 | V1 uncertain | No name | Project: AI service. Copy: backend, app, real chain with a blurred photo |
| 3 | Unknown disease | V2: `UNKNOWN`, no name. **V1 has no such value and can be wrong** | Project: AI service. Copy: backend, app |
| 4 | Review required | No name, own label | Project: AI service. Copy: backend, app, browser |
| 5 | Held back | No name, no number, answer kept in the database | Copy: backend, app, real chain |
| 6 | Wrong crop | Contradiction to the field: 400. **A wrong photo is not noticed** | Copy: backend, app, real chain. [Measured](21_V1_WRONG_CROP_VALIDATION_REPORT.md) |
| 7 | Invalid prediction ID | 400, unknown 404, broken in the contract 422 | Project: advisory. Copy: real chain |
| 8 | Wrong farmer | 403 | Project: advisory. Copy: real chain |
| 9 | Wrong farm | 403 | Project: advisory. Copy: real chain |
| 10 | Invalid signature | 401 | Project: advisory. Copy: real chain |
| 11 | Expired signature | 401 | Project: advisory. Copy: real chain |
| 12 | Request sent again | 409, then once more with a new value | Project: advisory. Copy: real chain |
| 13 | Missing farm data | Named as missing, no guess. Without a farm no step | Project: advisory. Copy: real chain |
| 14 | Missing soil data | No soil step | Project: advisory. Copy: real chain |
| 15 | Advisory switched off | 404, predictions go on | Project: advisory. Copy: real chain |
| 16 | AI service too slow | Prediction: 504, nothing stored. Advisory: 504 after 12 s, no advice | Copy: both real chains |
| 17 | Predictions unchanged | Same answers with and without the advisory | Project: AI service |
| 18 | Backend and app | All old tests pass | Project and copy |

Two old backend expectations changed in the copy: made-up answers now contain the status that the real service sends, and V2 has its real version.

## 4. Faults found on the way

| Fault | Done |
| --- | --- |
| The app and backend can send the crop of another field | Patch for Member 2 |
| Three tests of Member 1 expect today's faulty backend | Patch that goes with revision 3 |
| Our new script left a program running after a failed start | Program stopped, script corrected and run again. The older `run_e2e.py` has the same weakness and was not changed |

## 5. Commands

```powershell
cd ai-service                                                             # node must be on the path
.\venv\Scripts\python.exe -m pytest -p no:cacheprovider -q -rs            # was run in two halves at the same time
cd ..\ml
..\ai-service\venv\Scripts\python.exe -m pytest -p no:cacheprovider -q knowledge_base/validation field_validation/tests
$env:CUDA_VISIBLE_DEVICES = ""
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -q pipeline/tests v3_candidate/tests experiments/e7_missing_diseases experiments/e8_advanced_analysis
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -q experiments/e6_field_collection experiments/e5b1 experiments/e5b2
cd ..\backend;  npx vitest run --maxWorkers=1
cd ..\frontend; node --test tests/*.test.js
# With PostgreSQL programs on the path, against a changed copy:
cd ..\ai-service
.\venv\Scripts\python.exe tests\e2e\run_e2e.py --backend <copy>\backend --frontend <copy>\frontend
.\venv\Scripts\python.exe tests\e2e\run_advisory_e2e.py --backend <copy>\backend --frontend <copy>\frontend
```

## 6. What was not changed

| Checked with SHA-256 | Result |
| --- | --- |
| 52 model, limit and list files of V1 and V2 | Identical |
| All 1,169 project files from before this task | Identical |
| Files in `backend/` and `frontend/` | None changed, none new |
| Branch, commit | `phase-2-field-validation`, `8a02fed`. No commit, push, merge or stash |
| Default model | V1. V2, V3 and the advisory stay off |

# Phase 10 — Final integration test report

For: the project lead, Member 1 and Member 2. Date: 27 December 2026. Code: commit `c7e66c8`, plus uncommitted work.

**All suites that exist ran in Phase 10: 1,939 passed, 0 failed, 2 skipped. The full way from the app through the backend and a database to the AI
service was not tested. These tests show that the software follows its rules. They show nothing about crops, farmers or Gujarat.**

## 1. Executed in Phase 10

| Suite | Owner | Passed | Failed | Skipped |
| --- | --- | --- | --- | --- |
| AI service, whole suite | Member 1 | 872 | 0 | 2 |
| Knowledge base, with the field collection tools | Member 1 | 227 | 0 | 0 |
| Training pipeline (Phase 8) | Member 1 | 177 | 0 | 0 |
| Field validation (Phase 9) | Member 1 | 456 | 0 | 0 |
| ML experiments | Member 1 | 73 | 0 | 0 |
| **Member 1 together** | | **1,805** | **0** | **2** |
| Backend, unchanged | Member 2 | 127 | 0 | 0 |
| Frontend, unchanged | Member 2 | 7 | 0 | 0 |
| **All together** | | **1,939** | **0** | **2** |

- The AI service suite contains the tests for advice, sensor readings, disease risk, schemas and contracts. It ran in three parts: 558, 193 and 121.
- 30 of the 872 tests are new in this phase: [test_integration_readiness.py](../../../ai-service/tests/test_integration_readiness.py).
- The knowledge base check found no error: 38 entries, 67 sources. **0 entries are approved by an expert.**
- The speed measurement is on [page 05](05_PERFORMANCE_AND_RESOURCE_READINESS.md).

**What the new tests check**

| Topic | Check |
| --- | --- |
| Contract | Schema, error codes and all 11 examples equal the code of today |
| Separation | Prediction, advice, readings and risk work one after the other and change nothing in each other |
| Failure | Without the knowledge base or without a model, the other parts go on |
| Sensor faults | A wrong reading never becomes a risk |
| Repeats | The same photo gives a new prediction, the same advice request gives the same ID |
| Approval | A request that carries an approval is refused |
| Models | V1 is the default, V2 is off |
| Hardware | Another device or maker gives the same result. The code names no board and no message system |
| **Known gap** | The service ignores the key `X-API-Key`. This test must change when the check is built |

## 2. How to repeat it

From the project folder, on Windows. Each line is independent.

```text
cd ai-service && venv\Scripts\python.exe -m pytest -rs
ml\.venv\Scripts\python.exe -m pytest -c ml\pytest.ini -rs ml/knowledge_base ml/experiments/e6_field_collection
ml\.venv\Scripts\python.exe -m pytest -c ml\pytest.ini -rs ml/pipeline/tests
ml\.venv\Scripts\python.exe -m pytest -c ml\pytest.ini -rs ml/field_validation/tests
ml\.venv\Scripts\python.exe -m pytest -c ml\pytest.ini -rs ml/experiments --ignore=ml/experiments/e6_field_collection
ml\.venv\Scripts\python.exe ml\knowledge_base\validation\validate_kb.py
cd backend && npx vitest run
cd frontend && npm test
```

Versions: Python 3.15.2 for the AI service, 3.12.10 for the ML tools. The model files are not in Git, so some tests need the local copies.

## 3. Results from earlier phases, not repeated

| Result | Value | Source |
| --- | --- | --- |
| Tests before this phase | 1,775 passed, 2 skipped (842 of them in the AI service) | [Phase 9](../../agricultural-validation/phase-9-gujarat-field-validation/11_TEST_RESULTS.md) |
| V1 on its own test photos, macro F1 | 0.9791 cotton, 0.9402 groundnut | Phase 1. **These are not field photos** |
| V1 names a disease with status `ACCEPTED` on photos of other crops | 462 of 1,801, measured before the warning for poor photos was added | [V1 risk audit](../../ai-reliability/v1-risk-containment/02_WRONG_PHOTO_FAILURE_TAXONOMY.md) |
| V2 trial | Not ready for farmers | [Trial report](../../ai-reliability/v2-staging-trial/07_FINAL_V2_STAGING_TRIAL_REPORT.md) |

No accuracy was measured again, because no model changed.

## 4. Skipped

| Test | Reason |
| --- | --- |
| `test_security_hardening.py`, line 84 | Windows gives this user no right to create symbolic links |
| `test_v2_reliability.py`, line 236 | The AI service environment has no graphics card support |

Both can run on another computer. Neither is needed for the V1 path on Windows.

## 5. Not tested

**Blocked**

| Test | Reason |
| --- | --- |
| Photos from Gujarat fields | None exist. Permission and consent are missing |
| Real sensors | Deferred by the project. All sensor values in the tests are made up |
| Advice with a real approval | No entry is approved. The path is tested with a made-up knowledge base only |
| Login proof between backend and AI service | [Decision 2](08_OPEN_BLOCKERS_AND_PROJECT_LEAD_DECISIONS.md#1-decisions) is open |

**Needs Member 2**

| Test | What is there today |
| --- | --- |
| App → backend → database → AI service, with a real photo | The backend's own client was tested with the real AI service and both V1 models. App, login and database were not part of it |
| A held-back result shows no name in the app | Fails today by design of the app ([audit](01_INITIAL_INTEGRATION_AUDIT.md), B1). Our tests record this gap |
| Advice, readings and risk stored and shown | No connection exists |
| Same photo twice, with a real database | Read from the code only |
| Compose start with the AI service | The AI service is not in Compose |

**The automatic checks on GitHub only look at the syntax of the AI service. They run none of the Python tests.** The workflows are shared files, so we
changed nothing and list this for Member 2 and the project lead.

## 6. Protection of models and files

**Result of the comparison at the end of the work**

| Check | Result |
| --- | --- |
| 973 files that existed before the work | All unchanged |
| 52 model, dataset list and evaluation files | All unchanged |
| 32 model files in the backup of 26 December on drive D | All equal to the project |
| Files of Member 2 | No change in Git |
| New files | 16: 4 of code and results, 9 pages, 3 contract files |
| Branch, commit, staged files | `phase-2-field-validation`, `c7e66c8`, 0 staged |
| Trained, promoted, downloaded, deployed | Nothing |

**Safeguards of the training pipeline.** We read the code and ran its 177 tests. All tests use small made-up pictures.

| Safeguard | How it works | Tested |
| --- | --- | --- |
| Dataset registration | A version is written once, with checksums. A changed photo stops the run | Yes |
| Dataset validation | Unreviewed or rejected data stop the run | Yes |
| Licence review | Unknown, conflicting or restricted licences are never accepted automatically | Yes |
| Evaluation gates | 9 gates. **No limit has been agreed, and an empty limit blocks** | Yes |
| Model registry | A version cannot be used twice. A changed file is noticed | Yes |
| Approval gate | 8 reviews and a named person who did not start the run. No list of persons exists, **so nobody can approve today** | Yes |
| No deployment | No command for it. A package for Member 2 deploys nothing | Yes |
| V1 and V2 apart | The files of both are watched during a run. A change is an alarm | Yes |
| No download | No network code. Starting weights are never fetched | Yes |

Two limits remain:

- **The list of approvers is a local file. It cannot prove who somebody is** ([decision 3](08_OPEN_BLOCKERS_AND_PROJECT_LEAD_DECISIONS.md#1-decisions)).
- The old script `ml/training/train_baseline.py` is outside the pipeline and can overwrite the V1 files. We did not run it. Nobody should.

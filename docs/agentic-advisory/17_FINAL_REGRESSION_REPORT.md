# Tests after the audit

For: the team. Date: 27 December 2026.

**2,324 tests passed, 2 were skipped, none failed. Before the audit it was 2,290 and 2. All 34 new tests belong to the advisory.** Tests show that the rules of
the program hold. They do not show that a step helps in a field.

| Suite | Before | Now | Skipped |
| --- | --- | --- | --- |
| Advisory, with signature, status, chemicals and evidence | 184 | 218 | 0 |
| AI service, all other tests, with the prediction contract | 1,019 | 1,019 | 2 |
| Knowledge base | 101 | 101 | 0 |
| Field validation | 456 | 456 | 0 |
| Data pipeline, V3, experiments e7 and e8 | 226 | 226 | 0 |
| Experiments e5 and e6 | 170 | 170 | 0 |
| Backend, not changed | 127 | 127 | 0 |
| Frontend, not changed | 7 | 7 | 0 |

Skipped, as before: one test needs a graphics card, one needs the right to make symbolic links in Windows.

The AI service suite ran after the last change of the program, with 212 advisory tests. Six more tests, for each value of the V2 gate, were added after that and
ran with the whole advisory file.

**Existing tests that were changed**

| Test | Change | Reason |
| --- | --- | --- |
| Helpers that sign a request | New header and date | The signature changed |
| Every step has a good grade | Now demands the lower grade where Gujarat has no record | Stricter |
| How often to check the crop | Puts the held-back leafhopper step back for this one test | The step is no longer given |
| Number of error codes | 6 to 8 | Two new codes |

No test of another part was changed.

## Commands

```powershell
cd ai-service
.\venv\Scripts\python.exe -m pytest -p no:cacheprovider -q -rs            # was run in two halves at the same time
cd ..\ml
..\ai-service\venv\Scripts\python.exe -m pytest -p no:cacheprovider -q knowledge_base/validation
..\ai-service\venv\Scripts\python.exe -m pytest -p no:cacheprovider -q field_validation/tests
$env:CUDA_VISIBLE_DEVICES = ""                                            # no graphics card
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -q pipeline/tests v3_candidate/tests experiments/e7_missing_diseases experiments/e8_advanced_analysis
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -q experiments/e6_field_collection experiments/e5b1 experiments/e5b2
cd ..\backend;  npx vitest run --maxWorkers=1
cd ..\frontend; node --test tests/*.test.js
```

The AI service tests need `node` on the path. Otherwise about 7 of them are skipped.

## Other checks

| Check | Result |
| --- | --- |
| 13 rules switched off one by one in a separate copy | All 13 noticed by a test |
| Local server, signed calls from Node | 7 examples as expected. Same request again: 409. Changed: 401. Unsigned: 401 |
| Open-Meteo, Europe PMC, two source pages | Real answers. First call 3.7 s, later calls about 10 ms |
| Key and farm values in the log of this server | Not found |
| `/predict/cotton` on the same server | 200, as before |
| `/api/v1/predictions` | No file of the backend was changed. Its tests pass |
| 52 protected files of V1 and V2 | Identical by checksum |
| Defaults | V2 off, both models version 1.0.0, advisory off |
| V3 | Research only. Not registered as a model of the service |

## Not tested

- A call through the real backend, because the code does not exist yet.
- The backend with a real database. Its tests use stand-ins.
- The patch for held-back results. Today we only checked that it still fits.
- The language model with a real provider.
- Several processes, many users, a real field.

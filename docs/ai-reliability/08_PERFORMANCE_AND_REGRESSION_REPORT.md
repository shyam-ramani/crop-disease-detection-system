# 08. Speed and regression

For the AI team. 26 December 2026.

## Speed: no measurable change

Old and new code ran in turn, twice each, on the same computer: AMD Ryzen 5 5600H, CPU only. The test covers the full request inside one process, without a network.

| Median time | Old | New |
| --- | ---: | ---: |
| V1, small photo | 29.1 and 29.0 ms | 28.0 and 29.1 ms |
| V2, small photo | 40.6 and 41.2 ms | 40.0 and 40.9 ms |
| V1, 12-megapixel photo | 207.6 and 206.7 ms | 203.0 and 203.1 ms |
| V2, 12-megapixel photo | 188.4 and 184.7 ms | 190.0 and 183.3 ms |

Labels and confidences were identical in all four runs.

| GPU (GTX 1650), new code, model only | Median | [Earlier report](../ai-audit/89_AI_SERVICE_PRODUCTION_READINESS.md#4-benchmarks) |
| --- | ---: | ---: |
| V1 cotton / groundnut | 14.8 / 14.3 ms | 15.8 / 15.8 ms |
| V2 cotton / groundnut | 30.4 / 29.0 ms | 30.2 / 29.5 ms |

- CPU times are lower than in the earlier report, for the old code too. That report warned that its numbers vary by about two times. **This is not an improvement from our work.**
- Decoding a 12-megapixel photo took about 73 ms.
- These numbers say nothing about many users at once. Each version runs one prediction at a time per process.
- The GPU was tested without the web service, because that environment has no FastAPI.

## Test results

| Suite | Result | Before |
| --- | --- | --- |
| AI service | **243 passed**, 2 skipped | 152 passed, 2 skipped |
| Machine learning | 227 passed | 227 |
| Backend, unchanged | 127 passed | 127 |
| App, unchanged | 7 passed | 7 |
| Knowledge base check | 38 entries, 67 sources, 0 errors | Same |

The two skips need Windows developer rights and a GPU build of PyTorch in the service environment.

**Do the new tests detect the old problems?** We ran two of the new test files against the old code: 40 of 63 tests failed. Some fail only because a new setting or field did not exist.

**Two old test files changed:**

- `conftest.py` clears the new counters between tests.
- One test in `test_v2_reliability.py` compared whole responses. It now sets aside the new `prediction_id`, and checks that each ID is unique.

## Models

| Check | Result |
| --- | --- |
| 23 weight and settings files, before and after | Identical |
| 32 files against the backup of 26 December | Identical |
| [V1 model list](../../ai-service/model_registry.json) | Unchanged |
| Default version | V1. V2 is still off |
| Training or promotion | None |
| Earlier evaluation files | Unchanged. The new results are in a new file |

## Commands

From `ai-service/`, with Node.js on `PATH`:

```powershell
.\venv\Scripts\python.exe -m pytest -ra
```

From the repository root:

```powershell
ml\.venv\Scripts\python.exe -m pytest ml
ml\.venv\Scripts\python.exe -m ml.knowledge_base.validation.validate_kb
ai-service\venv\Scripts\python.exe ml\evaluation\analyse_decision_gates.py
```

In `backend/` and in `frontend/`: `npm test`.

# Integration — CI and shared files

For: Member 2 and the project lead. Date: 27 December 2026.

**Compose and CI are unchanged, because decision 3 is open. Member 1 has delivered everything that is needed for the AI tests in CI. They were run on
Windows only. We do not claim that they pass on Linux.**

| Item | Answer |
| --- | --- |
| Owner | Member 2, with a yes from the project lead |
| State | Not started |
| Proposed text for both files | [Page 06](06_SHARED_INFRASTRUCTURE_HANDOFF.md) |
| Deployment | None |

## 1. What Member 1 provides

| Need | Answer |
| --- | --- |
| Test command | `python -m pytest -q -rs`, started in `ai-service` |
| Python | 3.12 in CI. We ran it with 3.15 |
| Packages | `ai-service/requirements-test.txt`, after the processor version of PyTorch |
| Model files | Not needed. Tests that need them are skipped and say so |
| Do the tests change model files? | No, checked with checksums before and after |
| Time | About 3 minutes on this laptop, in two halves at the same time |
| Ready check | `/ready` answers `200` when the models are loaded. `/health` only says that the service runs |

| Setting of the AI service | Meaning | Shared installation |
| --- | --- | --- |
| `AI_DEVICE` | `cpu`, `cuda` or `auto` | `cpu` |
| `AI_SERVICE_API_KEYS`, `AI_REQUIRE_API_KEY` | Key check. **Only after decision 2** | Key from a safe place, `true` |
| `CORS_ORIGINS` | Pages that may call it | Empty. Only the backend calls it |
| `AI_INFERENCE_TIMEOUT_SECONDS` | Limit for one photo | `12`, below the limit of the backend |
| `ENABLE_V2_RELIABILITY_PIPELINE` | V2 | `false` |
| `LOG_FORMAT` | `text` or `json` | `json` |

A Dockerfile is not written. It needs the decision about who runs the service (number 9 on [page 10](10_PROJECT_LEAD_DECISIONS.md)).

## 2. Work for Member 2 after a yes

| # | Work | State today |
| --- | --- | --- |
| 1 | Correct the format of the committed files | 5 files in `src` and `tests` fail. The patch for held-back results corrects one of them |
| 2 | Run the AI tests in CI | Only a syntax check |
| 3 | No default passwords and secrets. The start stops if one is missing | Defaults are long enough to pass the check |
| 4 | `AI_PROVIDER` is `fastapi`. Made-up predictions only if somebody asks for them | `mock` is the default, also in production mode |
| 5 | Refuse `mock` in production mode | The backend accepts it |
| 6 | Add the AI service, with `/ready` as its health check | Missing |
| 7 | Start order: database, AI service, backend, app | Without the AI service |
| 8 | Pass on `AI_SERVICE_API_KEY` | Missing |

## 3. Tested and not tested

| | State |
| --- | --- |
| AI tests on Windows with model files | Passed |
| AI tests on Windows without model files | Passed in the last round |
| Linux, Docker, GitHub | **Not run.** Not available here |

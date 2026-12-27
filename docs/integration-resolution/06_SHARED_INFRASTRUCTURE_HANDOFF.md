# Integration — Handoff for Compose, CI and release

For: Member 2 and the project lead. Date: 27 December 2026.

**We changed no shared file. This page lists what is unsafe, and offers text that you can use. The AI tests are ready for CI: they pass in a fresh
checkout without model files. We could test this only on Windows, because no Docker and no Linux is available here.**

## 1. At a glance

| Item | Answer |
| --- | --- |
| Findings | Default secrets, made-up predictions by default, no AI service in Compose, no AI tests in CI, a format check that will fail |
| Evidence | [docker-compose.yml](../../docker-compose.yml), [ci.yml](../../.github/workflows/ci.yml), section 4 |
| Owner | Member 2. Shared decision for release |
| Required action | Sections 2 to 5 |
| Implementation status | Proposal only |
| Test evidence | AI tests in a fresh copy: 894 passed, 36 skipped. One test failed there at first; it was corrected and its file run again |
| Remaining blockers | Decisions 9 and 14 |
| Approval status | None received |

## 2. Compose today

| # | Finding | Risk | Proposal |
| --- | --- | --- | --- |
| 1 | `JWT_ACCESS_SECRET` and `JWT_REFRESH_SECRET` have a default. It is long enough to pass the check in the backend | Anyone who reads the file can forge a login | Stop the start if they are missing |
| 2 | The database password has a default, and the port is open | Access to all data | The same, and remove the port |
| 3 | `AI_PROVIDER` is `mock` by default, also with `NODE_ENV=production` | Made-up results look real | `fastapi` |
| 4 | `AI_FALLBACK_TO_MOCK` is `true`. The backend does not use it | Confusing | Remove it |
| 5 | The time limit is 10 seconds. The normal value of the backend is 15, that of the AI service 12 | The backend gives up too early | 15 seconds |
| 6 | `AI_SERVICE_API_KEY` is missing | The backend sends no key | Add it |
| 7 | The AI service is missing | No prediction after the start | Add it, without an open port. Needs a Dockerfile (Member 1) and decision 9 |

Possible lines for the backend. **Not tested, because Docker is missing here:**

```yaml
JWT_ACCESS_SECRET: ${JWT_ACCESS_SECRET:?set it in .env}
JWT_REFRESH_SECRET: ${JWT_REFRESH_SECRET:?set it in .env}
AI_PROVIDER: ${AI_PROVIDER:-fastapi}
AI_SERVICE_TIMEOUT_MS: ${AI_SERVICE_TIMEOUT_MS:-15000}
AI_SERVICE_API_KEY: ${AI_SERVICE_API_KEY:?set it in .env}
```

With these lines, the CI step `docker compose config` also needs test values. Otherwise it fails. Anyone who already used the default secrets must
change them.

## 3. CI today

| Job | Runs |
| --- | --- |
| Backend, app | Style, types, tests, build |
| AI service | Only a syntax check |
| Compose | Only whether the file can be read |

Proposal for the AI service. **Not yet run on GitHub:**

```yaml
ai-service-tests:
  name: AI Service Tests
  runs-on: ubuntu-latest
  steps:
    - uses: actions/checkout@v4
    - uses: actions/setup-python@v5
      with:
        python-version: "3.12"
        cache: pip
        cache-dependency-path: ai-service/requirements*.txt
    - run: pip install torch==2.15.0 torchvision==0.29.2 --index-url https://download.pytorch.org/whl/cpu
    - run: pip install -r ai-service/requirements-test.txt
    - run: python -m pytest -q -rs
      working-directory: ai-service
```

| What runs there | What does not |
| --- | --- |
| Rules, interface, knowledge base, advice, readings, risk, security, with small untrained models | Tests with the real models, because the model files are not in Git |
| | Tests with the real backend client. They need `npm ci` in `backend` in the same job |

**Do not put the model files into Git to change this.** Run the end-to-end test on a computer that has them, before each release.

## 4. A check that will fail

`npm run format:check` in the backend job reads all files. Five committed files in `src` and `tests` do not have the agreed format:

| File |
| --- |
| `src/errors/AppError.ts` |
| `src/integrations/ai/fastapi-ai.client.ts` |
| `src/services/ai.service.ts` |
| `tests/unit/ai-reliability-v2-fixes.test.ts` |
| `tests/unit/ai-reliability-v2.test.ts` |

We compared the committed text, so line endings of Windows are not the reason. Format them before the next pull request.

## 5. Before any release

| # | Point | Owner |
| --- | --- | --- |
| 1 | One person runs the service, another one allows the release (decision 9) | Project lead |
| 2 | B1, B2, B3 and B5 of [page 01](01_CURRENT_STATE_AND_BLOCKER_AUDIT.md) are solved | Both |
| 3 | The AI tests run in CI | Member 2 |
| 4 | Backup and a tried way back | Member 2 |
| 5 | Limits for speed (decision 8) | Project lead |
| 6 | Licence questions (decision 11) | Project lead |

The release workflow only stores build files today. It installs nothing, and that should stay so until these points are done.

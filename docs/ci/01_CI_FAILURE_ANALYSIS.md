# CI Failure Analysis (`#22`–`#25`)

## Summary

All four recent CI failures (`#22`, `#23`, `#24`, `#25`) failed **at GitHub Actions workflow parse/validation time before any job started** (`total_jobs: 0`). None of the frontend, backend, AI service, or Docker Compose jobs were executed in those runs.

The failure is caused solely by a workflow configuration typo introduced in commit `4db9864` (`.github/workflows/ci.yml`, line 167), where `actions/setup-python@v5` was accidentally shortened to `setup-python@v5`.

---

## 1. Exact Failing Step

- **Workflow file:** `.github/workflows/ci.yml`
- **Job / Step:** `ai-service-check` → `Setup Python` (Line `167`, Column `15`)
- **Failure stage:** GitHub Actions workflow YAML validation (pre-execution; `0` jobs created)

---

## 2. Actual Error Message

Observed verbatim on GitHub Actions runs `#25` (`50769060850`), `#24` (`50768840152`), `#23` (`50743948042`), and `#22` (`50743808587`):

```text
Invalid workflow file: .github/workflows/ci.yml#L1 (Line: 167, Col: 15): Expected format {org}/{repo}[/path] @ref . Actual 'setup-python@v5'
```

---

## 3. Root Cause & Commit Comparison

| Run | Commit | Branch | Status | Notes |
| --- | --- | --- | --- | --- |
| `#21` | `54d4b4c` | `main` | **success** | Last passing CI run (`backend-ci`, `frontend-ci`, `ai-service-check` all passed). Used `uses: actions/setup-python@v5`. |
| `#22` | `4db9864` | `ramit` | **failure** | **Regression introduced:** `git diff 54d4b4c 4db9864 -- .github/workflows/ci.yml` changed `uses: actions/setup-python@v5` to `uses: setup-python@v5`. |
| `#23` | `9052fb7` | `main` | **failure** | Merged PR #14 (`4db9864`) onto `main`, propagating the invalid `ci.yml`. |
| `#24` | `048d042` | `feature/fastapi-ai-inference-service` | **failure** | Branched with the broken `ci.yml`; Phase 1 ML/FastAPI changes did **not** cause the CI failure. |
| `#25` | `ffbb2a5` | `main` | **failure** | Merged PR #15 (`048d042`) onto `main` with the same broken `ci.yml`. *(Note: `CD` workflow `.github/workflows/cd.yml` passed on `#8` and `#9`.)* |

### Verification Against Checklist
1. **Frontend tests/build:** Not failing — never executed in `#22`–`#25`; passed in `#21` (`54d4b4c`).
2. **Backend tests/build/type checking:** Not failing — never executed in `#22`–`#25`; passed in `#21` (`54d4b4c`).
3. **Python AI service dependencies/tests:** Not executed in `#22`–`#25` because `ai-service-check` had the invalid `uses:` reference. (Note: `ci.yml` currently only runs `python -m compileall -q ai-service/app`, not `pytest`.)
4. **PostgreSQL or environment variables in CI:** Not reached in `#22`–`#25`. `.github/workflows/ci.yml` already defines `postgres:16-alpine`, `DATABASE_URL`, `JWT_ACCESS_SECRET`, and `JWT_REFRESH_SECRET` under `backend-ci`.
5. **Latest Phase 1 changes (`048d042` / `ffbb2a5`):** Did **not** introduce the CI failure; it originated in `4db9864`.
6. **Workflow configuration vs. application code:** 100% caused by workflow configuration (`.github/workflows/ci.yml` line 167).

---

## 4. Affected Module

- `.github/workflows/ci.yml` (specifically the `ai-service-check` job, which prevented the entire `CI` workflow from starting).

---

## 5. Recommended Minimal Fix

*(Not implemented per investigation-only instructions.)*

In `.github/workflows/ci.yml` at line 167, restore the `actions/` organization prefix:

```yaml
      - name: Setup Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"
```

---

## 6. Commands to Reproduce Locally

1. **Validate the workflow file** (using `actionlint` if installed, or inspect line 167):
   ```powershell
   Select-String -Path .github/workflows/ci.yml -Pattern "setup-python"
   ```
2. **Reproduce the AI service syntax check locally:**
   ```powershell
   python -m compileall -q ai-service/app
   ```
3. **Reproduce the Docker Compose config check locally:**
   ```powershell
   docker compose config | Out-Null
   ```
4. **Reproduce backend & frontend CI checks locally** (requires Node.js 24 and PostgreSQL for backend):
   ```powershell
   cd backend; npm ci; npm run format:check; npm run prisma:validate; npm run typecheck; npm run lint; npm test; npm run build
   cd ../frontend; npm ci; npm run lint; npm test; npm run build
   ```

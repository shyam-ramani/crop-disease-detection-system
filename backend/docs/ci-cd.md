# GitHub Actions CI/CD & Merge Conflict Prevention Guide

## 1. Workflows Implemented

- **CI ([`.github/workflows/ci.yml`](file:///Users/ramit/Desktop/CD%20Project/crop-disease-detection-system/.github/workflows/ci.yml)):** Runs automatically on every Pull Request to `main` and on pushes to `main`, `ramit`, and `feature/**`:
  1. `merge-check`: Checks `git merge-tree --write-tree origin/main HEAD` to catch merge conflicts early and warns if a PR branch is behind `origin/main`.
  2. `backend-ci`: Spins up a live PostgreSQL 16 service container and runs `format:check`, `prisma:validate`, `prisma:generate`, `prisma:migrate:deploy`, `prisma:seed`, `typecheck`, `lint`, `npm test`, `npm run build`, and a live server smoke test (`/api/v1/health` and `/api/v1/health/ready`).
  3. `frontend-ci`: Installs `frontend` dependencies, runs ESLint, and builds when Phase 1.10 entry assets exist.
  4. `ai-service-check`: Syntax-checks `ai-service/app` with `python -m compileall`.
- **CD ([`.github/workflows/cd.yml`](file:///Users/ramit/Desktop/CD%20Project/crop-disease-detection-system/.github/workflows/cd.yml)):** Runs on every push/merge into `main` to verify and package `backend/dist` + `backend/prisma` release artifacts (ready to connect to Docker/cloud deployment targets in Phase 1.12).
- **Team Boundaries ([`.github/CODEOWNERS`](file:///Users/ramit/Desktop/CD%20Project/crop-disease-detection-system/.github/CODEOWNERS)):** Assigns `/backend/`, `/frontend/`, and `/.github/` to `@ramit7707` (Member 2) and `/ai-service/` to `@shyam-ramani` (Member 1) to prevent overlapping edits.

---

## 2. How to Prevent Merge Conflicts on `main` (One-Time GitHub Settings)

CI workflows verify code quality and detect conflicts, while **GitHub Branch Protection Rules** enforce them before anyone can click Merge.

Because `shyam-ramani` is the repository owner/admin, ask `shyam-ramani` to enable these settings in **GitHub → Settings → Branches → Add branch protection rule** for `main`:

1. **Require a pull request before merging** (blocks direct pushes to `main`).
2. **Require status checks to pass before merging**:
   - Enable **"Require branches to be up to date before merging"** _(this forces PRs to sync with the latest `main` before merging, preventing stale-branch conflicts)_.
   - Select required checks:
     - `Merge Conflict & Base Sync Check`
     - `Backend CI (Lint, Types, Prisma, Tests, Build)`
     - `Frontend CI (Lint & Build Readiness)`
     - `AI Service Syntax Check`
3. **Require conversation resolution before merging** (recommended).

---

## 3. Daily Developer Workflow (Before Opening or Merging Any PR)

```bash
git checkout ramit
git fetch origin
git merge origin/main
# Resolve any conflict locally if shown, then run checks:
cd backend && npm run format:check && npm run typecheck && npm run lint && npm test && npm run build
git push origin ramit
```

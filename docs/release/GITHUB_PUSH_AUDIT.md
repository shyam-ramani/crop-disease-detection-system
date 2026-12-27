# GitHub push: audit and plan

For: Member 1, Member 2 and the project lead. Date: 27 December 2026.

**459 of 480 changed files are ready to push to `phase-2-field-validation`. 21 files stay on the computer, unchanged. No secret, model weight or
photo is included. Nothing goes to `main`.**

This page was written before the first commit. The result is in the [final report](GITHUB_PUSH_FINAL_REPORT.md).

## 1. State of Git

| Item | Value |
| --- | --- |
| Branch | `phase-2-field-validation` |
| Commit | `c7e66c8` |
| Remote | `https://github.com/shyam-ramani/crop-disease-detection-system.git` |
| Ahead of or behind the same branch on GitHub | 0 / 0, after a fresh `git fetch` |
| `origin/main` | One commit further (`de4ae88`). It only merges this branch and adds no content |
| Changed files | 20 changed, 460 new, 0 staged |
| Stash and own hooks | None |

**The repository is public.** Everything pushed can be read by anyone, and copies may remain even if it is deleted later. This decided several of the
cases in section 4.

Earlier work, up to `c7e66c8`, is already on GitHub and was not touched.

## 2. Who owns the files

| Owner | Files |
| --- | --- |
| Member 1 | All 480: AI service, `ml/`, and documents |
| Member 2 | None. Nothing changed in `backend/` or `frontend/` |
| Shared | None. No change in Docker, CI or the database |

## 3. Categories

| Category | Files | Decision |
| --- | ---: | --- |
| A. Ready to push (code, tests, data tables, results) | 249 | Commit |
| B. Ready documentation | 191 | Commit |
| C. Needs review | 12 | Hold back |
| D. Experimental | 19 | Commit, with a reason (section 5) |
| E. Generated or temporary | 4 | Hold back |
| F. Sensitive or unsafe to publish | 5 | Hold back |
| G. Existing work of the team | 0 | None found |

Git already ignores caches, virtual environments, `.env`, model weights, photos, and the output of the training pipeline and of the staging trial.

## 4. Files held back

| Files | Category | Reason |
| --- | --- | --- |
| `docs/FINAL_PROJECT_STATUS_AUDIT.md`, `docs/FINAL_SOFTWARE_REMAINING_ROADMAP.md`, `docs/TEAM_WORK_DASHBOARD.md` | C | Status pages of the user, not approved for a commit. They describe an older state, and two hold paths of a personal computer |
| `docs/agricultural-intelligence/commercial-readiness/` (9 files) | C | Open questions about licences and the law. The project lead should decide if they become public |
| `ml/experiments/e6_field_collection/build_leaf_spot_review.py` and its test | F | Name photos of a planned blinded review. Reviewers must not see this |
| `docs/ai-reliability/phase-1-remaining-validation/02_REAL_NON_PLANT_VALIDATION_READINESS.md` and `05_EARLY_LEAF_SPOT_EXPERT_REVIEW.md` | F | Same reason. They also show model answers |
| `ml/evaluation/staging_trial_groundnut_rejections.csv` | F | Model answers for single photos. Same reason |
| `docs/integration-resolution/e2e/screens/` (4 pictures) | E | Made by a test run. They show a leaf photo from a dataset with an open licence question |

### Links that will not work on GitHub

**36 of 842 links between the pages point to these files.** They are on 24 pages and work only on the computer of Member 1. We left them as they are,
because the pages are finished reports.

## 5. Included, but please read

| Files | Why they are included |
| --- | --- |
| `ml/experiments/e7_missing_diseases/` (19 files) | The training pipeline and its tests import this code. It holds code, file lists and results, no photos and no weights. The two trial models are for research only, not approved, and the AI service cannot load them |
| `docs/integration-resolution/proposals/` (4 patches, 3 SQL files) | Proposals for review. **None is applied.** `member2-held-back-results.patch` is the old version. Use `rev2` |
| `docs/integration-resolution/` pages 05 and 17 | They name gaps in access rights and photo privacy that are still open. The code itself is already public. Please close them before real users get access |
| `docs/agricultural-intelligence/phase-3-approvals/BLINDED_EXPERT_TRIAL_PACKAGE.md` | Describes the method only. It holds no answers, but reviewers should still not be sent to it. A test needs it |

## 6. Checks before the commit

| Check | Result |
| --- | --- |
| Passwords, keys, tokens | None. Two hits are made-up test values |
| Emails, phone numbers, coordinates, names of farmers or experts | Only made-up test values |
| Photos, weights, databases, logs, `.env` | None |
| Largest file | 194 KB |
| 52 model and data files, 32 backup files | Checksums unchanged |
| Default model | V1. V2 is off |
| Upload limit | Not changed |
| Knowledge base | 38 entries, 0 approved, no reviewer entered |
| Field data | None. No claim that field validation in Gujarat took place |

## 7. Tests of the files to be pushed

We tested a separate copy that holds only the files to be pushed, plus the model files that Git ignores.

| Tests | Passed | Skipped | Failed |
| --- | ---: | ---: | ---: |
| AI service | 915 | 18 | 0 |
| Knowledge base and field tools | 223 | 0 | 0 |
| Training pipeline | 177 | 0 | 0 |
| Field validation | 456 | 0 | 0 |
| Experiments | 73 | 0 | 0 |
| Backend, in the project folder | 127 | 0 | 0 |
| Frontend, in the project folder | 7 | 0 | 0 |

- 15 of the 18 skipped tests need the installed packages of the backend and 1 needs a camera photo dataset. The copy has neither. In the project folder
  all 16 ran and passed. The other 2 need a graphics card and special rights in Windows, so they are skipped there too.
- One test of the field tools failed at first, because the copy was not a Git folder. After `git init` in the copy it passed.
- The held-back test file has 4 tests. That is why this number is 223 and not 227.

## 8. Commits

| # | Content | Files |
| ---: | --- | ---: |
| 1 | Agricultural knowledge base | 72 |
| 2 | AI reliability and safety | 79 |
| 3 | Knowledge API and recommendation engine | 26 |
| 4 | Environmental intelligence | 17 |
| 5 | Disease risk scoring | 17 |
| 6 | Model evaluation, staging trials and experiments | 63 |
| 7 | Training pipeline | 41 |
| 8 | Field validation in Gujarat, preparation | 88 |
| 9 | AI API integration readiness | 18 |
| 10 | Integration between members, documents and tests | 38 |
| 11 | This page | 1 |
| 12 | Final report, after the push | 1 |

`ai-service/app/main.py` belongs to commits 2 to 5. Each of them adds only its own part, so the service can start at every step. We tested commits
1 to 5 one by one with the tests that belong to them.

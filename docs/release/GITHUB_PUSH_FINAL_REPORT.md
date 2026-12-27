# GitHub push: final report

For: Member 1, Member 2 and the project lead. Date: 27 December 2026.

**Status: `PUSH_SUCCESSFUL`. 459 finished files and the audit page are on GitHub, in the branch `phase-2-field-validation`. Nothing was merged into
`main` and nothing was deployed. This is not a release for production.**

The [audit page](GITHUB_PUSH_AUDIT.md) explains how the files were chosen.

## 1. Git before and after

| Item | Before | After |
| --- | --- | --- |
| Last commit | `c7e66c8` | `69004a0`, then the commit with this report |
| Changed and new files | 480 | 21, all held back on purpose |
| Ahead of or behind GitHub | 0 / 0 | 0 / 0 |
| `main` on GitHub | `de4ae88` | `de4ae88` |

- Repository: `https://github.com/shyam-ramani/crop-disease-detection-system.git` (public)
- Branch here and on GitHub: `phase-2-field-validation`
- Normal push. No force, no changed history, no stash, nothing deleted

## 2. Commits

| Commit | Message | Files |
| --- | --- | ---: |
| `34a4e27` | feat(knowledge): add agricultural knowledge base with sources and validation | 72 |
| `2f842f5` | feat(ai): harden inference reliability and photo safety | 79 |
| `42ce1d6` | feat(ai): add knowledge API and recommendation engine | 27 |
| `7f0ef40` | feat(ai): add environmental intelligence assessment | 18 |
| `6e04da8` | feat(ai): add disease risk scoring | 18 |
| `ccd692f` | feat(ml): add model evaluation, staging trials and research experiments | 63 |
| `e2547b4` | feat(ml): add automated training pipeline with approval gates | 41 |
| `7e5760f` | feat(field): prepare Gujarat field and expert validation | 88 |
| `7740204` | test(ai): add API contract and integration readiness checks | 18 |
| `3613825` | docs(integration): add cross-member blocker resolution and end-to-end tests | 38 |
| `69004a0` | docs(release): add GitHub push audit | 1 |

A last commit adds this report. It cannot name its own number. To see every file: `git diff --stat c7e66c8 69004a0`.

## 3. Files left out

All 21 are unchanged on the computer of Member 1 and are not on GitHub.

| Files | Number | Reason |
| --- | ---: | --- |
| Three status pages directly in `docs/` | 3 | Not approved for a commit, older state |
| `docs/agricultural-intelligence/commercial-readiness/` | 9 | Open legal and licence questions |
| Script, test, two pages and one table about photos for a blinded review | 5 | Would show reviewers the answers |
| `docs/integration-resolution/e2e/screens/` | 4 | Generated pictures with a photo of unclear licence |

**So 36 links on 24 pages do not work on GitHub.**

## 4. Tests

| Tests | Passed | Skipped | Failed |
| --- | ---: | ---: | ---: |
| AI service, copy of the pushed files with the models | 915 | 18 | 0 |
| Knowledge base and field tools | 223 | 0 | 0 |
| Training pipeline | 177 | 0 | 0 |
| Field validation | 456 | 0 | 0 |
| Experiments | 73 | 0 | 0 |
| Backend | 127 | 0 | 0 |
| Frontend | 7 | 0 | 0 |
| **Total** | **1,978** | **18** | **0** |

16 of the 18 skipped tests ran and passed in the project folder. The other 2 need a graphics card and special rights in Windows.

After the push we also cloned the branch from GitHub, without model files:

| Tests in the new clone | Passed | Skipped | Failed |
| --- | ---: | ---: | ---: |
| AI service | 897 | 36 | 0 |
| Knowledge base and field tools, Linux line endings | 223 | 0 | 0 |
| Knowledge base and field tools, Windows line endings | 222 | 0 | **1** |

**Known problem:** `test_published_registers_are_up_to_date` fails in a new clone on Windows if Git changes the line endings (`core.autocrlf=true`). The
content is correct. The test compares CSV files character by character. Until this is fixed, clone with
`git clone -c core.autocrlf=false <address>`. A small `.gitattributes` file would solve it for good. We did not add it, because this task was only
about pushing finished work.

## 5. Security and privacy

| Check | Result |
| --- | --- |
| Passwords, keys, tokens, `.env` | None pushed |
| Real farmers, experts, places or private photos | None pushed |
| Model weights, databases, logs | None pushed |
| Held-back files in the new clone | None found |

Two pages about integration (05 and 17) name open gaps in access rights and photo privacy. The repository is public, so please close them before real
users get access.

## 6. Models

| Check | Result |
| --- | --- |
| 52 model and data files, 32 backup files | Checksums unchanged |
| Default | V1 |
| V2 | Off |
| Thresholds and model registry | Not changed |
| Experimental models | Not approved, cannot be loaded by the AI service |

## 7. Still open

| Who | What |
| --- | --- |
| Member 2 | Review the two patches `member2-held-back-results-rev2.patch` and `member2-trace-photo-privacy-access-log.patch`. **Neither is applied** |
| Member 2 | Without the first patch the app can still show an uncertain result like a certain one |
| Project lead | The four [decisions](../integration-resolution/12_FINAL_PROJECT_DECISIONS.md). None has been made |
| Project lead | May the 9 pages about commercial use become public? |
| Experts | Review of the 38 knowledge entries. None is approved |
| Later | Field validation in Gujarat. It has not taken place |

Member 2 should review this branch before anyone merges it into `main`.

# Bringing both branches together

For: Member 2 and the project lead. Date: 27 December 2026.

**A combined version exists in a separate copy, and all its tests pass: 1,466 passed, 3 skipped, 0 failed. The advisory chain passed 35 of 35 checks, devices and
migrations 33 of 33, and the general run 70 of 78. The 8 open points are known and wait for decisions.**

**Important: the branch of Member 2 is already in `main`** (pull requests 25 and 26, 27 December, 15:37 and 15:52). `main` therefore has the device work, but **not** the safety rules.
A backend from `main` can show an uncertain result as a disease. Please do not deploy from `main` until the safety rules are in it.

This is a candidate for review. It is not approved for production, and no advice reaches a farmer.

## 1. The branches

| Branch | Commit | State |
| --- | --- | --- |
| `phase-2-field-validation` (Member 1) | `8a02fed46a22e5f49b6e3412f05d40acb2a2f508` | Plus uncommitted work: 27 changed files and the new files |
| `feat/ai-iot-foundation` (Member 2) | `b6d7100c424a36876e865e00dfb1d214fb769463` | Contains `feat/stabilization-security-storage` (`8a36424`) |
| `main` | `d7f02d68c62565647d3f017c8b6c0fb865f4f476` | Same content as the branch of Member 2 |

The branch of Member 2 starts after `8a02fed`, so no committed work of Member 1 is missing in it. Member 2 changed 46 files, in `backend/` and `docs/iot/`. The conflicts come only from the **uncommitted** work of Member 1.

The copy is a separate clone. A Git worktree was not used, because it writes into the `.git` folder of the original. In the clone, the files of Member 1 were laid over `b6d7100`. Nothing was committed there.

## 2. The four conflicts

| File | Member 1 | Member 2 | Combined | Why nothing is lost |
| --- | --- | --- | --- | --- |
| `backend/.env.example` | Switches for advisory and disease texts, both off | New title and settings for photo storage | Both blocks | Different settings. They only stand next to each other |
| `backend/src/config/logger.ts` | Hides the advisory key | Hides the device secret and password hash | All entries | A list. Order does not matter |
| `backend/src/integrations/ai/fastapi-ai.client.ts` | No name if not accepted. Other crop is an error. Real model version | New attempts, pause after many failures, request ID, one place for error texts | Error handling of Member 2, checks of Member 1 on the answer | Member 2 changed how the call is made, Member 1 how the answer is read |
| `backend/src/repositories/prediction.repository.ts` | Search and numbers count only results that may be shown | Search by request key | Both | Two separate functions at the same place |

## 3. One conflict that Git did not show

Member 2 added a request key: the same key returns the stored prediction. In the merged code this happened **before** the crop check and without comparing the photo.
The real run showed:

- The same key with **another photo** returned the disease of the first photo.
- The same key with a crop that contradicts the field was accepted.

The app does not send such a key yet, but the interface accepts it. The candidate now compares photo, farm, field and crop. If one is different, the answer is 409 and shows no result.
A true repeat still works as Member 2 planned: one prediction, one call of the AI. **Member 2 should review this change** in `prediction.service.ts`. Seven tests cover it.

Two tests were adapted, none was weakened:

| Test | Why |
| --- | --- |
| `ai-reliability-hardening.test.ts` (Member 2) | Its made-up AI answer had no status, so it was held back. It now has the two fields that the real service sends |
| `test_backend_contract.py` (Member 1) | Expected the old wording for "circuit breaker is open". The behaviour is the same |

## 4. Files of the candidate

Compared with `main`: 24 files in `backend/`, 7 in `frontend/`, and the AI service, ML and document files of Member 1, which Member 2 did not touch.

| Patch | Content |
| --- | --- |
| [reconciled-1](proposals/reconciled-1-backend-frontend-on-main.patch) | All of `backend/` and `frontend/`, for `main` at `d7f02d6` |
| [reconciled-2](proposals/reconciled-2-ai-service-tests.patch) | Contract test and the new run for devices, on top of the files of Member 1 |

On a fresh copy of `main`, both patches and the files of Member 1 gave exactly the candidate.

## 5. Prediction safety

| Rule | Result in the candidate |
| --- | --- |
| Uncertain results never appear as a disease | Passed: backend, app and real run |
| Only accepted results show name and percentage | Passed |
| Unknown, held-back, failed and review-required stay different | Passed: each has its own label |
| Crop choice check | Active, now also for repeated requests |
| Repeated held-back result | Still held back |
| Audit table holds no disease name | Passed |
| V1 is the default, V2 off, V3 research only | Unchanged |

The crop choice check compares entries. It does not recognise the plant on the photo.

## 6. Tests

| Suite | Passed | Failed | Skipped |
| --- | ---: | ---: | ---: |
| Backend, with safety, advisory, device and audit tests | 205 | 0 | 0 |
| Frontend | 25 | 0 | 0 |
| AI service, with contract and advisory security tests | 1,236 | 0 | 3 |
| **Total** | **1,466** | **0** | **3** |

- Skipped: no right to create links, no CUDA, and the camera photos of the dataset, which were not copied. The last test passes in the original folder.
- Types, lint, format check, Prisma check and the build of backend and app: no errors.
- The ML and knowledge base suites were not repeated. Their files are the same as in the original folder, where 953 tests passed today ([document 24](24_APPROVED_INTEGRATION_EXECUTION_REPORT.md)).
- First runs had two failures, both explained in section 3.

| Run with the real app, backend, PostgreSQL and made-up users | Passed |
| --- | --- |
| [Advisory chain](e2e/candidate_advisory_chain_results.json) | 35 of 35 |
| [Devices, repeated requests, migrations](e2e/candidate_iot_results.json) | 33 of 33 |
| [General](e2e/candidate_general_results.json) | 70 of 78, before 68. The request ID of Member 2 closes two points |
| [General with proposals 1 and 2](e2e/candidate_with_proposals_results.json) | 76 of 78 |

## 7. Security

| Area | Checked |
| --- | --- |
| Advisory | Wrong, missing, old or repeated signature refused. Predictions and farms of others refused. Off by default. 3 drafts, 0 passed on |
| Devices | Only the owner registers, changes or switches off. An administrator only reads. Agronomists and other farmers get 403 |
| Device secrets | Shown once, stored as a hash. Old, expired and withdrawn secrets refused. Not in the log or audit table |
| Separation | A device secret opens no farm, prediction or advisory. A farmer login cannot act as a device |
| Advisory and sensors | The advisory does not read device or sensor data |

Found by reading the code of Member 2, not changed:

| Finding | Suggestion |
| --- | --- |
| Devices and farmers share one limit of 100 calls in 15 minutes for each internet address. Seven devices with one call a minute could block the farmer in the same network | Own limit for devices |
| `cleanupOrphanedLocalImages` deletes every file that the database does not know. With a wrong database, it would delete all photos. Nothing calls it today | First only list the files, and skip new ones |

## 8. Farming content

All 23 advisory steps keep the status "expert review". Nothing was approved. These values are missing in the database and are not guessed:

| Missing | Effect |
| --- | --- |
| State, district | No local advice, no weather |
| Crop stage | Named as missing |
| Soil test values | No soil step. A sensor for soil pH is **not** a soil test |
| Consent for weather | No weather is looked up |

The migrations of Member 2 do not add these fields.

## 9. Decisions and blockers

| Open | Who |
| --- | --- |
| Review of the candidate, first the new comparison in section 3 | Member 2 |
| [Five security decisions](proposals/remaining_security_decisions.md): key, photo privacy, same photo, agronomists, migrations | Project lead, Member 2 |
| The backend container runs the migrations of Member 2 at every start. Approval before the first deployment | Project lead |
| Expert for the 23 steps, Gujarati review, field test | Project lead |
| V1 names a disease on many photos of the wrong crop | Member 1 |

The 8 open points of the general run: AI service without a key (3), access log (2), photo privacy (1), same photo twice (1), agronomist (1).

## 10. Originals

| Checked | Result |
| --- | --- |
| Branches of both members | Same commits as at the start |
| Uncommitted work of Member 1 | Every file from the start has the same checksum. New are only this report, the decision paper, 3 patches and 4 result files |
| Real database, `.env` files | Not opened. Migrations ran only on temporary databases, which were deleted |
| Commit, push, merge, deployment, training, download, hardware | None |

## 11. Next step

**Bring the safety rules into `main` before anything else is built on it or deployed from it.**

1. Member 2 reviews `reconciled-1`, first `prediction.service.ts` and `fastapi-ai.client.ts`.
2. Member 1 makes a new branch from `main`, adds the own files and applies both patches:

```bash
git apply docs/agentic-advisory/proposals/reconciled-1-backend-frontend-on-main.patch
git apply docs/agentic-advisory/proposals/reconciled-2-ai-service-tests.patch
```

3. Run `npm ci` and `npm run prisma:generate` in `backend/`, then all tests again.
4. Open a pull request to `main`. Member 2 approves it. If `main` has changed by then, check the patches again.

The advisory stays off in this step.

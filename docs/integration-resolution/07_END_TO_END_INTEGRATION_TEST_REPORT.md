# Integration — End-to-end test

For: Member 1, Member 2 and the project lead. Date: 27 December 2026.

**In the project as it is today, 34 of 68 checks pass and 34 show a gap. With both proposed patches in a separate copy, 63 pass and 5 gaps remain. The
patches are not applied, so only the first number describes the project.**

## 1. At a glance

| Item | Answer |
| --- | --- |
| Findings | The chain works. Safety, access and advice do not yet |
| Evidence | [Today](e2e/results_today.json), [with both proposals](e2e/results_with_both_proposals.json) |
| Owner | Test program: Member 1. Gaps: mostly Member 2 |
| Required action | Apply the patches after agreement, then run the test again |
| Implementation status | Test program finished |
| Test evidence | This page |
| Remaining blockers | Sections 3 and 4 |
| Approval status | None needed for the test. None received for the patches |

## 2. How it is tested

```
app in a browser -> backend -> AI service with V1
                      |
                  PostgreSQL
```

Everything is the real program: the built app in Edge, the backend in production mode, the migrations, and the AI service with the V1 models. The
program starts its own database in a temporary folder and deletes it at the end. **Your database, your uploads and your `.env` are not used.**

For cases that V1 cannot give on demand, a small helper stands between backend and AI service and sends one of the
[21 prepared answers](contracts/display-rule-cases.json). Users, places, scores and sensor values are made up. The photos are committed test photos.

```powershell
.\ai-service\venv\Scripts\python.exe ai-service\tests\e2e\run_e2e.py --out results.json
```

It takes about 30 seconds and needs Node.js, PostgreSQL 16, Edge and the model files. It ends with an error as long as one gap exists.

## 3. Results

| Topic | Today: passed / gaps | With both proposals |
| --- | --- | --- |
| Login to stored prediction, with real V1 | 5 / 0 | 5 / 0 |
| Request ID | 0 / 1 | 0 / 1 |
| Key | 2 / 3 | 5 / 0 |
| Advice | 1 / 3 | 4 / 0 |
| Made-up sensor messages | 4 / 0 | 4 / 0 |
| Held-back results, backend | 8 / 16 | 24 / 0 |
| No secrets in logs | 2 / 0 | 2 / 0 |
| Failures | 3 / 1 | 3 / 1 |
| Access | 4 / 2 | 4 / 2 |
| Photo data | 1 / 1 | 1 / 1 |
| Pages of the app | 0 / 7 | 7 / 0 |
| Proposed database fields | 4 / 0 | 4 / 0 |
| **Total** | **34 / 34** | **63 / 5** |

## 4. The five gaps that remain with both proposals

| Gap | Owner | Needs |
| --- | --- | --- |
| The request ID does not reach the AI service | Member 2 | One more header |
| The same photo twice: the older prediction loses its photo | Member 2 | New table, [page 02](02_DATABASE_AND_API_COMPATIBILITY.md) |
| An agronomist opens everything | Member 2 | Decision 15 |
| Access by an administrator is not written down | Member 2 | New table |
| Photos keep place and camera name | Member 2 | [Page 05](05_AUTHORIZATION_AND_IMAGE_PRIVACY_AUDIT.md) |

## 5. What a farmer sees

The answer in this example is "low confidence". Status and message come from the AI service in both pictures. The score is made up.

| Today | With the proposal |
| --- | --- |
| ![Today: Healthy with 41 percent](e2e/screens/low_confidence_healthy_today.png) | ![Proposal: no reliable result](e2e/screens/low_confidence_healthy_with_proposal.png) |
| [Blurred photo, today](e2e/screens/poor_photo_today.png) | [Blurred photo, with the proposal](e2e/screens/poor_photo_with_proposal.png) |

## 6. If something fails

| Case | User gets | Stored |
| --- | --- | --- |
| AI service too slow (limit in the test: 3 seconds) | `504` after 3.1 seconds | Nothing |
| AI service not there | `503` after 0.1 seconds | Nothing |
| AI service answers `401` or `500` | `502` | Nothing |
| Answer is not readable or has no class | `502` | Nothing |
| Database fails after the prediction | `500` without internal details | Nothing |
| Damaged photo, unsupported crop | `400` | Nothing |
| Answer for another crop | **`201`, a false result** | **One prediction** (gap, solved in the patch) |

## 7. Other tests

| Part | Result |
| --- | --- |
| AI service, whole test suite | 928 passed, 2 skipped, none failed |
| Backend | 127 passed |
| App | 7 passed |

Skipped: one test needs a graphics card, one needs special Windows rights. The backend and app tests do not notice the gaps, because none of them checks
`prediction_status`.

## 8. What this does not show

- Whether a prediction is right in a field in Gujarat. No field data exists.
- How it runs in containers, on Linux or for many users. Docker is missing here.
- Whether the backend resists an attack. This was not a security test by a specialist.
- Real sensors. All messages were made up.

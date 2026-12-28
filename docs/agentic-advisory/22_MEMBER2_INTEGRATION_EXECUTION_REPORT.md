# Connecting the backend with the advisory

For: Member 2 and the project lead. Date: 27 December 2026.

**The connection is written as a patch and works in a separate copy: 35 of 35 checks passed with the real app, backend, PostgreSQL, V1 and advisory. It is not
part of the project. It is off by default, and even switched on it gives a farmer no step, because no expert has approved one.**

It needs the agreement of Member 2 and decision 9 of the [project lead](19_PROJECT_LEAD_DECISIONS_REQUIRED.md). [Revision 3](20_P0_PREDICTION_SAFETY_PATCH_REPORT.md) must be applied before.

## 1. What the patch does

[member2-advisory-connection.patch](proposals/member2-advisory-connection.patch) adds `POST /api/v1/predictions/:id/advisory`. The browser sends only the ID of the prediction.

| Step | Check | If not |
| --- | --- | --- |
| 1 | Is the advisory switched on? | 404, nothing is read |
| 2 | Signed in, at most 6 calls a minute | 401, 429 |
| 3 | Does the prediction exist? | 404 |
| 4 | Does it belong to this farmer? Also refused for agronomists and administrators | 403 |
| 5 | Is it finished, from the real model, and `ACCEPTED`? | No call. Message only |
| 6 | Does its farm exist and belong to this farmer? | No call, or 403 |
| 7 | Does the crop of the field fit? | No call |
| 8 | **Only now:** sign and send | |
| 9 | Does the answer follow contract 2.0, for the same prediction, crop and version? | 502 |
| 10 | Is it released for farmers? In contract 2.0 always no | Status and message only. Steps are dropped |

| Topic | How |
| --- | --- |
| Values of the prediction | From the database: class, confidence, status, date, version. A body of the browser is ignored |
| Signature | HMAC-SHA256 with a new one-time value for each call. Gives the same result as the test value of the contract |
| 409 | Asked once more with a new one-time value, then given up |
| Time limit | 12 s for both tries together, then 504 |
| Any other failure | 503 or 429 without details. There is never replacement advice |
| Settings | `AGENTIC_ADVISORY_ENABLED=false`. If it is on, the backend starts only with a key of at least 32 characters that is used for nothing else |
| Log | Only request ID, prediction ID and the number of the error |

**The app was not changed.** No page calls the new address, so nothing can reach a farmer by mistake.

Before the patch can be used, `ai-service/` and `docs/agentic-advisory/contracts/` have to be committed. They are not in Git yet, and one test of the patch reads the examples.

## 2. Farm data

| Field | Contract | Stored today? | Sent today |
| --- | --- | --- | --- |
| Farmer ID, farm ID | **Required** | Yes | Yes |
| Crop | **Required** | Yes, in the AI answer | Yes |
| Prediction date, model version | **Required for steps** | Yes | Yes |
| Soil type | Optional, shown only | Yes, free text | Only if it is a short plain text |
| State | Optional. Without it: a warning that the steps are for Gujarat | **No** | No |
| District | Optional. Needed for weather | **No** | No |
| Crop stage | Optional. Tells which step is useful now | **No** | No |
| Soil test with unit, source and date | Optional. Needed for fertiliser steps | **No** | No |
| Language | Optional | User language exists | Always English, because nobody has read the Gujarati texts |
| Consent for weather | Optional | **No** | Always "no" |
| Village, coordinates, name, email | **Not allowed** | | Never |

The minimum is farmer, farm, crop and prediction. The advisory works with it, but says little about the farm.

**Nothing is guessed.** In the real run, with no soil test, every soil value came back as missing, there was no soil step, and state, district and stage were named as missing.

No database change was made. The [proposal for new fields](proposals/schema_proposal.md) needs decision 8 and Member 2.

## 3. Security

| Rule | Proof |
| --- | --- |
| Wrong key, changed body, no signature | 401 in the real run |
| Signature older than 5 minutes | 401 |
| The same request twice | 409 |
| Signed, but for somebody else's prediction | 403 from the AI service |
| Prediction or farm of somebody else | 403 from the backend, nothing sent |
| Key in the app, in a log or in an error | Searched in the built app and both logs: not found |
| Farm data in a log | Not found |
| Failure of a service | Error, no advice |
| Off by default | 404 in the real run without a setting |

No safety rule of the AI service was changed for this.

**Known limits:** the memory of used one-time values and the limit for each farmer count for one process only. Several processes need a shared store. Between two
machines the call needs https, and the patch does not enforce this.

## 4. Before it is switched on, even for a test

| # | Blocker | Who |
| --- | --- | --- |
| 1 | Revision 3 is not applied | Member 2 |
| 2 | May the backend call the advisory? (decision 9) | Project lead |
| 3 | Review of this patch | Member 2 |
| 4 | The AI service part is not committed | Member 1 |
| 5 | How the key gets onto both servers | Member 2 |

Before farmers see a step, an expert has to approve each one, a field test is needed, and contract and patch have to change on purpose.

## 5. Try it

```powershell
cd ai-service
.\venv\Scripts\python.exe tests\e2e\run_advisory_e2e.py --backend <changed copy>\backend --frontend <changed copy>\frontend
```

It makes its own database, users and key, calls no outside service, and deletes everything at the end. Results of today: [advisory_chain_results.json](e2e/advisory_chain_results.json).

**Way back:** set `AGENTIC_ADVISORY_ENABLED=false`, or take the patch out with `git apply -R`. No data has to be changed.

## 6. Answer of Member 2

| Question | Answer | Date |
| --- | --- | --- |
| Is the patch acceptable as it is? | | |
| Is 6 calls a minute right? | | |

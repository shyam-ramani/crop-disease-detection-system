# Phase 10 — Behaviour when something fails

For: Member 1 and Member 2. Date: 27 December 2026.

**In the AI service, every failure we tried gives a clear answer and never a made-up result. A failed part does not stop the others. In the
application, two situations still look like a normal result: a poor photo and an uncertain label.**

"Tested" means that an automatic test creates this failure. The tests ran in Phase 10. No limit and no decision rule was changed.

## 1. AI service

| # | Situation | Answer | Tested |
| --- | --- | --- | --- |
| 1 | Service not running | Backend answers `503` | Yes, with the backend's own client |
| 2 | One model missing or damaged | `503 MODEL_UNAVAILABLE` for this crop. The other crop, advice, readings and risk go on | Yes |
| 3 | List of models damaged | No model is loaded. `/ready` is `503` | Yes |
| 4 | Wrong setting at the start | The service does not start | Yes |
| 5 | Empty, damaged or cut-off photo | `400` with a precise code | Yes |
| 6 | Other format, too large | `415`, `413` | Yes |
| 7 | Unsupported crop | `404 UNSUPPORTED_CROP` | Yes |
| 8 | Photo of the wrong crop | V1: **not noticed**, names a disease. V2: rejected, but V2 is off | Yes |
| 9 | Unknown disease | V1: **not noticed**. V2: some are rejected | Yes |
| 10 | Low confidence | `200`, status `LOW_CONFIDENCE` or `AMBIGUOUS`, no name to display, no advice | Yes |
| 11 | Poor photo | `200`, `REVIEW_REQUIRED`, text says what is wrong | Yes |
| 12 | Calculation too slow | `504` after 12 seconds. Waiting calls give up without starting. The next call works again | Yes |
| 13 | Memory full | `503 INSUFFICIENT_MEMORY`. The photo is not blamed | Yes, simulated |
| 14 | Model gives nonsense | `500 INVALID_MODEL_OUTPUT`, no result | Yes |
| 15 | Knowledge base missing | Prediction works. Readings are checked, but not described. Advice and risk give `503` | Yes |
| 16 | Knowledge base not approved | No advice, safe text | Yes, for all 18 classes |
| 17 | Farm without a state | Advice: a note. Risk: nothing is compared | Yes |
| 18 | Reading missing, old, impossible, contradictory or without calibration | `200` with a state for each reading. Never used for a comparison | Yes, 13 kinds of message |
| 19 | Same photo twice | Two predictions with the same result and different IDs | Yes |
| 20 | Same advice request twice | Same ID | Yes |

## 2. The two questions of the task

| Question | Answer |
| --- | --- |
| Does failed advice damage a valid prediction? | **No.** They are two separate calls, and the AI service keeps nothing. The backend must save the prediction first ([step 7](07_MEMBER_2_INTEGRATION_HANDOFF.md#3-the-14-steps)) |
| Can a sensor fault silently become a disease risk? | **No.** Missing, impossible, faulty and uncalibrated readings gave "not compared" for every disease, and `risk_category` stayed `NOT_AVAILABLE` |

## 3. Between backend and AI service

| Situation | Today | Better |
| --- | --- | --- |
| AI service slow | The code waits 15 seconds, Compose only 10. With 10, the backend gives up while the AI service still works | 15 seconds in both |
| Broken or strange answer | `502`, nothing is saved | Good |
| Answer for the other crop | Accepted and saved | `502` |
| `401` from the AI service | `502`. This will matter when a key is checked | A message for the team, not for the farmer |
| Several failures | V2 path pauses for 30 seconds after five failures. V1 path does not | Same rule for both |
| Failed prediction | Error for the user, no record | Save as `FAILED`, without a disease |
| User taps twice | Two predictions. The older one loses its photo (read from the code) | Same photo and crop within a short time: return the first result |
| Backend repeats a call | It does not repeat. Good | Repeat once at most, and only for `503` and `504` |
| Database fails after the prediction | The result is lost, the user gets an error | Accept, or save before the call as `PENDING` |

## 4. In the app

| Situation | The farmer sees today |
| --- | --- |
| AI service off or slow | "Please try again later." Good |
| File too large or wrong | A clear text. Good |
| **Uncertain result** | A warning, but also the name, "Disease Detected" or "Healthy", the top 3 and steps for this disease |
| **Poor photo** | The same warning about low confidence, not the real reason |
| Severity not known | "Unavailable". On the start page a red "NONE" |

## 5. Known limits

| Limit | Meaning |
| --- | --- |
| A running calculation cannot be stopped | After a `504` it goes on in the background. The next photo waits for it |
| One photo at a time | With many users, the wait grows ([measurement](05_PERFORMANCE_AND_RESOURCE_READINESS.md)) |
| `/ready` does not report a missing knowledge base | Watch for `KNOWLEDGE_UNAVAILABLE`, or ask `/v1/knowledge` |
| Counters are lost at a restart | Monitoring must collect them regularly |

Not tried: real shortage of memory, hours of load, loss of the network in the middle of a photo, and several copies of the service side by side.

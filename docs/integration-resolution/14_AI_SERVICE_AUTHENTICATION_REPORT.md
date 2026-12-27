# Integration — Key check of the AI service

For: Member 1, Member 2 and the project lead. Date: 27 December 2026.

**Not switched on. Decision 2 is open, so the AI service still answers every caller. The check is written and tested. A key alone is not complete
protection.**

| Item | Answer |
| --- | --- |
| Owner | Member 1: check. Member 2: key in the backend, network |
| File | [member1-service-key.patch](proposals/member1-service-key.patch), unchanged since the last report |
| Design, key change, way back | [Page 04](04_AI_SERVICE_AUTHENTICATION_DESIGN.md) |
| State | Not applied |

## 1. Review of the patch

| Question | Answer |
| --- | --- |
| Which paths are protected? | All except `/health` and `/ready` |
| What does `/health` tell a stranger? | Names of crops, processor type, and whether models are loaded. No path, no version of a file |
| Can the key reach the log or an answer? | No |
| Can a forged address or a request ID get around it? | No, both were tried |
| Does it change predictions? | No |
| What happens without a key in the settings? | With `AI_REQUIRE_API_KEY=true` the service does not start |

## 2. Results

| Call | Today | With the patch |
| --- | --- | --- |
| No key | `200` | `401` |
| Wrong key | `200` | `401` |
| Empty key | `200` | `401` |
| Correct key, from the real backend | `200` | `200` |
| `/health` without a key | `200` | `200` |

The key was not found in the log of either service. If the AI service refuses the backend, the user gets an error (`502`) and nothing is stored.

## 3. Is the key safe in the backend?

| Check | Result |
| --- | --- |
| The backend reads it from its environment | Yes, `AI_SERVICE_API_KEY` |
| The app could contain it | No. No file in `frontend/src` names it, and the app never calls the AI service directly |
| Compose passes it on | **No, the line is missing.** Member 2 must add it after decision 3 |

## 4. Remaining risks

- No encryption between the services. Outside one computer this is needed as well.
- A stolen key works until it is changed.
- There is no limit for the number of calls in the AI service.
- How often the key changes and who may see it is not decided.

## 5. After a yes to A or C

1. Member 2 creates the key and stores it outside Git.
2. Member 1 applies the patch.
3. Both run the end-to-end test.
4. Member 2 closes the port of the AI service from outside.

If C is chosen, this patch is only a first step and the design must be written again.

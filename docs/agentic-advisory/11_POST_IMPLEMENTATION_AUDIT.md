# Agentic advisory: audit after the build

For: the project lead, Member 1 and Member 2. Date: 27 December 2026.

**The advisory exists and works as a switched-off research tool. The audit found nine faults in it. Eight are fixed in the code and one is held back until the
knowledge base is corrected. The most serious problem is outside the advisory: the app still shows uncertain results as diseases.**

This audit was done by the same AI team that built the advisory. It checked the code and the sources again, but it is not a review by another person.

## 1. State of the project

| Item | Found |
| --- | --- |
| Branch, commit | `phase-2-field-validation`, `8a02fed`, the same as on GitHub |
| `origin/main` | Two merge commits ahead. Its files are identical to ours |
| Advisory | Not committed. 6 changed files, all of Member 1 |
| Backend, app, database, MQTT | No change |
| Models V1 and V2 | 52 protected files identical by checksum. V3 is research only |

## 2. What is there

| Part | File or value |
| --- | --- |
| Address | `POST /v1/agricultural-advisories`, [advisory_routes.py](../../ai-service/app/api/advisory_routes.py) |
| Request and answer | [advisory.py](../../ai-service/app/schemas/advisory.py), exact schema in [advisory-openapi.json](contracts/advisory-openapi.json) |
| Modules | 15 files in [agentic_advisory](../../ai-service/app/services/agentic_advisory/) |
| Prediction check, signature | `prediction_context.py`, together with the existing rules of the recommendation engine |
| Sources of steps | `knowledge_retrieval.py`, `source_verification.py` |
| Chemicals | `chemical_gate.py`. The answer type allows no product at all |
| Last check | `safety_validator.py` |
| Switch | `AGENTIC_ADVISORY_ENABLED`, default `false`. Then the address answers 404 |
| Outside services | Open-Meteo, Europe PMC, pages in the source register, language model. All off by default |
| Tests | 218, before the audit 184 |
| Needs from others | A backend that checks and signs, new farm fields, an expert |

## 3. Claims of the earlier report

| Claim | Result |
| --- | --- |
| Off by default, no change to predictions or models | Confirmed |
| No product and no dose | Confirmed |
| 9 classes with drafts, 3 without evidence, 4 for the expert first, 2 healthy | Confirmed |
| 2,290 tests | Confirmed. The same suites pass, now with 34 more tests |
| Only the backend can send a prediction | True, but a captured request worked again for up to 10 minutes. The security page had named a repeat within 5 minutes as open |
| "A stranger learns nothing" from the address | **Wrong.** An unsigned broken request was read and got a different error |
| No farm value in the log | **Wrong** when a tool failed. The text of the error was logged |
| 24 steps, all backed by their source | **23.** One step says something else than its source |
| "67 sources, tested live" | **Misleading.** Only pages of three publishers had been tried. This audit tried all 67 |
| "Verified official" for the leaf curl steps | **Too strong.** We have no record of this disease in Gujarat |
| The last check "trusts no earlier step" | Partly. It works everything out again, but with the same functions. It did not check the prediction again |
| Field list for the backend | **Wrong for V2**, where the class lies one level deeper |

## 4. Faults of the advisory

Each fault was first shown on the old code.

| # | Fault | Now |
| --- | --- | --- |
| 1 | A captured request could be sent again | Each request carries a value that works once. A repeat gets 409 |
| 2 | An old prediction still gave steps | `predicted_at` is required. Older than 14 days: no steps |
| 3 | A prediction without a farm used any farm of the farmer | No steps |
| 4 | The answer did not name the model version | `model_version` is in the answer |
| 5 | An unsigned body was read without limit and parsed | The signature is checked first, and reading stops at 64 KB |
| 6 | An error could put farm values into the log | Only the kind and place of an error are logged |
| 7 | Official grade without a record in Gujarat | Grade lowered to "partially supported" for leaf curl and leafhopper |
| 8 | An uncertain result still carried the class in `disease` | `disease` is empty there |
| 9 | "Check under the leaves every week". The source says every 3 to 5 days | Step held back. **The knowledge base still has to be corrected** |

While testing, one more small fault was found and fixed: for an entry that is approved but not shown in Gujarat, the last check would have thrown away the
whole advisory.

The request changed, so the contract is now version 2.0. Nobody used version 1.0 yet.

## 5. Open questions

| Question | Who |
| --- | --- |
| Will Member 2 accept the contract? No review has been received | Member 2 |
| How may an expert open a draft? Today only the owner of the farm can ask for one | Project lead |
| Are 14 days for a prediction and 3 years for a soil test right? | Expert |
| Where do repeats and limits live if the AI service runs in several processes? | Both |

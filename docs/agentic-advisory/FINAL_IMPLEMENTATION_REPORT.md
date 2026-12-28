# Agentic advisory: final report

For: the project lead and the team. Date: 27 December 2026.

## 1. Status

**`AGENTIC_ADVISORY_IMPLEMENTED_RESEARCH_ONLY`.** The advisory is built, tested and switched off. It gives drafts for an expert, not advice for farmers. No
expert has checked a step, and the backend does not call it yet.

## 2. Existing architecture

The AI service already had a checked knowledge base, a strict check of predictions and a filter for chemicals. They are reused. Missing were a proof that a
prediction is real, and soil tests. [Audit](00_EXISTING_SYSTEM_AUDIT.md)

## 3. Modules

Orchestrator with planner, prediction check, soil, weather, knowledge, research, source check, synthesis, last safety check, chemical gate, protected internet
access, one address. [Architecture](01_FINAL_ARCHITECTURE.md), [tools](02_AGENT_AND_TOOL_DESIGN.md)

## 4. Outside services

| Service | Access | Real or made up | Key | Cost | Covers | Limit |
| --- | --- | --- | --- | --- | --- | --- |
| Open-Meteo | API | Real, tested live | No | Free, non-commercial use only | District town | Model value, no official warnings |
| Europe PMC | API | Real, tested live | No | Free | Papers | Abstracts only, for the expert |
| Pages in the source register | Web | Real, tested live | No | Free | 67 sources | Only checks if a page opens |
| Weather service of India | API with login | Not connected | Account needed | Not known | District | Registration needed |
| Soil Health Card | Website | Not connected | No API found | | Farm | Values come through the backend |
| Language model | API | Made-up answers in tests only | Yes | Paid | Planning only | Off, no approval |

[Register](03_EXTERNAL_DATA_SOURCE_REGISTER.md)

## 5. What changes the steps

| Input | Effect |
| --- | --- |
| State | Other states than Gujarat get no steps |
| District | Weather only. No source is specific to a district |
| Soil | A recent test of the farm opens steps about fertiliser, without an amount |
| Weather | Shown as context. Changes no step |
| Crop stage | Marks what is useful now |

[Rules](05_RECOMMENDATION_RULES.md)

## 6. Safety results

| Rule | Result in tests |
| --- | --- |
| Uncertain, unknown, held-back or made-up prediction gives no step | Held in all 21 cases |
| Diagnosis, confidence and crop stay as they are | Held |
| No product and no dose | Held, even for a complete made-up record |
| No made-up soil, weather, source or step | All 22 changes of a finished answer were found |
| Record of another farmer | Refused |
| Language model writes something else than tool names and ids | Answer thrown away in all 10 cases |

## 7. Contract

`POST /v1/agricultural-advisories`, signed by the backend. [Contract with request and answer](06_API_CONTRACT.md)

## 8. Tests

2,290 passed, 2 skipped, none failed. 184 of them are new. [Details, and what was not tested](08_TESTING_AND_EVALUATION.md)

## 9. Files

| Kind | Files | Owner |
| --- | --- | --- |
| Changed | `ai-service/app/main.py`, `app/core/config.py`, `app/core/metrics.py`, `tests/conftest.py`, `.env.example`, `README.md` | Member 1 |
| New | `ai-service/app/services/agentic_advisory/`, `app/api/advisory_routes.py`, `app/schemas/advisory.py`, `tests/test_agentic_advisory.py`, `tests/contract/export_advisory_contract.py`, `tests/fixtures/advisory/` | Member 1 |
| New | `docs/agentic-advisory/` | Member 1 |
| Files of Member 2 | None changed | |

Weights, settings and thresholds of V1 and V2 are unchanged, shown by checksums. Nothing was committed or pushed.

## 10. Steps for Member 2

First the waiting patch for held-back results, then the contract, the shared key, the new fields and the call. [Handoff](09_MEMBER2_INTEGRATION_HANDOFF.md)

## 11. Decisions

Eight are open. The most important one: who is the agriculture expert? [Decisions](10_PROJECT_LEAD_DECISIONS.md)

## 12. Blockers

| Blocker | Stops | Who can solve it |
| --- | --- | --- |
| No step is approved by an expert | Any use for farmers | Project lead, expert |
| Backend shows held-back results as diseases | Safe use in the app | Member 2 |
| No state, district, stage or soil test in the database | Most of the farm context | Member 2, project lead |
| Free weather is for non-commercial use only. The Indian service needs an account | Weather in a product | Project lead |
| Gujarati texts are drafts | Use in Gujarati | Native reader and expert |
| No source is specific to a district | Advice for a district | Expert, universities, KVKs |

## 13. How ready is it?

| Question | Answer |
| --- | --- |
| Code implemented | Yes |
| Tests passed | Yes |
| External sources verified | Partly. Two services and some pages answered. Terms of Europe PMC are not confirmed |
| Agricultural evidence verified | Partly. Sources were read by the AI team, not by an expert |
| Expert approved | **No** |
| Field validated | **No** |
| Farmer release approved | **No** |

One "yes" does not lead to the next.

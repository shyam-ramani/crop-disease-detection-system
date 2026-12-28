# Advanced AI: final report

For: the project lead, Member 1 and Member 2. Date: 27 December 2026.

**Status: `PARTIALLY_IMPLEMENTED`. The software is built and tested, and it is off by default. Several parts cannot be shown to work, because photos,
labels and field tests are missing. Use by farmers is not permitted.**

## 1. Result

- A photo now can go through nine fixed steps around V1. They can only make the answer more careful.
- On photos from new sources with a known disease, wrong accepted names fell from 49 to 1 (of 158 photos). **Right ones fell from 18 to 5, and for
  groundnut to 0.** More caution, not better recognition.
- Two photos of a plant can be compared. In case of doubt the answer is "cannot be compared".
- V1, V2, their limits, `/predict`, the backend and the app are unchanged.

## 2. State of each capability

| Capability | State | What is missing |
| --- | --- | --- |
| Quality of the photo | Implemented, unit-tested | Limits checked by people |
| Corrected copy | Implemented, unit-tested | It hardly helps in the measurements |
| Photo type | **Requires data.** Only "plant or not" as a signal | Photos of soil, animals, vehicles, buildings, people |
| Crop identification | **Research-only** signal | A check that works in new places |
| Place of the symptom | Implemented as a rough heat map, **research-only** | Outlines drawn by experts |
| Several diseases | **Requires data.** Contract, label checks and evaluation tools only | Photos with several expert labels |
| Unknown disease | Implemented, unit-tested, **research-only** | Confirmed unknown diseases |
| Second opinion | Implemented, unit-tested. Only holds back | A model from independent data |
| Follow-up of a plant | Implemented, tested with software-made changes | The same plants on several days |
| Order of the steps, trace, time limit | Implemented, unit-tested | Load test |
| Environment and knowledge | Reused. Environment is only shown | Weather and rain sources |
| Backend and app | **Not integrated.** Handoff written | Member 2's review |

"Integration-tested" is true only inside the AI service: addresses, real models, metrics, contract files. **Every row requires the project lead's approval
before use, is not validated in the field and is not approved for farmers.** Symptom place, several diseases, unknown disease and follow-up also need expert
review.

## 3. Before, reused, new

| | |
| --- | --- |
| Existed before | V1, V2 (off), file checks, blur and light check, knowledge base, environment and risk services, training pipeline |
| Reused without change | V1, V2's crop check, the old ResNet18 files, the limits of V1, environment service, error format, metrics |
| New | Everything in section 2 that is called implemented, two addresses, contract files, research scripts |

| Files | |
| --- | --- |
| Created: service | `app/api/analysis_routes.py`, `app/schemas/image_analysis.py`, `app/schemas/observation.py`, `app/services/image_analysis/` |
| Created: tests | `tests/test_image_analysis.py`, `tests/test_observation_comparison.py`, `tests/contract/export_analysis_contract.py` |
| Created: research | `ml/experiments/e8_advanced_analysis/` |
| Created: documents | `docs/advanced-ai/` |
| Modified in `ai-service/` | `.env.example`, `README.md`, `app/main.py`, `app/core/config.py`, `app/core/metrics.py`, `tests/conftest.py` |
| Modified elsewhere | None |

## 4. Tests

**2,094 passed, 2 skipped, 0 failed** (before: 1,998, 2, 0). All 52 checksums of model and data files are unchanged. Details and all measurements:
[measurements and tests](03_EVALUATION_AND_TESTS.md).

The plan promised a full test run and a report after each phase. We ran the new tests during the work, but the full run and the report only once, at the end.

Speed: median 108 ms per photo on this computer, 95% within 381 ms. No load test.

## 5. Pages

| Topic | Page |
| --- | --- |
| Audit and plan | [Audit](A_AUDIT_REPORT.md), [plan](A_IMPLEMENTATION_PLAN.md) |
| Architecture, steps, image processing | [Architecture](01_ARCHITECTURE.md) |
| Models, origin of the data, missing data | [Model cards and data](02_MODEL_CARDS_AND_DATA.md) |
| Measurements and tests | [Measurements](03_EVALUATION_AND_TESTS.md) |
| Contract, storage proposal, display rules | [Handoff to Member 2](04_API_CONTRACT_AND_HANDOFF.md) |
| Security, privacy, limits, decisions, expert work | [Security and limits](05_SECURITY_PRIVACY_AND_LIMITS.md) |

## 6. What blocks further progress

| Blocker | Who |
| --- | --- |
| About 20 test photos each of a dog, a vehicle, a building, soil and an object, and one leaf on several days | The team |
| Photos from farms in Gujarat, with consent and expert labels | Field team and experts |
| Labels for several diseases and for the place of a symptom | Experts |
| Review of the contract, login between the services, consent and storage | Member 2 |
| Decisions 1 to 6 in [security and limits](05_SECURITY_PRIVACY_AND_LIMITS.md) | Project lead |
| Licences of the training photos | Project lead |

## 7. May farmers use it?

**No.** It is not validated in the field, no expert has reviewed it, its limits are not approved, and nothing is connected to the app. The switch
`ENABLE_ADVANCED_ANALYSIS` should stay `false` everywhere except for internal tests.

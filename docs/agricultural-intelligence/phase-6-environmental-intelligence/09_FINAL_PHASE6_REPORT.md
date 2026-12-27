# Phase 6 — Final report: environmental intelligence

For: the project team. Date: 26 December 2026. Schema 1.0, engine 1.0.0, knowledge base 1.3.0 (unchanged).

**The software is complete and ready to be connected. It checks sensor readings reliably, but it can describe only three things about the
crop environment, because the evidence supports no more. Nothing is approved by an expert and nothing was tested with a real sensor.**

## 1. Status

| Level | State |
| --- | --- |
| Implemented | Contract, validation, quality assessment, three rules, endpoint, made-up test messages |
| Tested | 194 new tests. AI service 673 passed, 2 skipped. ML 300 passed. Software only |
| Evidence-supported | Three rules. All other cases answer `INSUFFICIENT_EVIDENCE` |
| Research-verified | The wording of the sources behind the three rules was read again. No field study was made |
| Expert-approved | **None** |
| Hardware-independent | Yes. No board, manufacturer or conversion formula is built in |
| Integration-ready | Yes for the endpoint. Storing telemetry needs database additions by Member 2 |
| Pending external validation | Agricultural expert, real sensors, freshness limits, Linux, Docker |

## 2. What was built

```text
message -> check each reading -> sum up the quality -> describe valid readings -> answer
                                                        ^
                                       three rules, each tied to a knowledge base statement
```

| File in `ai-service` | Task |
| --- | --- |
| `app/schemas/environment.py` | Request and response |
| `app/services/environmental_intelligence/parameters.py` | Units and possible values |
| `app/services/environmental_intelligence/quality.py` | Status of each reading |
| `app/services/environmental_intelligence/rules.py` | The three rules and their evidence |
| `app/services/environmental_intelligence/engine.py` | Puts the answer together |
| `app/api/environment_routes.py` | Endpoint |
| `tests/synthetic_telemetry.py`, `tests/test_environmental_intelligence.py` | Made-up messages and tests |

Small changes in existing files: `app/main.py`, `app/core/config.py`, `app/core/metrics.py`, `.env.example` and `README.md`. The general part of
the Phase 5 evidence code moved to `app/services/claims.py` and `app/schemas/evidence.py`. The recommendation engine behaves as before, and
its 97 tests pass unchanged.

## 3. Acceptance criteria

| Criterion | Met |
| --- | --- |
| Audit documented before coding | Yes, [audit](01_INITIAL_AUDIT.md). One finding was corrected later and is marked there |
| Contract without hardware, six parameters, clear units | Yes, [contract](02_SENSOR_DATA_CONTRACT.md) |
| Validation, safe handling of missing, stale, invalid and suspicious data, quality assessment | Yes, [rules](03_SENSOR_VALIDATION_RULES.md) |
| Rules with evidence, others withheld, area kept | Yes, [interpretation](04_ENVIRONMENTAL_INTERPRETATION_RULES.md) |
| No risk score, diagnosis, pesticide or treatment advice | Yes, tested |
| Versioned API, made-up test data, tests pass | Yes, [API](05_API_CONTRACT.md) and [tests](06_TEST_RESULTS.md) |
| Handoff for Member 2 | Yes, [handoff](08_MEMBER_2_INTEGRATION_HANDOFF.md) |
| Model and knowledge base versions kept | Yes. 52 model and data files compared, all identical |
| Files of Member 2 untouched, Git state kept | Yes. Nothing staged, committed or pushed |

## 4. Open points

| Point | Who |
| --- | --- |
| Are the three rules suitable for Gujarat? | Agricultural expert |
| Ranges for air temperature, soil moisture and light per crop stage | Expert or new sources |
| New sensor types and columns, reporting intervals, device identity | Member 2 |
| Freshness limits after the intervals are known | Member 1 |
| Test with real sensors, calibrated for the soil | Later hardware phase |

More: [known limitations](07_KNOWN_LIMITATIONS.md).

## 5. Final status

**Technically complete and integration-ready** as software. This is not an approval for use in the field.

## 6. Next

Phase 7 — Disease Risk Scoring. It may read this endpoint's answer. It should use only readings marked `usable_for_interpretation`, and must not
take `HIGH_HUMIDITY` or `HIGH_SOIL_TEMPERATURE` as a risk by itself. Its main problem will be the same as here: little evidence for Gujarat.

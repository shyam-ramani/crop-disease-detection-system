# Phase 7 — Final report: disease risk scoring engine

For: the project team. Date: 26 December 2026. Engine 1.0.0, rule registry 1.0.0, knowledge base 1.3.0 (unchanged).

**The software is complete and ready to be connected. It gives no risk level for any disease, because the evidence does not allow one. For five
diseases it shows whether a reading lies in a documented range, and what is missing for a conclusion.**

## 1. Status

| Level | State |
| --- | --- |
| Implemented | Rule registry, comparison, place and evidence checks, safety check, endpoint |
| Tested | 169 new tests. AI service 842 passed, 2 skipped. ML 300 passed |
| Evidence-supported | Five comparison rules with six numeric conditions. No complete rule |
| Research-verified | The source wording of the five rules was read again. No study was made |
| Expert-approved | **None** |
| Gujarat-validated | **None** |
| Software-simulated | All readings in all tests |
| Integration-ready | Yes for the endpoint. The state of a farm is missing in the database |
| Blocked | Low, medium, high and probabilities. They need evidence, field data and an expert |
| Pending | Expert review, real sensors, stored history, Linux, Docker |

## 2. Evidence

| Class | Entries |
| --- | ---: |
| Comparable number | 5 |
| Insufficient evidence | 12 |
| Limited to other places | 10 |
| Not a disease | 6 |
| Sources disagree | 3 |
| Source not read in full | 2 |

Details: [register](02_DISEASE_ENVIRONMENTAL_EVIDENCE_REGISTER.md) and [rules](03_RISK_RULE_REGISTRY.md).

## 3. What was built

```text
sensor message -> Phase 6 check -> place -> evidence -> comparison -> safety check -> answer
```

| File in `ai-service` | Task |
| --- | --- |
| `app/services/disease_risk/rule_registry.py` | Rules, and the reason for every entry without one |
| `app/services/disease_risk/assessment.py` | Comparison and status of one disease |
| `app/services/disease_risk/safety.py` | Last check of the finished answer |
| `app/services/disease_risk/messages.py` | All fixed texts |
| `app/services/disease_risk/engine.py` | Puts the answer together |
| `app/schemas/disease_risk.py`, `app/api/disease_risk_routes.py` | Contract and endpoint |
| `tests/test_disease_risk.py` | Tests |

Small changes: `app/main.py`, `app/core/metrics.py`, `README.md`. The lookup of a statement and the list of accepted Gujarat ratings moved to the shared
`app/services/claims.py`, so Phases 5 and 6 changed one import each. Their 291 tests pass unchanged.

## 4. Acceptance criteria

| No. | Criterion | Met |
| ---: | --- | --- |
| 1, 2 | Audit and evidence register | Yes |
| 3, 4 | Active rules traceable, others withheld | Yes |
| 5, 6 | Phase 6 check reused; freshness and quality enforced | Yes |
| 7 | Duration only if supported | Yes. None is supported, so none is calculated |
| 8 | Place enforced | Yes. Stricter than Phase 6: without the state nothing is compared |
| 9, 10, 11 | No invented number, no probability, no false level | Yes, checked at every request |
| 12, 13 | No diagnosis, no product or treatment advice | Yes |
| 14, 15, 16 | API versioned, made-up data marked, tests pass | Yes |
| 17 | Handoff for Member 2 | Yes, [handoff](08_MEMBER_2_INTEGRATION_HANDOFF.md) |
| 18, 19, 20 | Models, knowledge base, files of Member 2 and Git state kept | Yes. 52 model and data files compared, all identical |

## 5. Final status

**Technically complete and integration-ready** as software. **Not usable to judge disease risk in a field.**

## 6. What helps most

1. A plant pathologist answers the five questions in the [rule registry](03_RISK_RULE_REGISTRY.md).
2. The next knowledge base version takes up the numbers listed in section 5 of the [register](02_DISEASE_ENVIRONMENTAL_EVIDENCE_REGISTER.md), after review.
3. Member 2 stores raw telemetry and the state of each farm.
4. Later, sensor data and disease records are collected in the same fields.

## 7. Next

Phase 8 — Model Evaluation and Automated Training Pipeline. The earlier rules still hold: no model is trained, promoted or made the default without
explicit approval.

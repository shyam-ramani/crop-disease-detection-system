# 9. Final report: phase 5 recommendation engine

For the project lead. Engine version 1.0.0, knowledge base 1.3.0, 26 December 2026.

**Status: technically complete and ready to integrate. It gives no agricultural advice today, because no knowledge base entry is approved by an expert.** For every result it returns a safe message and the reason.

## Status by kind

| Kind | State |
| --- | --- |
| Implemented | Engine, safety check, `POST /v1/recommendations`, claim IDs, log and metric |
| Tested | 97 new tests. Full suites: 779 passed, 0 failed, 2 skipped |
| Evidence-supported | 54 of 115 prevention and field care claims meet the evidence and place rules |
| Research verified | 8 of 38 entries, for cause and signs only. This does not cover advice |
| Expert approved | **0 of 38 entries** |
| May be shown to farmers | **0 of 38 entries** |
| Blocked | All advice, until an expert approves entries |
| Pending outside checks | Expert review, Gujarat field evidence, Linux, backend connection |

## What happens after approval

We tested a copy with every entry marked approved. Seven of the 16 problem classes would then give 1 to 4 non-chemical steps. The other nine would still give none, for good reasons ([document 3](03_ELIGIBILITY_AND_SAFETY_RULES.md)).

**Before the first real approval, one gap must be closed:** the engine cannot see which districts an approval covers ([document 7](07_KNOWN_LIMITATIONS.md)).

## Acceptance criteria

| No. | Criterion | Met? |
| ---: | --- | --- |
| 1 | Initial audit documented | Yes |
| 2 | Engine is independent | Yes |
| 3 | Diagnosis and recommendation separate | Yes. `diagnosis_confirmed` is always false |
| 4 | Eligibility checks work | Yes |
| 5 | Evidence can be traced | Yes, to the claim and source |
| 6 | Place limits enforced | Yes, for evidence. The approved area is pending |
| 7 | Chemical checks pass | Yes |
| 8 | Uncertain classes handled safely | Yes |
| 9 | API contract documented and tested | Yes |
| 10 | Automated tests pass | Yes |
| 11 | Predictions unchanged | Yes |
| 12 | Knowledge base 1.3.0 preserved | Yes, no file changed |
| 13 | Member 2's code untouched | Yes |
| 14 | Git working tree preserved | Yes |
| 15 | Remaining dependencies listed | Yes |

## Files

New:

- `ai-service/app/services/recommendation_engine/` (7 files)
- `ai-service/app/schemas/recommendation.py`
- `ai-service/app/api/recommendation_routes.py`
- `ai-service/tests/test_recommendation_engine.py`
- This folder (9 documents)

Changed, with small additions only:

| File | Change |
| --- | --- |
| `ai-service/app/main.py` | Registers the endpoint, and a clearer 422 message for it |
| `ai-service/app/api/knowledge_routes.py` | One helper renamed so that both endpoints share it |
| `ai-service/app/core/metrics.py` | One new counter |
| `ai-service/README.md` | One line in the endpoint table |

## Dependencies

| Needed from | What |
| --- | --- |
| Experts | Approval of entries. A plant pathologist first |
| Project lead | Whether predictions should also carry the variegation and nutrition warnings |
| Member 2 | The backend call, and a choice between the two engines ([document 8](08_MEMBER_2_INTEGRATION_HANDOFF.md)) |
| Member 1, later | Approved area in the next knowledge base version |

## Next

The next Member 1 task is phase 6, environmental intelligence.

## Documents

1. [Initial audit](01_INITIAL_AUDIT.md)
2. [Architecture](02_RECOMMENDATION_ARCHITECTURE.md)
3. [Eligibility and safety rules](03_ELIGIBILITY_AND_SAFETY_RULES.md)
4. [Evidence traceability](04_EVIDENCE_TRACEABILITY.md)
5. [API contract](05_API_CONTRACT.md)
6. [Test results](06_TEST_RESULTS.md)
7. [Known limitations](07_KNOWN_LIMITATIONS.md)
8. [Notes for Member 2](08_MEMBER_2_INTEGRATION_HANDOFF.md)

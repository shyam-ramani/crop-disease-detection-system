# 10. Final report: phase 2 knowledge base

For the project lead. Knowledge base version 1.3.0, 26 December 2026.

**Recommendation: A. The knowledge base is technically ready for controlled integration, with documented expert and evidence limits.** The backend can connect to it. Farmers cannot see its content until an expert approves it.

## Where things stand

| Kind | State |
| --- | --- |
| Completed work | Entry fixes, new schema fields, stricter validator, farmer view, tests, registers and these documents |
| Research verified | 8 of 38 entries, for cause and signs only |
| Expert approved | **0 of 38** |
| Pending evidence | 4 incomplete entries; 19 entries with no clear Gujarat record; 20 conflicting claims |
| Blocked | Anything shown to farmers, and any product advice. Both need an expert |

## Main results

| Check | Before (1.2.0) | Now (1.3.0) |
| --- | ---: | ---: |
| Entries / sources | 38 / 67 | 38 / 67 |
| Claims | 627 | 657 |
| Claims marked with an open question | 29 | 43 |
| One-way look-alike links | 16 | 0 |
| Knowledge base tests | 61 | 101 |
| Questions for experts | 24 | 30 |
| Expert approvals | 0 | 0 |

More open questions is an improvement here: these conflicts existed before, but nobody had recorded them.

**We also found wrong facts.** A CICR table had been read in the wrong order, so cotton anthracnose and Cercospora leaf spot had wrong zones, and Gujarat relevance was wrong or missing for others. All ratings were checked again ([document 3](03_SOURCE_AND_CLAIM_QUALITY_AUDIT.md), [changelog](../KNOWLEDGE_BASE_CHANGELOG.md)).

## Files changed

| File | Reason |
| --- | --- |
| 38 entry files, `index.json`, `sources.json` | Corrections, Gujarat status, diagnosis labels, new claims from sources we already held |
| `schema/disease.schema.json` | New fields |
| `validation/validate_kb.py` | New rules and separate readiness levels |
| `validation/kb_report.py` (new) | Makes the three registers |
| `validation/test_knowledge_base.py`, `test_expert_validation.py` | 40 more tests |
| `ai-service/app/services/knowledge.py`, `app/api/knowledge_routes.py` | Farmer view and warnings |
| `ai-service/app/main.py` | Clearer error text for knowledge paths |
| `ai-service/tests/test_knowledge.py` | Tests for the above |
| Changelog, API contract, safety policy, evidence matrix, source register, question list, workflow, two trackers, invitation package | Short additions and corrections |
| This folder | Ten documents and three registers |

We changed no backend or frontend file, no model, no threshold and no prediction response. Nothing was staged, committed or published.

## Acceptance check

| Requirement | Met? |
| --- | --- |
| All entries audited | Yes |
| Gaps filled where we had evidence | Yes |
| Other gaps kept and explained | Yes, in `gaps` in each entry |
| Every sourced claim linked to its source and page | Yes. For extracts, the location says "extract" |
| Gujarat status backed by sources | Yes |
| Unapproved products hidden | Yes |
| Validator and tests pass | Yes ([document 9](09_TEST_RESULTS.md)) |
| Existing users of the API unaffected | Yes. We found none, and nothing was removed |
| Expert approval | **No.** Not possible without an expert |

## Conditions for integration

1. Show farmers only the `/farmer` path. Today it returns a message, not advice.
2. Call the service from the backend only. It has no login.
3. Do not show `RESEARCH_VERIFIED` to farmers as "verified".
4. If the knowledge paths fail, predictions must continue.

The steps for Member 2 are in the [backend notes](../12_BACKEND_INTEGRATION_READINESS.md).

## Decisions for the project lead

| Question | Why we did not act |
| --- | --- |
| Should the leaf variegation prediction carry a warning, as rosette does? The label's meaning is unconfirmed | It would change a prediction response |
| Should the groundnut nutrition deficiency class say "nutrient not known"? The knowledge base links it only to iron | Same reason |
| Who will do the internal technical review? | It must be someone who did not write the entries |
| Which experts may be invited? | We may not contact anyone |

## What still blocks full completion

| Blocker | Needs |
| --- | --- |
| No expert approval | At least a plant pathologist and a plant virologist |
| Rosette label | A laboratory test |
| Leaf variegation label | A pathologist looking at the photos |
| Little recent Gujarat evidence | A field survey |
| Old government product list | The current list, checked by an expert |

## Next task for Member 1

The [roadmap](../../FINAL_SOFTWARE_REMAINING_ROADMAP.md) lists CRIT-1 and then CRIT-3. CRIT-1 is done: the V2 tests no longer need private images. **The next task is CRIT-3: a Dockerfile for the AI service, and its place in Docker Compose.** It is shared with Member 2, so agree the Compose changes with them first.

## Documents

1. [Inventory](01_CURRENT_KNOWLEDGE_BASE_INVENTORY.md)
2. [Entries checked again](02_INCOMPLETE_ENTRY_AUDIT.md)
3. [Source and claim quality](03_SOURCE_AND_CLAIM_QUALITY_AUDIT.md)
4. [India and Gujarat relevance](04_INDIA_GUJARAT_RELEVANCE_AUDIT.md)
5. [Look-alikes and uncertainty](05_DIFFERENTIAL_DIAGNOSIS_AND_UNCERTAINTY.md)
6. [Management safety](06_MANAGEMENT_INFORMATION_SAFETY.md)
7. [Schema, validation and API](07_SCHEMA_VALIDATION_AND_API_AUDIT.md)
8. [Expert review readiness](08_EXPERT_REVIEW_READINESS.md)
9. [Test results](09_TEST_RESULTS.md)

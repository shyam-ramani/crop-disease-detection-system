# 1. Initial audit

For the project lead and developers. Done on 26 December 2026, before any phase 5 code was written.

**The AI service had no recommendation engine. The backend has one, but it uses its own data and not our knowledge base.** The knowledge base matches the phase 2 report: 38 entries, no expert approval, nothing cleared for farmers.

## What already exists

| Part | State |
| --- | --- |
| AI service | Predictions and read-only knowledge paths. No recommendation code. `services/inference.py` and `routes/prediction.py` are empty files |
| Backend engine | [recommendation-engine.service.ts](../../../backend/src/services/recommendation-engine.service.ts). Belongs to Member 2. Reads advice from the database and falls back to "consult an expert" |
| Older backend helper | `buildCropServiceRecommendations()` in the AI client still makes generic advice text. An earlier audit already reported it |
| Documents | [02](../02_RECOMMENDATION_ENGINE.md) describes the backend engine. [03](../03_TREATMENT_SAFETY_AND_EVIDENCE_POLICY.md) holds the safety rules |

### Backend behaviour to know about

| Finding | Why it matters |
| --- | --- |
| For an uncertain result, it adds a warning but still sends the disease-specific advice, marked unverified | Phase 5 must send none. The roadmap lists this as HIGH-2 |
| "Verified" there means "matched to a reference" | No expert has approved it |

We changed neither.

## Knowledge base

| Check | Result |
| --- | --- |
| Version, entries, sources | 1.3.0, 38, 67 |
| Validator | 0 errors |
| Expert approved / may be shown to farmers | 0 / 0 |
| Model classes | 18: 16 diseases or problems, 2 healthy |
| Classes linked to exactly one entry | 13 |

The other three problem classes are special: rosette (label disputed), nutrition deficiency (nutrient not known), and combined leaf spot (two diseases). Leaf variegation is linked to one entry, but its label is unconfirmed.

## Management claims

| Topic | Claims | Strong | Supporting | Weak, conflicting or without a source |
| --- | ---: | ---: | ---: | ---: |
| Prevention | 59 | 9 | 31 | 19 |
| Cultural steps | 56 | 4 | 39 | 13 |
| Biological | 19 | 3 | 15 | 1 |
| Neem and other organic | 6 | 0 | 6 | 0 |
| Chemical options | 57 | | | Hidden, and not counted as claims |

Claims have no ID, and no category such as "water" or "field cleaning". Phase 5 needs both.

## Prediction results the engine must handle

The task lists `REJECTED` and `ERROR`. **These values do not exist in our service**, so we map to the real ones.

| Task name | Real value |
| --- | --- |
| ACCEPTED | `prediction_status: ACCEPTED` |
| REVIEW_REQUIRED | `REVIEW_REQUIRED`, `LOW_CONFIDENCE`, `AMBIGUOUS` |
| REJECTED | V2 `gate_status: REJECTED_...`, with `prediction_status: UNKNOWN` |
| ERROR | V2 `gate_status: INTERNAL_ERROR`, with `prediction_status: null` |

The AI service does not store predictions. A prediction ID alone cannot be looked up.

## Safety rules already in place

- `/farmer` holds back every entry until an expert approves it.
- Chemicals are never returned, and no dose is stored.
- Rosette is never shown as a diagnosis.
- An approval needs a name and a date. The validator also needs a signed record in the tracker.

## Tests before phase 5

| Suite | Result |
| --- | --- |
| AI service | 382 passed, 2 skipped |
| ML and knowledge base | 300 passed |

## Gaps for phase 5

1. No engine that uses the knowledge base.
2. No claim IDs, so advice cannot be traced to one claim.
3. No categories for the claims.
4. No single place that checks prediction status, approval, evidence and Gujarat together.
5. Leaf variegation and nutrition deficiency carry no warning in any result.

## Files that must not change

| Files | Reason |
| --- | --- |
| `backend/`, `frontend/`, Prisma files, Compose files, workflows | Member 2 |
| `ml/knowledge_base/` | Version 1.3.0 keeps its history |
| Models, thresholds, `model_registry.json`, training data | Not part of this phase |
| Prediction routes and `core/decision.py`, `core/label_safety.py` | Prediction behaviour must stay the same |
| The three project status documents | Your instruction from before |

## Git at the start

Branch `phase-2-field-validation`, commit `c7e66c8`. 0 staged, 20 modified, 253 untracked, 0 stashes. We recorded a fingerprint of 617 files to compare at the end.

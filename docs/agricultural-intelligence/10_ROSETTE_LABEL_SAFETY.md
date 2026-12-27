# 10. Rosette label safety

For the backend, app and AI teams. Groundnut results of `rosette_virus` are now marked `EXPERT_VERIFICATION_REQUIRED` and must not be shown as a diagnosis.

## Why

- Every source we read places rosette only in Africa and Madagascar: ICRISAT's 2012 field guide, [a 1998 review](https://www.gov.uk/dfid-research-outputs/epidemiology-of-groundnut-rosette-virus-disease-current-status-and-future-research-needs) and [a 1998 virus reference](https://www.dpvweb.net/dpv/showdpv/?dpvno=355).
- **Limit:** the newest of these is from 2012, and we found no recent Indian survey. They do not prove that rosette is absent from India today.
- Rosette was reported from India in the 1960s. The 1998 virus reference discounts those reports, and national surveys in 1977 to 1979 did not find it.
- An [ICRISAT history of rosette research](https://core.ac.uk/download/211011382.pdf) says early Indian reports turned out to be other viruses, such as peanut clump. We could read only a search extract of it.
- Our 95 training photos with this label come from West Bengal. They probably show another virus. No laboratory result came with them.
- The class had only 15 test photos.

So the model may be recognising a real virus disease under the wrong name.

## Where the class appears

| Place | What it holds | Changed? |
| --- | --- | --- |
| `ai-service/model_registry.json`, V1 and V2 configs | The class, at position 6 of 8 in the output (counting from 0) | No |
| Training records in `ml/experiments/e1/data/` | 95 photos | No |
| `ml/knowledge_base/index.json` | Points to rosette, bud necrosis and clump | Added `diagnosis_status` |
| `backend/prisma/knowledge-seed.ts` | Described as verified, with aphid advice | No. See document 12 |

## What the service does now

When V1 or V2 predicts `rosette_virus`, at any confidence:

| Field | Value |
| --- | --- |
| `predicted_class`, `confidence`, `top_3` | Unchanged |
| `diagnosis_status` (new) | `EXPERT_VERIFICATION_REQUIRED` |
| `advisory_message` (new) | The safe message below |
| `confidence_note` | The same safe message |
| `low_confidence` | Always `true` |
| `requires_expert_review` | Always `true` |

> Possible viral symptoms detected. This result is not a confirmed diagnosis for your region. Do not spray based only on this result. Please consult a qualified agricultural expert.

For every other class the two new fields are `null` and nothing else changes. In V2 these fields are inside `disease_prediction`, except `requires_expert_review`, which stays at the top level.

`low_confidence` is set even when the model is confident, because the existing backend and app already use it to hold back advice. The true number stays in `confidence`.

The rule is in `ai-service/app/core/label_safety.py`, so it works even if the knowledge base cannot load. The knowledge API never returns a chemical for this disease, even if someone approves one by mistake.

## Does the app show it safely?

We ran the current backend logic with its own rosette data and did not change it:

| Response from the AI service | Backend result |
| --- | --- |
| V1, before this change, 95% confident | **"VERIFIED"** rosette, with aphid advice |
| V1, now | "UNVERIFIED", with a warning to confirm the symptoms first |
| V2, now (V2 is off by default) | **Still "VERIFIED"**, because the backend reads the flag from the wrong place |

Even with V1, the app still shows the title "Groundnut Rosette Disease (Virus)" and lists the aphid steps under the warning. Document 12 has the backend changes that close these gaps. **Do not turn on V2 in the backend before then.**

## Why the class was not deleted

| If we deleted or renamed it | Result |
| --- | --- |
| Removed it from the class list | Positions shift. The service would refuse to load the model, or would name rust as something else |
| Hid it and showed the next class | A virus-like plant would be called something it is not, with no warning |
| Retrained without it | New weights, new tests and new approval; the plants would still need a name |
| Renamed it to "virus" | Old saved predictions, the backend key and the app would no longer match |

## Removing the mark

1. A plant virologist reviews the 95 photos, ideally with laboratory results from similar plants.
2. If rosette is confirmed, remove the entry from `label_safety.py` and `diagnosis_status` from `index.json`, and update the tests. The knowledge base check requires both places to agree.
3. If it is another disease, relabel the photos and train a new model version. Do not only rename the class.

# Agentic advisory: how the steps are chosen

For: the team and the agriculture expert. Date: 27 December 2026.

**23 sourced claims can become steps today. One more is held back, because it differs from its source ([audit](13_AGRICULTURAL_EVIDENCE_AUDIT.md)). All are drafts. Who may do what and when was sorted by the AI team, not by an expert.** The list is in
[claim_details.json](../../ai-service/app/services/agentic_advisory/data/claim_details.json).

| Input | Effect |
| --- | --- |
| Disease | Decides which claims are read |
| State | Gujarat or empty: goes on. Any other state: no steps |
| District | Weather only. No source is specific to one district, and each step says so |
| Age and farm of the prediction | Older than 14 days, or without a farm: no steps |
| Crop stage | Marks each step as useful now or in another stage. Not given: nothing counts as urgent |
| Soil test | Steps about nitrogen or potash appear only with a recent, clear test of the farm. No amount is ever given |
| Weather | Shown beside the weather that sources name for the disease. **It changes no step and gives no risk level** |
| Variety, irrigation, sowing date | Only reported as missing if empty. No rule uses them yet |

## Sections

| Section | Content |
| --- | --- |
| `immediate_actions` | Field hygiene and checking, if useful in this stage |
| `prevention_steps` | All other steps without soil |
| `soil_management` | Steps that need a soil test |
| `weather_precautions` | District weather and documented conditions |
| `monitoring_plan` | Early signs, stage, when to get help. How often only if a source says it |
| `treatment_information` | Always empty, with a reason |

## Result for each class of the model

| Outcome | Classes |
| --- | --- |
| Draft | Cotton: bacterial blight, Alternaria leaf spot, leaf curl virus, Fusarium wilt, leafhopper. Groundnut: early leaf spot, late leaf spot, rust, Alternaria |
| Not enough evidence | Cotton: Verticillium wilt, leaf reddening, herbicide damage |
| Expert first | Cotton: leaf variegation. Groundnut: rosette, nutrient deficiency, combined leaf spot |
| No steps | Healthy, both crops |

## Soil values

| Kind | Comes from | Supports a step |
| --- | --- | --- |
| Measured | Laboratory, Soil Health Card, sensor | Yes, if dated, not too old and not contradicted |
| Farmer-reported | The farmer | No |
| District estimate | Maps, statistics | No |
| Missing or simulated | | No |

## Chemicals

No product and no dose is named, even if somebody asks. `chemical_gate.py` lists what would have to be proven: crop, disease, product, ingredient, label text,
exact label dose, registration, method, precautions, waiting time before harvest, region, a check in the last year, and an expert. A complete record is still
refused, because no release is approved.

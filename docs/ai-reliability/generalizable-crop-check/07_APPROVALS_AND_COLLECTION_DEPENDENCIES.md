# 07. Approvals and what everything waits for

For the project lead and the institution. 26 December 2026. This page is not legal advice.

> **Nothing is approved, and nobody was contacted.** Collection and training each need their own decision.

## Approvals needed

| # | Approval | Who | Needed for | Status |
| --- | --- | --- | --- | --- |
| 1 | This plan, its limits and its size | Project lead | Everything else | **Open** |
| 2 | Check of the statistics page | A statistician | Fixing the limits | Not requested |
| 3 | The project, forms and data storage | Institution, in writing | Any field photo | Not requested. A [draft request](../../agricultural-intelligence/phase-3-approvals/INSTITUTIONAL_APPROVAL_REQUEST.md) covers **two farms only** |
| 4 | **A larger field study** | Institution, as a separate decision | Step 1 onwards | Not drafted |
| 5 | Consent form in Gujarati and English | Institution, lawyer, fluent speaker | Any field photo | Draft |
| 6 | Consent of each farmer | Farmer | Each farm | None |
| 7 | Farmer **as photographer** | Farmer | Farmers' own photos | **New.** The present form covers the farm. Whoever takes a photo may own rights in it |
| 8 | Agreement of each collector | Collector | Each photo | Draft |
| 9 | Adult volunteers in photos | Each person | Non-plant photos with people | **New.** No form exists |
| 10 | Owners of animals, buildings and equipment | Owner | Those photos | **New.** No form exists |
| 11 | Two reviewers, and an agronomist or botanist with checked credentials | Project lead | Labels | Not found |
| 12 | Permission to **train** | Project lead, separately | Every experiment, also with old photos | **Not given** |
| 13 | Permission to open the locked test | Project lead | Final test | Later |
| 14 | Internal pilot, then use by farmers | Project lead and institution, two decisions | After a pass | Later |

## Which use needs which permission

| Use | Old public photos | New field photos |
| --- | --- | --- |
| Research test | Allowed as before, research only | `testing_only` or more |
| Training for research | Only after approval 12. Rights unresolved for anything else | `training` or more, and approval 12 |
| Developing a product | **No** | `commercial_use = product_development`, plus institutional and legal approval |
| Selling a product | **No** | `commercial_use = commercial_deployment`, plus further approvals |

- The project may become commercial one day. **No dataset or model is cleared for that today.** See the [acceptance policy](../../agricultural-intelligence/commercial-readiness/04_COMMERCIAL_DATA_ACCEPTANCE_POLICY.md).
- A locked test photo needs only `testing_only`. If a product is planned, tests for it also need `product_development`.
- Ask every farmer about all uses at the start. Asking again years later is hard.

## Privacy

| Record | Do not record |
| --- | --- |
| Farm, plant, visit and session codes | Farmer's name in any table |
| District, taluka, village code | Village name, exact position |
| Phone model, date | Phone number, device or serial number |
| Crop, stage, variety | Faces, number plates, documents, house numbers |

- Turn off the position in the camera. The present tool warns if a photo still has one.
- **Farmers' own photos need extra care.** They come from private phones. Copy only the chosen photos, by cable, in front of the farmer.
- Public datasets also contain positions: 2,127 cotton and 714 tomato photos. Do not publish or copy them.
- A farmer can withdraw. For a locked photo, the data keeper removes it and reports the new number.
- The [data protection requirements](../../agricultural-intelligence/phase-3-approvals/DATA_PROTECTION_REQUIREMENTS.md) apply. Most duties start on 13 May 2027.

## What waits for what

| Work | Can start when |
| --- | --- |
| Adding the missing fields to tables and tools | Approval 1 |
| Research steps 1 and 2 with old photos | Approval 12 |
| Two-farm pilot | The [list for the pilot](../../agricultural-intelligence/phase-3-approvals/TWO_FARM_PILOT_READINESS_PLAN.md#must-be-done-first) is done |
| Step 1: 10 farms for each crop | Pilot passed, approvals 3 to 8 and 11 |
| Non-plant photos of soil, tools and objects on the institution's own land | Approvals 1 and 3 |
| Non-plant photos with people or animals | Also approvals 9 and 10 |
| Training with new photos | Approval 12, step 1 finished |
| Locked farms | Parts assigned, data keeper named, limits fixed |
| Locked test | Model frozen, approval 13 |

## Still blocked

| Blocked | By |
| --- | --- |
| Gujarat photos | No approval, no farms, no season before mid-2027 |
| Real non-plant photos | 650 files lost. Downloading them again was not part of this task |
| Expert labels | No expert |
| Knowing how alike farms are | Needs step 1 |
| A valid independent test | All of the above |

**Season:** the present plan expects field work from June to November 2027. 30 locked farms *and* 35 others for each crop will hardly fit into one season with a small team. Two seasons are more realistic. That also tests a second year.

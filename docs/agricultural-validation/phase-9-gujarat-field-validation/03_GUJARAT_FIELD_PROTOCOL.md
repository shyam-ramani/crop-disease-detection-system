# Phase 9 — Gujarat field protocol

For: the project lead, collectors and the data keeper. Date: 27 December 2026.

**Status: field work is blocked. No permission has been given, no farm has been approached, and 0 observations exist.**

This page defines what one field observation is and what must be written down. The steps of a farm visit are in the
[collection guide](../../agricultural-intelligence/field-collection/README.md). Diseases, places and dates are in the
[collection plan](../../agricultural-intelligence/field-collection/GUJARAT_FIELD_COLLECTION_PLAN.md).

## 1. Before the first visit

- [ ] The project lead has allowed field work in writing
- [ ] The institution has approved the consent form and its Gujarati text
- [ ] Every photographer has signed the collector agreement
- [ ] Enough qualified experts have agreed in writing, and the [review policy](02_EXPERT_REVIEW_PROTOCOL.md#7-review-policy-six-open-decisions) is signed
- [ ] The [number of farms](09_STATISTICAL_ANALYSIS_PLAN.md#3-how-many-plants-and-farms) and the farm selection are agreed
- [ ] The private folder is encrypted, backed up and outside Git
- [ ] The [two-farm pilot](../../agricultural-intelligence/phase-3-approvals/TWO_FARM_PILOT_READINESS_PLAN.md) has passed

None of these is done today.

## 2. One observation

**One observation is one plant on one visit.** It may have several photos. A second visit to the same plant is a new observation with the same plant code.

| Level | Example | Rule |
| --- | --- | --- |
| Farm group | `FGRP_GJ_001` | Farms with one owner, a shared boundary or shared seed. They count as one |
| Farm | `FARM_GJ_001` | A code, never a name |
| Field | `FARM_GJ_001_F01` | Numbered by the collector |
| Plant | `FARM_GJ_001_P012` | Same code on every visit |
| Visit | `FARM_GJ_001_V1` | One day on one farm |
| Observation | `OBS_GJ_0001` | One plant, one visit |

**Crops and stages**

| Crop | `growth_stage` |
| --- | --- |
| Cotton | `seedling`, `squaring`, `flowering`, `boll_development`, `boll_opening`, `unknown` |
| Groundnut | `seedling`, `vegetative`, `flowering`, `pegging`, `pod_development`, `maturity`, `unknown` |

If a visited plant turns out to be another crop, `crop` is `wheat`, `chilli`, `other` or `unknown`. Such a row is counted, but not used for results. Photos that are
taken to test wrong crops go into a [separate table](05_IMAGE_COLLECTION_STANDARD.md#7-photos-that-the-model-should-not-name).

## 3. Five kinds of cases

| Kind | How it is recorded | Who decides |
| --- | --- | --- |
| **Healthy** | `condition_label` is `healthy`. It is proven only after an expert's approval | Collector first, then experts |
| **Suspected** | A disease code, and `label_certainty` is `suspected` | Collector. **This is a guess and is never used to test the model** |
| **Confirmed** | `expert_confirmed` or `laboratory_confirmed` | Experts with valid approvals. `laboratory_confirmed` also needs a complete laboratory record of the same plant and visit |
| **Uncertain** | `uncertain`, or the labels `mixed`, `other` or `unusable_photo` | Collector or expert |
| **Unknown disease** | `unknown` in the field, `unknown_unresolved` after an expert could not name it | Collector, then experts |

- **Do not assume that a laboratory is available.** None has agreed yet.
- Ten diseases, such as bud necrosis, cannot be confirmed from a photo. Without a laboratory they stay `suspected`, even if two experts agree.
- "Unknown" is a good answer. A guess is worse.
- `expert_verification` must match the review records. The program compares both and reports every difference.
- If the experts agree on another label than the collector, the row must be corrected. The collector's first guess stays in the photo table.

## 4. What must be written down

| Needed | Where |
| --- | --- |
| Observation, crop, label, certainty | `observation_id`, `crop`, `condition_label`, `label_certainty` |
| Date, and time if known | `observed_on`, `observed_time` (Indian time) |
| Place | `region` (Gujarat), `district`, `farm_id`, `farm_group_id`, `field_id` |
| Plant | `plant_id`, `visit_id`, `growth_stage` |
| Photos | `image_ids`, `capture_device`, `capture_method` |
| Who observed | `observer_role`: a role, never a name |
| Proof of the label | `expert_verification`, `lab_sample_id` |
| Sensors | `environment_series_id`, `sensor_calibration` |
| Origin | `data_origin` (`gujarat_field`), `consent_ref`, `dataset_version`, `provenance_ref` |

All columns and allowed values: [data schema](10_FIELD_DATA_SCHEMA.md). `provenance_ref` is the number of the paper sheet or file, so that every row can
be traced back.

An observation can be recorded without a photo and without a sensor. It cannot be recorded without consent, date, district and origin.

## 5. Field surveys: also record what was not found

One sick plant shows that a disease is present. It does not show how common it is, and it says nothing about fields without it. Therefore each visit
also gets one row in `field_surveys.csv` for each condition that was looked for.

| Rule | Reason |
| --- | --- |
| Choose plants at random, or walk a fixed pattern and take every n-th plant | Plants chosen for convenience say nothing about how common a disease is |
| Write down how many plants were inspected and how many were affected | |
| Write `0` if the condition was looked for and not found | An empty row is not an absence |
| Name the observations that confirm the condition | A count without proof stays a suspicion |
| If you see the condition on a plant that was not counted, record this plant as an observation too | Otherwise the field looks free of it |

These rows are also needed to test a [risk rule](08_ENVIRONMENTAL_AND_RISK_VALIDATION.md).

## 6. Order of work

| Step | Who | Tool |
| --- | --- | --- |
| 1. Consent, then visit, photos and paper sheet | Collector | [Collection guide](../../agricultural-intelligence/field-collection/README.md) |
| 2. Fill in the photo tables on the same day, and check them | Collector | `field_dataset.py check` |
| 3. Prepare the observations from the photo table | Data keeper | `python -m ml.field_validation draft` |
| 4. Fill in what the photos cannot tell: field, role, method, sheet number | Collector | By hand. The program leaves these cells empty |
| 5. Check everything together | Data keeper | `python -m ml.field_validation check` |
| 6. Blind review | Experts | [Expert protocol](02_EXPERT_REVIEW_PROTOCOL.md) |

A row with a problem is reported, never repaired. Results are calculated only when no problem is left.

## 7. Privacy

- Record as little about people as possible. Names, phone numbers and addresses stay on the signed form.
- **No table here has a place for coordinates.** If the farm app stores them, they stay there, protected, and never reach a report.
- Public reports name districts at most. If only a few farms of a district take part, name the region instead. The project lead sets this limit.
- Turn off location in the camera app.
- Do not ask for more. A detail that no test needs is not collected.

More: [consent and data governance](04_CONSENT_AND_DATA_GOVERNANCE.md).

## 8. When to stop

| Situation | Do this |
| --- | --- |
| Consent is unclear, or the farmer hesitates | Take no photo. Thank the farmer and leave |
| The farmer withdraws | Write the date in `withdrawal_date` on the same day. The program then reports every observation, survey and sensor history of this farm |
| Many plants look the same and nobody knows why | Tell the project lead on the same day |
| The farmer asks for treatment | Give no advice. Name the nearest KVK |
| A person, name or number plate is in the photo | Delete the photo and its row at once |

## 9. What must never happen

- Observations, farms, consents or labels that somebody made up
- Photos from the internet or from older datasets in this dataset
- Test rows in a dataset of real observations. The program refuses them
- A photo of a plant in India counted as a photo from Gujarat

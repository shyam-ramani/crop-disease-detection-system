# Phase 9 — Field data schema

For: the data keeper, collectors, developers and Member 2. Date: 27 December 2026. Schema version 1.0.0.

**Five new tables stand beside the eight photo tables that already exist. All tables are empty: there is no real row anywhere.**

The rules are in [tables.json](../../../ml/field_validation/schemas/tables.json), and the program enforces them. If this page and that file differ, the
file is right.

## 1. The folder

```text
D:\private\gujarat_field\        outside Git, encrypted, backed up
  field_validation.json          schema version, and the only allowed origin
  review_policy.json             review rules, not approved
  observations.csv               new: one plant on one visit
  field_surveys.csv              new: how many plants were inspected and affected
  reviewers.csv                  new: who may review
  expert_reviews.csv             new: one answer of one person to one question
  environment_readings.csv       new: raw sensor values
  farm_registry.csv, image_metadata.csv, lab_samples.csv and five more      the photo tables
```

The photo tables are described in their [own specification](../../agricultural-intelligence/field-collection/DATASET_METADATA_SPECIFICATION.md). Create them first with
`field_dataset.py init`, then add the new ones:

```powershell
ml\.venv\Scripts\python.exe -m ml.field_validation init --data-dir "D:\private\gujarat_field"
```

The command refuses a folder inside Git and never replaces a file.

## 2. Real and made-up data

| Rule | How it is enforced |
| --- | --- |
| One dataset has one origin | `field_validation.json` says `gujarat_field` or `synthetic_test`. Every row must say the same |
| Real codes contain `_GJ_`, test codes `_SYN_` | A mixture is an error |
| A photo from the internet or a public dataset belongs to neither | `not_field_data` |
| Test rows never count as evidence | Status and approval gates ignore them. Each result carries a warning |

## 3. `observations.csv`

| Column | Required | Allowed | Meaning |
| --- | --- | --- | --- |
| `observation_id` | Yes | `OBS_GJ_0001` | One plant on one visit |
| `crop` | Yes | `cotton`, `groundnut`, `wheat`, `chilli`, `other`, `unknown` | The crop that stands in the field |
| `condition_label` | Yes | A label, see below | A knowledge base entry, healthy, mixed, other, unknown_unresolved, or unknown while nobody can say |
| `label_certainty` | Yes | `suspected`, `uncertain`, `expert_confirmed`, `laboratory_confirmed` | How the label is known. The last two need records that prove them |
| `observed_on` | Yes | `2027-08-14` | Day of the visit |
| `observed_time` |  | `09:30` | Indian time, if it was written down |
| `region` | Yes | `Gujarat` | State |
| `district` | Yes | One of the 34 districts | District, as on the day of the visit |
| `farm_id` | Yes | `FARM_GJ_001` | Farm code, never a name |
| `farm_group_id` | Yes | `FGRP_GJ_001` | Same code for farms that are not independent of each other |
| `field_id` | Yes | `FARM_GJ_001_F01` | Field code: farm code and field number |
| `plant_id` | Yes | `FARM_GJ_001_P012` | Same code on every visit |
| `visit_id` | Yes | `FARM_GJ_001_V1` | Farm visit |
| `growth_stage` | Yes | Stages of the crop, or `unknown` | Stage of the crop, or unknown |
| `image_ids` |  | `IMG_GJ_0001`, several with `;` | Photo codes from the photo table, separated by ; |
| `capture_device` |  | Text | Phone or camera model. Needed if there are photos |
| `capture_method` |  | `phone_camera`, `digital_camera`, `other` | Needed if there are photos |
| `observer_role` | Yes | `trained_collector`, `extension_worker`, `agricultural_expert`, `farmer`, `project_member` | Role only, never a name |
| `expert_verification` | Yes | `not_reviewed`, `in_review`, `verified`, `conflicting`, `rejected` | Must match what the review records show |
| `lab_sample_id` |  | `LAB_GJ_001` | Needed for laboratory_confirmed |
| `environment_series_id` |  | `ENV_GJ_001` | Sensor history of this field, if there is one |
| `sensor_calibration` | Yes | `no_sensor`, `calibrated`, `not_calibrated`, `unknown` | State of the sensors behind that history. Must match the readings |
| `data_origin` | Yes | `gujarat_field`, `synthetic_test`, `public_dataset`, `internet_image` | Only one origin may stand in one dataset |
| `consent_ref` | Yes | `CONSENT_GJ_001` | Number of the signed form |
| `dataset_version` | Yes | `unreleased` or `1.0.0` | Frozen version the row belongs to |
| `provenance_ref` | Yes | Letters, numbers and `_ . - : / #` | Number of the paper sheet or file the row came from |
| `notes` |  | Text | No personal details |

## 4. `field_surveys.csv`

One row for each condition that was looked for in one field on one visit.

| Column | Required | Allowed | Meaning |
| --- | --- | --- | --- |
| `survey_id` | Yes | `SUR_GJ_001` | One condition, looked for in one field on one visit |
| `farm_id` | Yes | `FARM_GJ_001` | Farm code |
| `farm_group_id` | Yes | `FGRP_GJ_001` | Same code for farms that are not independent of each other |
| `field_id` | Yes | `FARM_GJ_001_F01` | Field code |
| `visit_id` | Yes | `FARM_GJ_001_V1` | Farm visit |
| `crop` | Yes | `cotton`, `groundnut` | Crop in the field |
| `surveyed_on` | Yes | `2027-08-14` | Day of the survey |
| `condition_label` | Yes | A label, see below | The condition that was looked for |
| `selection_method` | Yes | `random_plants`, `systematic_walk`, `convenience` | How the plants were chosen. Convenience says nothing about how common a disease is |
| `plants_inspected` | Yes | Whole number from 1 | Number of plants that somebody looked at |
| `plants_affected` | Yes | Whole number from 0 | 0 records an absence. An empty survey is not an absence |
| `confirming_observations` |  | `OBS_GJ_0001`, several with `;` | Observations that prove the condition in this field |
| `environment_series_id` |  | `ENV_GJ_001` | Sensor history of this field, if there is one |
| `data_origin` | Yes | `gujarat_field`, `synthetic_test`, `public_dataset`, `internet_image` | Only one origin may stand in one dataset |
| `notes` |  | Text | No personal details |

## 5. `reviewers.csv`

The older `expert_registry.csv` lists the experts who label photos. This table also covers sensor specialists, and the area a person knows. Both use
the same code for the same person.

| Column | Required | Allowed | Meaning |
| --- | --- | --- | --- |
| `reviewer_id` | Yes | `EXP_REV_01` | Code. The name stays in the offline file |
| `role` | Yes | `plant_pathologist`, `agricultural_scientist`, `crop_specialist`, `extension_expert`, `sensor_specialist` | See the expert protocol |
| `qualification` |  | Text | Highest relevant degree and years of relevant work. Without it no review counts |
| `crops` |  | `cotton`, `groundnut`, or both with `;` | Crops the person knows from own work |
| `area_known` |  | Text | Districts or regions the person knows from own work |
| `credentials_status` | Yes | `pending`, `verified`, `declined` | Whether the project lead checked the credentials |
| `credentials_checked_on` |  | `2027-08-14` | Day of that check |
| `conflict_of_interest` | Yes | Text | none, or a short description |
| `notes` |  | Text | No personal details |

## 6. `expert_reviews.csv`

A review is never changed or deleted. A new row replaces an old one with `supersedes`.

| Column | Required | Allowed | Meaning |
| --- | --- | --- | --- |
| `review_id` | Yes | `REV_GJ_0001` | One decision of one person |
| `reviewer_id` | Yes | `EXP_REV_01` | Code from reviewers.csv |
| `reviewed_at` | Yes | `2027-08-14T09:30:00+05:30` | Date, time and time zone |
| `review_kind` | Yes | `independent`, `adjudication` | Adjudication: a person who did not review settles a disagreement |
| `category` | Yes | `disease_identity`, `crop_identity`, `symptom_correctness`, `class_ambiguity`, `healthy_or_diseased`, `image_quality`, `geographic_applicability`, `agricultural_claim`, `environmental_relationship`, `management_guidance` | The question. See the expert protocol |
| `subject_type` | Yes | `observation`, `kb_entry`, `risk_rule`, `environment_description` | What was reviewed |
| `subject_id` | Yes | Code | Its code |
| `crop` | Yes | `cotton`, `groundnut`, `other`, `unknown` | For a photo: the crop the reviewer sees |
| `condition_label` |  | A label, see below | For a photo: the reviewer's own label |
| `geographic_scope` | Yes | Text | Gujarat, India or district names, separated by ;. India does not include a statement about Gujarat |
| `evidence_reviewed` | Yes | Text | Photos, sources, field visit or laboratory report the decision rests on |
| `decision` |  | `PENDING_REVIEW`, `APPROVED`, `REJECTED`, `NEEDS_REVISION`, `CONFLICTING_OPINION`, `INSUFFICIENT_INFORMATION` | Never filled in for the reviewer |
| `explanation` | Yes | Text | Why, in the reviewer's own words |
| `certainty` | Yes | `high`, `medium`, `low`, `not_stated` | How sure the reviewer is. A personal judgement, not a probability |
| `conflict_of_interest` | Yes | Text | none, or a short description, for this subject |
| `approval_reference` |  | Text | Given by the login system. Without it an approval does not count |
| `material_version` | Yes | Text | Version the reviewer had in front of them |
| `material_sha256` | Yes | 64 characters | Checksum of exactly that content |
| `valid_until` |  | `2027-08-14` | Last day the approval counts |
| `supersedes` |  | `REV_GJ_0001` | Earlier review of the same person that this one replaces. Both stay in the table |

## 7. `environment_readings.csv`

| Column | Required | Allowed | Meaning |
| --- | --- | --- | --- |
| `reading_id` | Yes | `RDG_GJ_00001` | One value of one sensor at one moment |
| `environment_series_id` | Yes | `ENV_GJ_001` | All sensors of one field |
| `farm_id` | Yes | `FARM_GJ_001` | Farm code |
| `field_id` | Yes | `FARM_GJ_001_F01` | Field code |
| `sensor_id` | Yes | `SEN_GJ_01` | Sensor code |
| `parameter` | Yes | `relative_humidity` and five others | One of the six parameters of the service |
| `measurement_type` | Yes | Fits the parameter | What exactly was measured, such as VOLUMETRIC_WATER_CONTENT |
| `unit` | Yes | Fits the type | Never converted or guessed |
| `value` |  | Number | Empty if the sensor gave none. The row stays, so the gap is visible |
| `measured_at` | Yes | `2027-08-14T09:30:00+05:30` | When the sensor measured, with time zone. Not when the message arrived |
| `received_at` |  | `2027-08-14T09:30:00+05:30` | When the message arrived |
| `calibration_status` | Yes | `CALIBRATED`, `UNCALIBRATED`, `EXPIRED`, `UNKNOWN` | State of the sensor at that time |
| `calibration_ref` |  | Text | Number of the calibration record. Needed for CALIBRATED |
| `data_origin` | Yes | `gujarat_field`, `synthetic_test`, `public_dataset`, `internet_image` | Only one origin may stand in one dataset |

## 8. Labels

- The 38 codes of the knowledge base. The code must belong to the crop.
- `healthy`, `mixed`, `other`, `unknown_unresolved`, `unusable_photo`.
- `unknown`, as long as nobody can say. It can never be "confirmed".

## 9. Problems that the check reports

The check changes nothing. It writes `problems.csv` with a code, the row and an explanation.

| Code | Meaning |
| --- | --- |
| `wrong_columns` | A table is missing or has other columns |
| `missing_metadata` | A required cell is empty |
| `missing_consent`, `consent_withdrawn` | No valid consent for this farm on that day |
| `missing_decision`, `missing_qualification` | A review or a reviewer is not complete |
| `invalid_value`, `invalid_crop`, `invalid_timestamp` | The value is not allowed. A time needs its zone and lies in the past |
| `unknown_disease`, `label_not_for_crop` | The label is unknown, or belongs to the other crop |
| `unknown_geographic_scope` | No district, or a place that is not in Gujarat |
| `personal_data` | A phone number, email address, Aadhaar number or coordinate in a text |
| `synthetic_in_real_data`, `real_code_in_test_data`, `not_field_data` | Origins are mixed |
| `duplicate_id`, `duplicate_observation`, `duplicate_review`, `duplicate_reading` | The same thing twice |
| `plant_changed`, `codes_do_not_match` | Codes contradict each other |
| `differs_from_farm_table`, `differs_from_photo_table`, `differs_from_observation`, `unknown_photo` | Two tables contradict each other |
| `verification_differs`, `label_not_verified`, `laboratory_needed` | The row claims more than the review records or a laboratory show, or another condition than the experts agreed on |
| `sensor_state_differs` | The row names a sensor history that has no reading from this field, or claims another state of calibration than the readings show |
| `unknown_reviewer`, `unknown_subject`, `scope_mismatch`, `invalid_replacement` | A review does not fit its person, subject, crop or predecessor |
| `missing_reading`, `invalid_reading`, `unusual_reading`, `not_calibrated` | A sensor value cannot be used |

## 10. Exports

| Export | Command | Holds |
| --- | --- | --- |
| Photo table for the evaluation tool | `photo-set` | One photo of each plant with a confirmed label, asked for both crops. Photos that two experts could not decide go in without a label |
| Review records of all 38 entries | `knowledge` | Sources, evidence, open questions and review state of each entry |
| Empty review rows | `review-sheet` | What to review, in which version |
| Disagreements | `disagreements` | Every opinion, with its reason |
| Model results | `evaluate` | Counts, results and intervals for each class, and what was left out |
| Sensor comparison | `risk-evidence` | Fields with and without a confirmed disease. Never a limit or a risk level |

Exports hold farm codes. They stay private, like the dataset.

## 11. What the tables cannot show

- Whether a person really saw the plant. `provenance_ref` leads to the paper sheet, and somebody must look at it.
- Whether an absence is true. A `0` in a survey is as good as the inspection.
- The names and borders of districts change. The list has 34 districts, including Vav-Tharad, which was formed in 2025. The row keeps the district as
  on the day of the visit.

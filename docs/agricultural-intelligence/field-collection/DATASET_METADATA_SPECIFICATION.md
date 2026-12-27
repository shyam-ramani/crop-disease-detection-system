# Dataset metadata specification

For the people who keep the field dataset and for developers. Version 1.2.0.

The rules are stored in `ml/experiments/e6_field_collection/field_schema.json`, and the checking tool enforces them. If this page and that file differ, the file is right.

## Folder layout

```text
D:\private\gujarat_field\        outside Git, encrypted, backed up
  dataset_manifest.json
  farm_registry.csv              farms and consent
  collector_registry.csv         photographers
  expert_registry.csv            experts, by code
  image_metadata.csv             one row per photo
  lab_samples.csv                plant samples and laboratory reports
  unknown_cases.csv              unrecognised problems
  duplicate_decisions.csv        similar photos that a person checked
  expert_disagreements.csv       how each disagreement was settled
  raw\FARM_GJ_001\               original photos, never changed
  releases\1.0.0\                frozen versions
```

Create it with this command. It refuses a folder inside Git, or one that is not empty.

```powershell
ml\.venv\Scripts\python.exe ml\experiments\e6_field_collection\field_dataset.py init --data-dir "D:\private\gujarat_field"
```

Keep reports, blinded packages and the case key in other folders.

## Collections

Photos stay in farm folders. The collection comes from the **expert's** label, so a photo never has to move, and a collector's guess never decides where it goes.

| Collection | Which photos |
| --- | --- |
| `awaiting_expert` | No confirmed label yet |
| `healthy` | An expert confirmed a healthy plant |
| `supported_disease` | A confirmed disease that V1 and V2 can name |
| `other_disease` | A confirmed disease that they cannot name, such as grey mildew, target spot or bud necrosis |
| `unknown_or_uncertain` | The expert chose `unknown_unresolved`, `mixed` or `other` |
| `unusable_photo` | The expert could not use it |

Each report counts these for cotton and groundnut separately. Expert-reviewed photos are all those outside `awaiting_expert`. The model's `rosette_virus` class is disputed, so rosette counts as `other_disease`.

**Healthy** plants need `disease_known_status = healthy` and `severity = none`. **Unknown** plants need a row in `unknown_cases.csv`, and are never forced into a disease class.

## Labels

- The 38 disease codes in the [labelling guide](EXPERT_LABELLING_GUIDE.md). The code must match the crop.
- `healthy`, `mixed`, `other`, `unknown_unresolved` and `unusable_photo`.
- Collectors may also write `unknown` in `suspected_condition`.

These diseases need a laboratory report before a label can be `confirmed`. The report must have a complete row in `lab_samples.csv` for **the same plant and visit**. An expert who has seen only photos can say "suspected", never "confirmed":

`COTTON_LEAF_CURL_DISEASE`, `COTTON_TOBACCO_STREAK_VIRUS`, `COTTON_BOLL_ROT_FUNGAL`, `GROUNDNUT_ROSETTE`, `GROUNDNUT_BUD_NECROSIS`, `GROUNDNUT_STEM_NECROSIS`, `GROUNDNUT_PEANUT_CLUMP`, `GROUNDNUT_PEANUT_MOTTLE`, `GROUNDNUT_AFLATOXIN_RISK`, `GROUNDNUT_WEB_BLOTCH`.

## Tables

The templates are in [templates](templates/). They contain headings only. For photos, use [IMAGE_METADATA_TEMPLATE.csv](IMAGE_METADATA_TEMPLATE.csv).

### `farm_registry.csv`

One row per farm.

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `farm_id` | Yes | `FARM_GJ_001` | Farm code |
| `anonymized_farm_code` |  | Text |  |
| `district` | Yes | Text | District |
| `taluka` | Yes | Text | Taluka |
| `village_code` | Yes | `VIL_001` | Code, never the village name |
| `crop_types` | Yes | Text | Crops on the farm, separated by ; |
| `collection_consent_status` | Yes | `verified`, `pending`, `declined`, `withdrawn` | Consent for the farm |
| `collection_start_date` | Yes | Year-month-day, such as `2027-08-14` | First visit |
| `collection_end_date` |  | Year-month-day, such as `2027-08-14` | Last visit |
| `collector_id` | Yes | `COL_01` | Who recorded consent |
| `farm_group_id` | Yes | `FGRP_GJ_001` | Same code for farms with one owner, or that share seed or a boundary |
| `notes` |  | Text | No personal details |
| `consent_record_id` | Yes | `CONSENT_GJ_001` | Number written on the signed paper form |
| `consent_form_version` | Yes | Text | Version printed on the form |
| `consent_date` | Yes | Year-month-day, such as `2027-08-14` | Day the form was signed |
| `image_permission` | Yes | `testing_only`, `training`, `training_and_sharing` | The most the farmer allowed for research, training and sharing. It does not cover commercial use |
| `withdrawal_date` |  | Year-month-day, such as `2027-08-14` | Day consent was withdrawn, if ever |
| `commercial_use` | Yes | `none`, `product_development`, `commercial_deployment` | The furthest commercial step the farmer ticked. It is a permission, not a decision to sell |

### `collector_registry.csv`

One row per photographer.

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `collector_id` | Yes | `COL_01` | Collector code |
| `agreement_status` | Yes | `signed`, `pending` | Photographer's agreement |
| `agreement_date` |  | Year-month-day, such as `2027-08-14` | Day it was signed |
| `trained_on` |  | Year-month-day, such as `2027-08-14` | Day the collector finished the practice session |
| `notes` |  | Text | No personal details |

### `expert_registry.csv`

One row per expert. Codes only; names stay in an offline file.

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `expert_id` | Yes | `EXP_REV_01` | Expert code. The name stays in the offline file |
| `qualification` | Yes | Text | Highest relevant degree |
| `field` | Yes | `plant_pathology`, `virology`, `nematology`, `entomology`, `agronomy`, `soil_science`, `extension` | Main field |
| `institution_type` | Yes | `agricultural_university`, `icar_institute`, `kvk`, `state_department`, `diagnostic_laboratory`, `other` | Type of employer |
| `crops` | Yes | Text | cotton, groundnut, or both separated by ; |
| `credentials_status` | Yes | `pending`, `verified`, `declined` | Whether the project lead checked the credentials |
| `credentials_checked_on` |  | Year-month-day, such as `2027-08-14` | Day of that check |
| `conflict_of_interest` | Yes | Text | none, or a short description such as pesticide company work |
| `notes` |  | Text | No personal details |

### `image_metadata.csv`

One row per photo.

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `image_id` | Yes | `IMG_GJ_0001` | Unique photo code |
| `farm_id` | Yes | `FARM_GJ_001` | Farm code from the farm table |
| `anonymized_farm_code` |  | Text | Optional second farm code from the first kit |
| `image_relative_path` | Yes | `raw/FARM_GJ_001/IMG_GJ_0001.jpg` | File location under the dataset folder |
| `crop_type` | Yes | `cotton`, `groundnut`, `wheat`, `chilli`, `other`, `unknown` | Crop in the photo |
| `plant_part` | Yes | `leaf`, `whole_plant`, `soil_background`, `non_plant_object`, `stem_boll_pod`, `other` | What the photo shows |
| `suspected_condition` | Yes | A label from the list below | The collector's guess. Never used for training |
| `expert_confirmed_label` |  | A label from the list below | Final expert label |
| `expert_review_status` | Yes | `pending`, `confirmed`, `rejected`, `disagreement` | Label review state |
| `disease_known_status` | Yes | `known`, `suspected_unknown`, `confirmed_unknown`, `healthy`, `unverified` | Whether the problem is recognised |
| `collection_date` | Yes | Year-month-day, such as `2027-08-14` | Day the photo was taken |
| `growth_stage` | Yes | Stage list in the [collection guide](README.md#different-stages) | Crop stage |
| `lighting_condition` |  | `bright_sunlight`, `cloudy`, `shade`, `backlit`, `uneven_lighting`, `low_light`, `overexposed`, `indoor` |  |
| `background_type` |  | `dark_soil`, `light_soil`, `red_soil`, `sandy_soil`, `wet_soil`, `dry_soil`, `green_vegetation`, `mixed_vegetation`, `farm_equipment`, `human_hands`, `agricultural_structure`, `sky`, `other` |  |
| `camera_type` | Yes | Text | Phone or camera model |
| `capture_distance` |  | `close_up`, `medium`, `wide` |  |
| `capture_angle` |  | `top_down`, `angled`, `side` |  |
| `image_quality_status` |  | `not_reviewed`, `usable`, `rejected` | Person's decision after looking at a flagged photo |
| `blur_status` |  | Text | Optional note from the quality check |
| `exposure_status` |  | Text | Optional note from the quality check |
| `consent_status` | Yes | `verified`, `pending`, `missing`, `withdrawn` | Consent for this photo |
| `collector_id` | Yes | `COL_01` | Collector code from the collector table |
| `original_sha256` | Yes | 64 characters | Fingerprint of the original file, taken on the day of transfer |
| `duplicate_group_id` |  | Text | Optional group code for copies |
| `dataset_partition` | Yes | `unassigned`, `train`, `validation`, `test`, `field_holdout` | Group for training or testing, decided by farm |
| `notes` |  | Text | No personal details |
| `plant_id` | Yes | `FARM_GJ_001_P012` | One code per plant, on every visit |
| `visit_id` | Yes | `FARM_GJ_001_V1` | Farm visit |
| `photo_view` | Yes | `leaf_upper`, `leaf_lower`, `symptom_close_up`, `whole_plant`, `other_part` | View of the plant |
| `variety` | Yes | Text | As the farmer names it, or unknown |
| `days_after_sowing` | Yes | Number or `unknown` | Number, or unknown |
| `severity` | Yes | `none`, `mild`, `moderate`, `severe`, `unknown` | See the severity table in the guide |
| `recent_sprays` | Yes | Text | Product and date, none or unknown |
| `image_permission` | Yes | `testing_only`, `training`, `training_and_sharing` | What the farmer allowed. Never more than the farm table says. It does not cover commercial use |
| `expert_id` |  | `EXP_REV_01` | Code of the expert who gave the final label |
| `expert_label_date` |  | Year-month-day, such as `2027-08-14` | Day of the final label |
| `expert_confidence` |  | `high`, `medium`, `low` |  |
| `second_expert_id` |  | `EXP_REV_01` | Code of the second expert |
| `second_expert_label` |  | A label from the list below | The second expert's own label |
| `lab_test` |  | Text | Method used |
| `lab_result` |  | A label from the list below | Disease the laboratory named, or unknown_unresolved |
| `commercial_use` | Yes | `none`, `product_development`, `commercial_deployment` | What this photo and its labels may be used for commercially. Never more than the farm table says |

### `lab_samples.csv`

One row per plant sample sent to a laboratory. Every handover is recorded.

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `lab_sample_id` | Yes | `LAB_GJ_001` | Sample code, also written on the packet |
| `plant_id` | Yes | `FARM_GJ_001_P012` | The plant the sample came from |
| `visit_id` | Yes | `FARM_GJ_001_V1` | Farm visit |
| `crop_type` | Yes | `cotton`, `groundnut` | Crop |
| `suspected_label` | Yes | A label from the list below | What was suspected from the symptoms. Not a diagnosis |
| `sample_part` | Yes | Text | What was collected, as the laboratory asked |
| `collected_on` | Yes | Year-month-day, such as `2027-08-14` | Day the sample was taken |
| `collector_id` | Yes | `COL_01` | Who took it |
| `storage` | Yes | Text | How it was kept until handover |
| `handed_over_on` |  | Year-month-day, such as `2027-08-14` | Day it left the team |
| `handed_over_by` |  | `COL_01` | Who handed it over |
| `laboratory_code` |  | `LAB_01` | Code for the laboratory. Its name stays in the offline file |
| `received_on` |  | Year-month-day, such as `2027-08-14` | Day the laboratory received it |
| `condition_received` |  | `acceptable`, `damaged`, `rejected` | The laboratory's judgement |
| `test_method` |  | Text | As written in the report |
| `controls_passed` |  | `yes`, `no`, `not_stated` | Whether the report says the test's own controls worked |
| `result_label` |  | A label from the list below | Disease the laboratory named, or unknown_unresolved |
| `reported_on` |  | Year-month-day, such as `2027-08-14` | Day of the signed report |
| `report_id` |  | Text | Number on the signed report |
| `notes` |  | Text | No personal details |

### `unknown_cases.csv`

One row per photo of an unrecognised problem.

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `unknown_case_id` | Yes | `UNK_GJ_0001` | Case code |
| `image_id` | Yes | `IMG_GJ_0001` | Photo code |
| `farm_id` |  | Text |  |
| `crop_type` |  | Text |  |
| `unknown_category` |  | Text |  |
| `suspected_condition` |  | Text |  |
| `expert_confirmed_label` |  | Text |  |
| `expert_review_status` |  | Text |  |
| `disease_known_status` |  | Text |  |
| `symptom_description` | Yes | Text | What you see, in plain words |
| `severity_notes` |  | Text |  |
| `requires_lab_confirmation` |  | Text |  |
| `notes` |  | Text |  |

### `duplicate_decisions.csv`

Result of looking at two similar photos.

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `image_id_a` | Yes | Text |  |
| `image_id_b` | Yes | Text |  |
| `decision` | Yes | `same_subject`, `different_subject` | Result of looking at both photos |
| `decided_by` | Yes | Text | Collector or expert code |
| `decided_on` | Yes | Year-month-day, such as `2027-08-14` |  |

### `expert_disagreements.csv`

One row per plant where two experts differed.

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `plant_id` | Yes | Text |  |
| `visit_id` | Yes | Text |  |
| `expert_a` | Yes | Text |  |
| `label_a` | Yes | A label from the list below |  |
| `expert_b` | Yes | Text |  |
| `label_b` | Yes | A label from the list below |  |
| `status` | Yes | `open`, `resolved`, `unresolved` |  |
| `final_label` |  | A label from the list below |  |
| `adjudicator_id` |  | `EXP_REV_01` |  |
| `decided_on` |  | Year-month-day, such as `2027-08-14` |  |
| `reason` |  | Text | Why this label was chosen |
| `reasoning_a` |  | Text | The first expert's reason |
| `reasoning_b` |  | Text | The second expert's reason |

## Tracing a photo

Every photo leads to a farm, a signed form, a photographer and an unchanged file:

`image_id` → `farm_id` → `consent_record_id` → paper form
`image_id` → `collector_id` → signed agreement
`image_id` → `original_sha256` → the original file
`plant_id` and `visit_id` → `lab_sample_id` → `report_id` → the signed laboratory report

Take the fingerprint on the day of transfer. This command prints one for each photo:

```powershell
Get-ChildItem "D:\private\gujarat_field\raw" -Recurse -File | Get-FileHash -Algorithm SHA256 | ForEach-Object { "$($_.Hash.ToLower()) $($_.Path)" }
```

## Commercial use

`commercial_use` is separate from `image_permission`. It covers the photo, its labels and its plant details.

| Value | Meaning |
| --- | --- |
| `none` | Research only. Must not help to build, test or sell a product |
| `product_development` | May help to build and test a product. It must not be part of a product that is sold |
| `commercial_deployment` | The farmer also allowed a product that learned from it to be sold |

The check refuses a photo marked for more than the farmer allowed. It counts photos with each permission, and `photo_status.csv` shows the answer for each one. **These counts show what farmers permitted. They never mean that a commercial step is approved.**

## Changes

| Version | Change |
| --- | --- |
| 1.2.0, 26 December 2026 | `commercial_use` now has three values instead of `yes` and `no`, to keep developing and selling apart |
| 1.1.0, 26 December 2026 | Added `commercial_use`, the `lab_samples` table, and the experts' reasons in `expert_disagreements` |
| 1.0.0, 26 December 2026 | First version. No data was ever stored with it, so nothing needs converting |

## Versions

- `freeze` works only when the check finds no errors. It copies the tables and records a fingerprint of every photo.
- A version is never overwritten. After any change, freeze a new one, such as `1.0.1` for a corrected label or `1.1.0` for new farms.
- `verify` lists every file that is now missing or different.
- Every experiment must name the dataset version it used.

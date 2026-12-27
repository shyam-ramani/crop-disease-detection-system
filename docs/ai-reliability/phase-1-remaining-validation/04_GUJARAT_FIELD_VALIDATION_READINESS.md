# 04. Gujarat field test: prepared, but blocked

For the project lead and the institution. 26 December 2026. This page is not legal advice.

> **The field test has not started and cannot start.** There is no approval, no farm, no expert and no Gujarat photo. Nobody was contacted.
>
> **We therefore do not know how V1 works in Gujarat.** Tests on public photos cannot answer this.

## Readiness checklist

| Item | Status | Who | Document |
| --- | --- | --- | --- |
| Approval of the institution | **Not requested.** Draft for two farms only | Project lead | [Request](../../agricultural-intelligence/phase-3-approvals/INSTITUTIONAL_APPROVAL_REQUEST.md) |
| Approval for a larger study | **Not drafted** | Project lead | [Approvals](../generalizable-crop-check/07_APPROVALS_AND_COLLECTION_DEPENDENCIES.md) |
| Permission to enter each farm | None | Farmer | [Pilot plan](../../agricultural-intelligence/phase-3-approvals/TWO_FARM_PILOT_READINESS_PLAN.md) |
| Farmer consent | Draft form, not legally checked | Institution, lawyer | [English](../../agricultural-intelligence/phase-3-approvals/CONSENT_FORM_REVIEW_COPY_ENGLISH.md), [Gujarati](../../agricultural-intelligence/phase-3-approvals/CONSENT_FORM_REVIEW_COPY_GUJARATI.md) |
| Farmer as photographer; people in photos; owners | **No form** | Institution, lawyer | [Approvals](../generalizable-crop-check/07_APPROVALS_AND_COLLECTION_DEPENDENCIES.md) |
| Collector agreement | Draft | Collectors | [Agreement](../../agricultural-intelligence/field-collection/COLLECTOR_AGREEMENT.md) |
| Data use and keeping time | Policy ready, legal answers open | Lawyer | [Requirements](../../agricultural-intelligence/phase-3-approvals/DATA_PROTECTION_REQUIREMENTS.md) |
| Two experts | **Not found** | Project lead | [Invitation draft](../../agricultural-intelligence/phase-3-approvals/EXPERT_INVITATION_PACKAGE.md) |
| Checked credentials | None | Project lead | Same |
| Review of disease labels | Method ready | Experts | [Guide](../../agricultural-intelligence/field-collection/EXPERT_LABELLING_GUIDE.md) |
| How to take photos | Ready | Collectors | [Collection plan](../../agricultural-intelligence/field-collection/GUJARAT_FIELD_COLLECTION_PLAN.md) |
| Check of the tables | **Ready and tested** | Member 1 | [Specification](../../agricultural-intelligence/field-collection/DATASET_METADATA_SPECIFICATION.md) |
| Check that test sources are separate | **Ready and tested, new** | Member 1 | [Tool](../../../ml/experiments/e6_field_collection/check_source_separation.py) |
| Private encrypted storage | **Not set up** | Data keeper | Pilot plan |
| Test protocol | Written, not approved | Project lead, statistician | [Protocol](../generalizable-crop-check/04_SOURCE_SEPARATED_EVALUATION_PROTOCOL.md) |

**Season:** the next cotton and groundnut season runs from about June to November 2027. Approvals and forms are needed before it.

## How many farms?

The documents name different numbers because they answer different questions.

| Stage | Farms | Question it can answer |
| --- | ---: | --- |
| [Pilot](../../agricultural-intelligence/phase-3-approvals/TWO_FARM_PILOT_READINESS_PLAN.md) | 2 | Does the process work? Says nothing about the model |
| [Collection plan](../../agricultural-intelligence/field-collection/GUJARAT_FIELD_COLLECTION_PLAN.md) | 10 in 3 districts | A first, rough picture |
| [Crop check plan](../generalizable-crop-check/08_FINAL_GENERALISED_CROP_CHECK_PLAN.md) | 65 to 105 farm groups for each crop, 30 to 40 of them locked | Can a crop check be trusted in new places? |

**The 30 locked farms stay as a proposed target of our study design until someone independent has checked them.** They are not a general minimum. They follow from our own assumptions:

- the pass mark that we chose,
- photos of one farm are moderately alike (0.1, a guess),
- a good model should pass in about 9 of 10 tests.

Measure the real likeness after 10 farms. Then ask a statistician to check the number again. We do not reduce it before that.

## Keeping test photos separate

| Belongs together, never in two parts | Checked by |
| --- | --- |
| Farm, and farms that share owner, field or seed (farm group) | [field_dataset.py](../../../ml/experiments/e6_field_collection/field_dataset.py) |
| Same plant, repeated visits, exact copies | field_dataset.py |
| Near copies | Both |
| Same person, phone and day | **New tool** |
| A whole dataset or partner | Protocol, by hand |

```
ml\.venv\Scripts\python.exe ml\experiments\e6_field_collection\check_source_separation.py --data-dir D:\private\gujarat_field
```

The tool also counts, for each crop, the farm groups, plants, **new** districts and **new** phones of the locked part, and compares them with the plan. It opens no photo and shows no label or model answer. So it can be used while the test is closed.

**Watch out:** `field_dataset.py split` already works with 5 farm groups and 2 test groups. That is enough for the program, but far below the plan. Always run the new tool as well.

### Parts in the table

| Plan | Value in the table |
| --- | --- |
| Training | `train` |
| Tuning | `validation` |
| Development test | `test` |
| Locked test | `field_holdout` |

The crop check plan says that the table has no values for the last two. That is not quite right: they exist under other names.

### Still missing in the table

Kind of photographer, kind of photo, code of the main photo, level of certainty of the crop label, species, place code. Adding them changes the agreed specification, so it waits for approval of the crop check plan.

## What the first result must report

1. Separate numbers for each crop, district and farm.
2. Labels from two experts who did not see V1's answers.
3. How often V1 names something, how often it is right, and how often a sick plant is shown as healthy.
4. Unknown diseases, poor photos and wrong photos, each apart.
5. Intervals that respect farms.
6. Every photo that was left out, and why.

## Status

| | |
| --- | --- |
| Inspected | Collection plan, consent, approvals, pilot, crop check plan, table tools |
| Missing | Approvals, consent, farms, experts, storage, photos |
| Why blocked | These steps need people and institutions, and nobody may be contacted yet |
| **Next action** | Project lead decides on the request for the two-farm pilot and names who sends it |

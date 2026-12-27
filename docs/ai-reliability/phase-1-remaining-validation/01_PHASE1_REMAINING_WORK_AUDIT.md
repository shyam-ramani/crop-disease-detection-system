# 01. What was left for Member 1 in Phase 1

For the project lead and the AI team. 26 December 2026. Branch `phase-2-field-validation`, commit `c7e66c8` plus uncommitted work.

> **The tools and plans for the open Phase 1 work are now ready. The evidence itself is still missing.** It needs real photos, experts, a Linux computer and decisions by the project lead.

## Overview

| Work | At the start | Now | Still blocked by |
| --- | --- | --- | --- |
| [A. Real non-plant photos](02_REAL_NON_PLANT_VALIDATION_READINESS.md) | The old set is lost | Photo specification and test tool ready | Permission to download or take photos |
| [B. Poor photos](03_POOR_QUALITY_PHOTO_VALIDATION.md) | Known to look only at the middle | Measured on 1,940 real photos | No photos that people judged as poor |
| [C. Gujarat](04_GUJARAT_FIELD_VALIDATION_READINESS.md) | Plans in several places | One checklist, and a tool that checks if sources are separate | Approvals, consent, experts, season |
| [D. Early leaf spot labels](05_EARLY_LEAF_SPOT_EXPERT_REVIEW.md) | A few doubtful photos known | 61 photos packed for two experts, answers hidden | No experts, no approval |
| [E. Limit for "healthy"](06_GROUNDNUT_HEALTHY_THRESHOLD_ANALYSIS.md) | One finding about sick plants called healthy | Five limits compared | Depends on D and on new photos |
| [F. Linux](07_LINUX_COMPATIBILITY_REPORT.md) | Never tested | Checked as far as Windows allows | No Linux computer |
| [G. Integrated audit](08_INTEGRATED_AI_RELIABILITY_AUDIT.md) | – | All 15 points checked | – |

## What the audit corrected

| Earlier belief | What we found |
| --- | --- |
| Six early leaf spot labels are doubtful | No document names six. Four are named. Up to 33 more deserve a look |
| The lost non-plant set had no plants | At least some of its photos show flowers, leaves or trees |
| Checking the whole photo would be the safer photo check | It would also warn about good close-ups with a soft background |
| A stricter limit for "healthy" looks clearly better | Most of the gain rests on early leaf spot labels that no expert has checked, and many look doubtful |
| Every groundnut training photo shows a plant | One shows a wooden post, and it is labelled early leaf spot |

## New files

No existing file was changed. Everything is uncommitted.

| File | Purpose |
| --- | --- |
| [evaluate_photo_set.py](../../../ml/evaluation/evaluate_photo_set.py) | Checks and scores collected non-plant, other-crop and poor photos |
| [analyse_quality_check.py](../../../ml/evaluation/analyse_quality_check.py) | Measures the photo check |
| [analyse_healthy_threshold.py](../../../ml/evaluation/analyse_healthy_threshold.py), [results](../../../ml/evaluation/healthy_threshold_analysis.json) | Compares limits for "healthy" |
| [build_leaf_spot_review.py](../../../ml/experiments/e6_field_collection/build_leaf_spot_review.py) | Builds the expert review and joins the answers |
| [check_source_separation.py](../../../ml/experiments/e6_field_collection/check_source_separation.py) | Checks that field photos for testing are really independent |
| Seven test files | Four in [ml/experiments/e6_field_collection](../../../ml/experiments/e6_field_collection), three in [ai-service/tests](../../../ai-service/tests) |
| This folder | Ten reports |

## Limits of this work

- No new photo, dataset or model was downloaded. No model was trained.
- No live behaviour was changed: no limit, no label, no photo check.
- We are not plant experts. Where we describe a photo, we describe the photo and not the disease.
- All model results come from public datasets. **None says how V1 works in Gujarat.**

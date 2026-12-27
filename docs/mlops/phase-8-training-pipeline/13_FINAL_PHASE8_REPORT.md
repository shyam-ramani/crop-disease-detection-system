# Phase 8 — Final report

For: the project lead and the project team. Date: 26 December 2026.

**Status: technically complete and integration-ready, for research use on one computer. The whole process works from dataset to approval. No model can be approved
yet, because people must first name approvers, agree on limits and settle two licence conflicts.**

## What exists now

One command takes a registered dataset through checks, frozen split, training, evaluation, calibration, error analysis and comparison, and puts the model
on a list. Then it waits for people. After approval, it builds a package for Member 2. It deploys nothing.

**V1 is still the default and V2 is still off.** No V1 or V2 file, class, limit or live setting was changed. No disease model was trained.

## Main findings

1. The old V1 training script would overwrite the V1 weights if someone ran it again. It is unchanged. **Do not run it.** Use the pipeline.
2. V1 and V2 cannot be compared on the V2 test set: V1 learned from 404 of 486 cotton and 619 of 715 groundnut photos. The pipeline now refuses to
   use such a comparison for a decision.
3. The new measuring code gives the same results for V1 and V2 as the earlier reports.
4. Both research datasets stop at "a person must decide": two licence conflicts, and 30 cotton photos with two labels.
5. No dataset records farms. No result shows how a model works on a new farm.

## Acceptance criteria

| # | Criterion | Result | Evidence |
| --- | --- | --- | --- |
| 1 | Initial audit | Met | [Page 01](01_INITIAL_AUDIT.md) |
| 2 | Datasets can be registered | Met | [Page 02](02_DATASET_INGESTION_AND_VALIDATION.md); tried with both real datasets |
| 3 | Datasets are checked | Met | Page 02 |
| 4 | Origin is recorded | Met | Page 02 |
| 5 | Unclear licences are kept visible | Met | Page 02 |
| 6 | Copies and leakage are checked | Met, with limits | [Page 03](03_DATA_LEAKAGE_AND_SPLIT_STRATEGY.md) |
| 7 | Splits can be repeated | Met | Page 03 |
| 8 | Test photos are kept apart | Met | Page 03 |
| 9 | Photo preparation has a version | Met | [Page 04](04_PREPROCESSING_AND_TRAINING.md) |
| 10 | Training can be repeated | Met on this computer | Page 04 |
| 11 | Results have their own place | Met | [Page 08](08_PIPELINE_ORCHESTRATION.md) |
| 12 | Results for each class | Met | [Page 05](05_EVALUATION_AND_CALIBRATION.md) |
| 13 | Separate calibration | Met | Page 05 |
| 14 | Error analysis | Met | [Page 06](06_ERROR_ANALYSIS_AND_BASELINE_COMPARISON.md) |
| 15 | Traceable comparison | Met | Page 06 |
| 16 | Model list with versions | Met | [Page 07](07_MODEL_REGISTRY_AND_APPROVAL.md) |
| 17 | Approval by a person is required | Met; the identity is not proven by a login | Page 07 |
| 18 | Automatic deployment is impossible | Met: no such function exists | Page 08 |
| 19 | V1 and V2 unchanged | Met | 52 model and data checksums, 32 backup files |
| 20 | Tests pass | Met | [Page 10](10_TEST_RESULTS.md) |
| 21 | Handoff to Member 2 | Met | [Page 12](12_MEMBER_2_INTEGRATION_HANDOFF.md) |
| 22 | Git state kept | Met | Nothing staged, committed or removed |

## What blocks the first approved model

| Blocker | Who |
| --- | --- |
| Name reviewers and approvers | Project lead |
| Agree on the nine limits before a run | Project lead, experts |
| Settle the licence conflicts of the Ripon and Sasmal photos | Authors, lawyer |
| Decide on 30 cotton photos with two labels | Expert |
| Collect photos with farm codes, for an honest test | Team, after its approvals |

All limits are on [page 11](11_KNOWN_LIMITATIONS.md). Cloud points are on [page 09](09_CLOUD_READINESS.md).

## Next task in the roadmap

The repository has no separate Member 1 roadmap and no numbered phase after this one. In
[`FINAL_SOFTWARE_REMAINING_ROADMAP.md`](../../FINAL_SOFTWARE_REMAINING_ROADMAP.md), the first open critical task led by Member 1 is **CRIT-3: put the AI
service into a container and connect it to Docker Compose**. The service still has no Dockerfile. Docker files were outside all tasks so far, so
this needs the project lead's yes and an agreement with Member 2.

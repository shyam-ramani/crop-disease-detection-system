# 08. Final check of the whole AI service

For the project lead, the AI team and Member 2. 26 December 2026.

> **All 15 points are met on the AI side.** Models, limits, V1 as default and V2 off are unchanged.
>
> **V1 can still name a disease, or "healthy", for a photo of the wrong crop.** This is known and not solved.

## The 15 points

| # | Point | Result | Evidence |
| ---: | --- | --- | --- |
| 1 | V1 is the default | Met | The service loaded cotton and groundnut 1.0.0 |
| 2 | V2 is off | Met | `/ready` shows `v2_enabled: false`. The V2 address answers `V2_DISABLED` |
| 3 | No limit changed | Met | 52 of 52 model, settings and table files identical |
| 4 | `crop_identity_checked` is false | Met | In all 7 live answers. The [data format](../../../ai-service/app/schemas/prediction.py) refuses `true` |
| 5 | Warning for poor photos | Met | Live test below |
| 6 | `do_not_rely_on_prediction` | Met | True for each answer that was not accepted, false for each accepted one |
| 7 | Only accepted answers count as accepted | Met | A label to show exists only with `ACCEPTED` |
| 8 | Unsure is never turned into "healthy" | Met | Other answers have no label to show. **But a wrong photo can be a sure "healthy"** |
| 9 | Advice is separate from the answer | Met | The prediction holds no treatment advice |
| 10 | API still compatible | Met | Contract tests with the backend passed |
| 11 | MPO camera photos work | Met | Tests passed |
| 12 | No model file changed | Met | Same as 3, and 32 of 32 files equal to the backup |
| 13 | Nothing downloaded | Met | No dataset and no model |
| 14 | Member 2's files untouched | Met | No change in backend, frontend, IoT, Docker or automatic checks |
| 15 | No user work lost | Met | All 236 files that we fingerprinted at the start are the same |

Points 3, 12, 14 and 15 were checked again after these reports were written.

## Live test

| Photo | Sent as | Answer | Status | Do not rely |
| --- | --- | --- | --- | --- |
| Cotton leaf | Cotton | Fusarium wilt 0.9998 | Accepted | No |
| Groundnut leaf | Groundnut | Rust 0.998 | Accepted | No |
| Same leaf, blurred | Groundnut | Late leaf spot 0.889, hidden | Needs review, `BLURRY` | **Yes** |
| Other crop | Cotton | Herbicide damage 0.642, hidden | Ambiguous | **Yes** |
| Cotton leaf | Groundnut | Early leaf spot 0.484, hidden | Ambiguous | **Yes** |
| **Other crop** | Groundnut | **Healthy 0.857** | **Accepted** | **No** |
| **Groundnut leaf** | Cotton | **Curl virus 0.977** | **Accepted** | **No** |

**The last two rows show the largest open risk.** The service does what it was built to do, but it does not know which crop it sees. Blurring also changed the label from rust to late leaf spot, so holding it back was right.

## Tests

| Suite | Passed | Failed | Skipped |
| --- | ---: | ---: | ---: |
| AI service | 368 | 0 | 2 |
| ML tools | 260 | 0 | 0 |

The AI service had 352 passed tests before; 16 are new. No old test was changed. The tests of the backend and the app were not run, because nothing changed there.

## Where documents and code disagree

| # | Contradiction | Correct | Action |
| ---: | --- | --- | --- |
| 1 | "Six" doubtful early leaf spot labels | Four are named | Use the [new list](05_EARLY_LEAF_SPOT_EXPERT_REVIEW.md) |
| 2 | The [collection plan of the old set](../../ai-audit/44_NON_PLANT_DATASET_COLLECTION_PLAN.md) calls its groups "clean", but puts flowers, fruits and bark into them | Flowers and trees are plants | Remove them before any new use |
| 3 | V2's crop check scores for non-plants | Rest on that mixed set | Do not quote them as proof |
| 4 | The [crop check plan](../generalizable-crop-check/03_DATA_COLLECTION_REQUIREMENTS.md) says the table has no development or locked part | They exist as `test` and `field_holdout` | Correct with the next version of the plan |
| 5 | Collection plan: 10 farms. Crop check plan: 30 locked farms | Different questions | [Explained](04_GUJARAT_FIELD_VALIDATION_READINESS.md#how-many-farms) |
| 6 | `split` in [field_dataset.py](../../../ml/experiments/e6_field_collection/field_dataset.py) accepts 2 test groups | Far below the plan | Always run the new separation check too |
| 7 | The [collection audit](../../../ml/experiments/e6_field_collection/audit_collection.py) warns about blur below 50. The service uses 57.95 and 76.09 | The service | Set `--blur-min` by hand. Its flag is only a hint |
| 8 | A test photo is said to show early leaf spot, but shows a wooden post | The photo | In the expert package |

No older report was changed.

## Known gaps outside Member 1's work

| Gap | Who |
| --- | --- |
| The backend uses only the class and `low_confidence`, not the new fields | Member 2 |
| The app can show held-back names, "healthy" and the top 3 | Member 2 |
| The automatic check does not run the AI tests | Member 2 |

See the [handoff](../v1-risk-containment-implementation/04_API_COMPATIBILITY_AND_MEMBER2_HANDOFF.md).

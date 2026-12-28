# V3: splits and leakage

For: Member 1, the project lead and reviewers. Date: 27 December 2026.

**No photo, near-duplicate or recorded group is in more than one split. Whether two photos show the same farm cannot be checked, because no source records it.**

## 1. Splits

| Split | Photos | Meaning |
| --- | ---: | --- |
| `train` | 7,477 | Learning (X2) |
| `val` | 1,603 | Tuning: best round, temperature, limits (X2) |
| `test_seen_source` | 1,182 | V1's own test photos of the four old sources |
| `holdout_new_source` | 190 | Kenya and CoSEV photos kept back |
| `external_test` | 914 | 6hm6pc3y43 and Zenodo 17011709, known labels |
| `unknown_test` | 222 | Grey mildew, Cercospora leaf spot, web blotch, rosette |
| `two_condition_test` | 170 | Leaf curl with sooty mould |
| `other_crop_test` | 600 | 300 of species in the training, 300 of wheat |
| `non_leaf_test` | 134 | No crop leaf |
| `not_used` | 345 | Copies, disputed rosette, photos related to a test photo |
| `review` | 90 | Waits for a person |

- X0 and X1 learn from 7,037 photos and are tuned on 1,489. **They never see Kenya or CoSEV**, so for them these are fully outside sources.
- X2 learns from 7,477 photos and is tuned on 1,603.
- For the old sources V1's own split is kept (70/15/15). So the test photos are new to V1 and to V3. V2 is not compared, because it learned some of them.
- Photos of the same recorded group stay together. CoSEV and Kenya were split by group.

## 2. Leakage checks

| Check | Result |
| --- | --- |
| Same file in two splits | 0 |
| Near-duplicate in two splits | 0 |
| Recorded group in two splits | 0 |
| Photos taken out of training or tuning, because they relate to a test photo | 7 |
| Pairs that look the same in two different sources | 1, between the two test-only cotton sources |
| Software-changed copies in tuning or test | 0. Changes are made during training only |

These checks run as [automatic tests](../../ml/v3_candidate/tests/test_v3_candidate.py).

## 3. What stays open

| Limit | Effect |
| --- | --- |
| Farm, plant, phone and session are not recorded | Results on "familiar sources" are too good. They only show that the model learned these collections |
| Photos of one plant from another angle can be in two splits | The same. An earlier check by eye found such pairs |
| The Kenya and CoSEV holdout comes from the same places as the X2 training | For X2 it is not an outside test. For X0 and X1 it is |
| Kenya and 6hm6pc3y43 were measured in earlier project reports | They were never used to train V1 or V2, but they are not fresh |
| 201 of the 283 photos in one wheat source are near-duplicates | The wheat test has far fewer independent photos than its number says |
| Zenodo 17011709 has unclear origin | Useful as a test, not as proof |

# V3: limits and release gate

For: Member 1, the project lead and reviewers. Date: 27 December 2026.

**V3 X2 is registered as `REVIEW_REQUIRED`, for research only. It must not be used by the service, by testers or by farmers.**

## 1. Limits

1. **It does not generalise to a new place.** On a source outside its training it names almost nothing, and without limits about 6 of 10 answers are wrong.
2. **Unknown diseases in a familiar place are often named.** 50 of 116 web blotch photos and 18 of 41 rosette photos got a wrong name.
3. It is sensitive to how a photo is made smaller.
4. Most classes come from one source, so the model may have learned the source.
5. It gives one class per photo. A second condition is not mentioned, and severity is not estimated.
6. No label was checked by an expert of this project. No photo is known to come from Gujarat.
7. It has fewer classes than V1: rosette is missing, because its label is disputed.
8. The training data and starting weights have open licence questions.

## 2. Release gate

| Gate | State |
| --- | --- |
| Fewer wrong names than V1 on the same photos | Passed, except in two groups where the gain may be chance: familiar cotton and unknown groundnut diseases |
| Useful share of answers on a source outside the training | **Failed** |
| Holds back for unknown diseases | **Failed** for groundnut |
| Stable against another way of resizing | **Failed** |
| Test on Gujarat field photos, by farm | **Not done** |
| Labels and class list approved by a plant pathologist | **Pending** |
| Licences for commercial use | **Blocked** |
| Contract change for a joint model, approved by the project lead | **Not requested** |
| Release decision by a person | **Not made** |

## 3. What would help most, in this order

| Step | Why |
| --- | --- |
| Photos from many Gujarat farms and phones | More sources helped far more than stronger picture changes |
| Photos of unknown diseases from the same farms as the known ones | Otherwise the model accepts everything that looks familiar |
| Training with several ways of resizing and JPEG quality | Against the weakness in point 3. Costs minutes, needs no new photos |
| The Indian cotton set [74jsdxtmx2](https://data.mendeley.com/datasets/74jsdxtmx2/3) | A fourth cotton source. A person must download it in a browser |
| An expert decision on the review queue | 90 photos wait there |

A next experiment needs a new outside test. The present one has now been seen.

# 05. Doubtful "early leaf spot" labels: ready for two experts

For the project lead. 26 December 2026.

> **Never send this page to a reviewer.** It names photos and V1's answers.
>
> **61 photos are packed for two experts. No expert has looked at them, and no label was approved or changed.**

## Are there six doubtful labels?

**We could not confirm six.** No project document names six photos. The [staging trial](../v2-staging-trial/02_GROUNDNUT_FALSE_REJECTION_INVESTIGATION.md#uncertain-labels) names **four** and speaks of "several" more. We therefore looked at the whole question again.

| Group | Photos | Why |
| --- | ---: | --- |
| Named in the staging trial | 4 | No clear spots seen |
| Wooden post | 1 | No leaf as the subject |
| Labelled early leaf spot, but V1 says healthy | 33 | Label or V1 is wrong |

In small copies, about 18 of the 33 show no clear dark spot. Others show spots, pale tracks, holes or brown veins. **This is a view by people who are not experts. It does not say that a label is wrong.**

## The named photos

All come from [10.17632/22p2vcbxfk.3](https://doi.org/10.17632/22p2vcbxfk.3), licence CC BY 4.0, folder `Raw_Data/early_leaf_spot`, 1200 × 800 pixels. The publisher's label is early leaf spot for all. The dataset lists one name for each photo. It has no marks on the leaf and names no reviewer.

| Photo | V1 answer | Second | Status | Photo check | Used by V1 | Used by V2 |
| --- | --- | --- | --- | --- | --- | --- |
| `IMG_4401` | Early leaf spot 1.0000 | Healthy 0.0000 | Accepted | Good | Training | Test |
| `IMG_1732` | Early leaf spot 0.9997 | Healthy 0.0002 | Accepted | Good | Test | Test |
| `IMG_4290` | Early leaf spot 0.9998 | Healthy 0.0001 | Accepted | Good | Training | Test |
| `IMG_3704` | Early leaf spot 0.9579 | Healthy 0.0419 | Needs review | **Blurry** | Training | Test |
| `IMG_4293` (post) | Early leaf spot 0.9998 | Healthy 0.0001 | Accepted | Good | Training | Test |

- **V1's agreement proves nothing for the four photos that trained it.** It repeats what it was taught.
- V2 held back the first four: 4401 at the crop check, 1732 and 4290 as unfamiliar, 3704 as blurry. V2 accepted the wooden post.
- None is in a locked test. The project has no locked test yet. The test photos were used several times.

The file fingerprints and the facts for all 61 photos are in the key folder, outside Git.

## Why it matters

| | Photos |
| --- | ---: |
| Early leaf spot photos: training / tuning / test (V1) | 620 / 133 / 132 |
| Test photos with this label that V1 calls healthy | 33 |
| Of these, shown to the user as accepted | 22 |
| All sick test photos shown as healthy | 27 |

So 22 of V1's 27 most dangerous mistakes depend on this one label. If experts say that these leaves are healthy, V1 is better than we thought, and the training labels are worse. If they say sick, the danger is real. See [06](06_GROUNDNUT_HEALTHY_THRESHOLD_ANALYSIS.md).

## The review package

| Folder on drive D | For |
| --- | --- |
| `SmartCropHealth_Leaf_Spot_Review_20261226\reviewer_1` and `reviewer_2` | One for each expert. **Not sent** |
| `SmartCropHealth_Leaf_Spot_Review_KEY_DO_NOT_SEND_20261226` | Project only: labels, sources, V1 answers |

| Photos | Number |
| --- | ---: |
| The four named photos and the post | 5 |
| V1 says healthy | 32 |
| Random comparison: early leaf spot 12, healthy 6, late leaf spot 6 | 24 |
| **Total** | **61** |

One of the 33 is almost the same photo as another, so only one of the two is included.

**How the review stays independent**

- Codes instead of file names. Each expert gets a different order.
- No published label, no V1 answer and no reason for the choice.
- The comparison photos hide which ones we doubt.
- The experts must not talk about the photos before both have finished.
- One limit: these photos are public, so an expert could look them up. The instructions ask them not to.

### Questions for each photo

| Question | Answers |
| --- | --- |
| Do you see spots, lesions or other damage? | Yes, no, unsure |
| How well does early leaf spot fit? | Likely, possible, unlikely, cannot tell |
| How well does late leaf spot fit? | Same |
| Another cause? Which? | Same, and text |
| Could the leaf be healthy? | Same |
| Should the photo stay "uncertain"? | Yes, no |
| What would you need to be sure? | Nothing, field visit, laboratory, both |

The review sheet also asks for the crop, the diagnosis and the photo quality. A photo alone often cannot separate early from late leaf spot, so "cannot tell" is a good answer.

### After the review

```
ml\.venv\Scripts\python.exe ml\experiments\e6_field_collection\build_leaf_spot_review.py results --package-dir D:\SmartCropHealth_Leaf_Spot_Review_20261226 --key-dir D:\SmartCropHealth_Leaf_Spot_Review_KEY_DO_NOT_SEND_20261226 --report-dir D:\leaf_spot_results
```

1. The tool shows where the experts agree with each other, and only then compares them with the publisher and V1.
2. If they disagree, a third expert decides, or the photo stays uncertain.
3. The project lead decides about each label. The tool changes none.
4. Any correction makes a **new** version of the table. The old one stays. New training needs its own approval.

## Status

| | |
| --- | --- |
| Expert approvals | **0** |
| Inspected | All 61 photos. Hands are visible, no faces |
| Missing | Two experts with checked credentials |
| Why blocked | No approval to contact anyone |
| **Next action** | Project lead names two experts and approves sending the two reviewer folders |

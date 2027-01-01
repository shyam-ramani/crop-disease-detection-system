# 05. Roadmap for better models

For: the project lead and Member 1. Date: 27 December 2026.

**Status: proposal. Nothing is approved and nothing was started. All limits are proposals.**

> 1. **First correct the ruler, then the model.** Today's test cannot show whether a new model is better on a farm.
> 2. **The first experiment needs no training.** The second trains only for research, about one hour on the present computer. The third needs farms.
> 3. A larger network comes last, if at all.

## 1. The next three experiments

| # | Experiment | Question | Needs | Decide after it |
| --- | --- | --- | --- | --- |
| **1** | **Labels and a fair split.** Two experts look at the 61 packed leaf spot photos and the 35 in [labels_to_check.csv](metrics/labels_to_check.csv), some of which may be the same. Meanwhile split the photos by collection and shooting series, and measure the existing models again | How much of the error is the label? What are the honest numbers? | Two plant disease experts, a few hours each. No training | Which classes stay, join or go |
| **2** | **Leave one collection out.** Train small research models without one collection and test on it. Two versions: photos as they are, and photos where shape and background no longer show the collection | Do models learn the collection? Does hiding it help in a new place? | Approval to train. 6 to 8 runs of 7 to 9 minutes on the GTX 1650, based on the three V3 runs. No new photos | If hiding helps, use it for the next candidate. If not, only more places can help |
| **3** | **First 10 farms for each crop,** in two districts of Gujarat, measured only | How do V1, the V2 check and V3 do in real fields? How alike are photos of one farm? | Consent, collectors, an expert. The same photos serve the [crop identity plan](../prediction-quality/28_FUTURE_CROP_IDENTITY_MODEL_ROADMAP.md) | Whether and how to train a new model |

**Limits of experiment 2.** Only a few classes exist in two or more collections: for cotton healthy, blight and curl virus, for groundnut healthy, rust, early and late leaf spot. Kenya, Pakistan and 6hm6pc3y43 have been seen in several reports, so this is research, not a final test.

**Success of experiment 2, fixed before it starts:** the version with hidden collection signs has at least 10 points better macro recall on the collection left out, for both crops, in 3 of 3 random starts, and loses at most 2 points on known collections.

## 2. All steps by priority

| # | Problem | Evidence | Expected benefit | Risk | Data | Compute | How to judge | Proposed limit | Who approves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **1 Labels** | Doubtful and overlapping labels | 67 photos with two labels, 33 of 132 early spots called healthy | Honest target | Experts disagree | Up to 96 photos now | None | Two experts, without seeing model answers | They agree on at least 80 %, a third decides the rest | Project lead, expert |
| **2 Leakage** | Test from the same seconds | 313 of 319 test photos | Honest numbers | Scores fall, which may look like a step back | None | Minutes | Split by collection, day and series | 0 series, farms or days shared | Member 1 |
| **3 More places** | Two sources per crop | 98 % to 31 %, 92 % to 37 % | The largest, as X2 shows | Helps only where photos come from | 30 to 55 farm groups per crop | None yet | Locked farms | Section 3 | Project lead |
| **4 Crop identity** | Wrong crop named | 1,191 of 3,120 requests | Fewer dangerous names | Real leaves refused | Cotton, groundnut, tomato, look-alikes, no leaf | Under 1 hour | [Document 28](../prediction-quality/28_FUTURE_CROP_IDENTITY_MODEL_ROADMAP.md) | Right crop confirmed at least 95 %, tomato accepted at most 2 % | Project lead, Member 2 for the contract |
| **5 Diseases** | Reddening attracts everything, early spot missed | 38 of 40, 36 of 132 | Right names | Classes may not be separable by photo | At least 3 places per class | About 10 minutes a run | Recall per class on locked farms | Section 3 | Project lead, expert |
| **6 Unknown disease** | Known name for unknown disease | 53 of 65, 58 of 116, X2 50 of 116 | Fewer false names | More held back | Unknown diseases **from the same farms** as known ones | Small | Unknown diseases never used in training or tuning | At most 5 % named | Project lead, expert |
| **7 Input step** | V1 live differs from training, V3 very sensitive | 653 or 661 of 712; V3 177 to 133 | Same numbers in test and service | A change in V1 alters its answers | None | Minutes | One shared function, tested bit by bit. Train V3 successors with several resize methods | At most 2 % of answers change | Member 1. **V1 stays as it is** |
| **8 Calibration** | Confidence of 90 % right in 16 of 79 | ECE 0.47 and 0.63 | Honest "not sure" | Cannot repair a model that does not know | Tuning farms | Minutes | ECE on locked farms, share of wrong answers with 90 % or more | ECE at most 0.05, at most 1 % | Project lead |
| **9 Design** | None shown | ResNet18 fails the same way | Unknown | Time lost | None | GTX 1650 is enough for small networks | Same split, 3 random starts | At least 3 points better macro recall on the collection left out | Member 1 |
| **10 Gujarat** | Never tested | No photo | The only proof that counts | Season, few farms | [Document 06](06_FUTURE_VALIDATION_PROTOCOL.md) | None | Locked test, once | Section 3 | Project lead |

**Not a model step, but useful:** a check whether one leaf fills the photo. V1 names small leaves on busy backgrounds wrongly in 213 of 556 cases, and its photo check gives 1 warning. It changes the service, so it needs its own approval.

## 3. When may a new model be proposed?

For each crop alone, on locked farms:

| Measure | At least or at most | End of the 95 % interval |
| --- | --- | --- |
| Wrong among the names given | At most 5 % | At most 10 % |
| Known diseases named right | At least 60 % | Report |
| Recall of each supported disease | At least 80 % before limits | At least 70 % |
| Sick leaf named healthy | At most 2 % | At most 5 % |
| Wrong crop or no leaf named | At most 2 % | At most 5 % |
| Unknown disease named | At most 5 % | At most 10 % |
| Class changes after a 10 % crop | At most 5 % | Report |

Lowering V1's limit of 0.70 only to get more answers is **not** proposed.

## 4. Computer

| Task | Enough? |
| --- | --- |
| GTX 1650 with 4 GB, small networks at 224 x 224 | **Yes.** V3 needed 813 MB and 7 to 9 minutes for each run |
| Main memory, about 6 GB with little free | Yes, if photos are read in small groups |
| Large networks or photos above 224 | Not planned. First show that data is not the limit |
| Half precision | No, it fails on this card |

## 5. What must not happen

- No training on Kenya, Pakistan, 6hm6pc3y43 or Zenodo photos and then calling them a new test.
- No limit chosen on test photos.
- No V3 in the service, no V2 guard, no change of V1 because of this document.

# 04. Why the models fail

For: Member 1, the project lead and reviewers. Date: 27 December 2026.

**Status: explanation from measurements. No model was trained to test a cause, so some causes stay open.**

> 1. **Main cause: too few places.** Each crop was learned from two collections, and the largest cotton collection is 4 days with one camera.
> 2. **The test could not show this,** because test and training photos come from the same collections and even the same seconds.
> 3. **V1 has no way to say "wrong crop" or "unknown disease".**
> 4. The design of the network is not shown to be a cause.

## 1. Causes and how sure we are

| Cause | Cotton | Groundnut |
| --- | --- | --- |
| Too few sources | **CONFIRMED** | **CONFIRMED** |
| Loss in new places (domain shift) | **CONFIRMED** | **CONFIRMED** |
| Test set too similar to training | **CONFIRMED** | STRONGLY_SUSPECTED |
| No crop identity in V1 | **CONFIRMED** | **CONFIRMED** |
| No unknown disease in V1 | **CONFIRMED** | **CONFIRMED** |
| Confidence wrong in new places | **CONFIRMED** | **CONFIRMED** |
| Models recognise the collection, not only the disease | STRONGLY_SUSPECTED | STRONGLY_SUSPECTED |
| Wrong or unclear labels | STRONGLY_SUSPECTED (small share) | STRONGLY_SUSPECTED (early leaf spot, combined class) |
| Preprocessing differs from training, V1 | Exists, **small effect** | **CONFIRMED**, limited effect |
| Input step, V3 | **CONFIRMED** as a danger | **CONFIRMED** as a danger |
| Similar signs of different diseases | POSSIBLE | POSSIBLE |
| Class imbalance | NOT_ESTABLISHED | NOT_ESTABLISHED |
| Network design | NOT_ESTABLISHED | NOT_ESTABLISHED |
| V2 crop check fails because of too few sources | STRONGLY_SUSPECTED | STRONGLY_SUSPECTED |

## 2. Evidence

### Too few sources, and loss in new places: CONFIRMED

- V1's accuracy falls from 98 % to 32 % (Pakistan) and 29 % (6hm6pc3y43), and from 92 % to 37 % (Kenya).
- Adding photos from Kenya and Pakistan raised V3 to 91 % and 100 % there. The step before, with the same design, reached 49 % and 35 %.
- **Limit:** country, camera, light, variety and labelling change together. We do not know which part counts most.

### Test too similar to training: CONFIRMED for cotton, STRONGLY_SUSPECTED for groundnut

- 313 of 319 SAR-CLD test photos have a training photo of the same label within 10 seconds ([document 01](01_MODEL_AND_DATASET_INVENTORY.md#4-quality-of-the-splits)). All 6 shooting series are in training and test.
- For groundnut, camera times are missing. The files are numbered and split at random, and nearly every test photo has a training photo with a number at most 3 away. With 70 % of the photos in training this happens by chance too, so it proves nothing alone.
- **Meaning: the 97.6 % and 91.7 % of V1 are not an estimate for a new farm.** They are not wrong calculations. They answer another question.

### Models recognise the collection: STRONGLY_SUSPECTED

**In 1,182 test photos, V1 and all three V3 models never gave a class that the photo's own collection does not contain.** All 67 mistakes of V1 stay inside the collection. The unused ResNet18 did it once.

The clearest sign is groundnut. One collection separates early and late leaf spot, the other joins both as "combined":

| Photos | Called by the class name of the other collection |
| --- | ---: |
| 236 early or late leaf spot | **0** called combined, by any of V1 and V3 X0, X1, X2 |
| 65 combined | **0** called early or late, by any of them |

These are the same diseases. If a model looked only at the disease, some of these should be mixed up.

More signs:

- With the middle 64 % of a cotton photo covered, V1 still gives the right class for 89 of 200. The most frequent class makes up 18 % of the test. But the visible border often still shows leaf, so this is not proof of a background shortcut.
- On new cotton, V1's names come almost only from classes of the SAR-CLD collection: 174 of 346 from its own classes, 170 from classes in both, 2 from the other collection alone.

**Still open:** the leaves may really differ between the places. Experiment 2 in [document 05](05_MODEL_IMPROVEMENT_ROADMAP.md) tests this.

### No crop identity and no unknown disease: CONFIRMED

V1's answers always add up to 100 % over its own classes, and it never learned anything else. It named 753 of 1,680 and 438 of 1,440 wrong photos, and 53 of 65 and 58 of 116 unknown diseases. No setting can repair this: confidence separates known from unknown diseases in new places no better than chance (0.45 and 0.40).

### Labels: STRONGLY_SUSPECTED

| Sign | Photos |
| --- | --- |
| Same photo with two labels | 67, in 33 groups |
| Early leaf spot called healthy | V1 33, V3 X2 35, both 19, together with ResNet18 13, of 132 |
| New cotton blight and Alternaria called leaf reddening by V1 and V3 with 70 % or more | 19 of 40 |
| "Combined" next to early and late | Overlapping class by definition |

**Agreement of models is not proof.** V1, V3 and ResNet18 learned from the same photos, so they can share an error. Only an expert can decide.

### Preprocessing

- V1's live step differs from its training step. With the training step, groundnut test answers are right for 661 instead of 653 of 712, cotton 482 instead of 480 of 492 ([document 25](../prediction-quality/25_CRITICAL_PREDICTION_QUALITY_INVESTIGATION.md#6-preprocessing-exact-comparison)). It does not help in new places.
- V3 X2 loses between a fifth and a half of its right names with V1's step.
- Neither explains the loss in new places.

### Not established

| Cause | Why not |
| --- | --- |
| **Network design** | EfficientNet-B0 and ResNet18 fail in the same places. A larger model was not tested and is not recommended before the data is better |
| **Class imbalance** | The smallest classes do well (variegation 18 of 18, rosette 14 of 15). The weakest class, early leaf spot, is the second largest |
| **Leaf size, stage, variety, phone** | Not recorded |

## 3. The eight known problems

| # | Problem | Verified? | Main cause |
| --- | --- | --- | --- |
| 1 | Tomato gets cotton or groundnut diseases | **Yes**, V1: 64 and 42 of 100. V3 X2: 0, in collections of a kind it knows | No crop identity |
| 2 | Loss in new collections | **Yes**, V1 and V3 | Too few sources |
| 3 | Alternaria and blight confused | **Only in one reported photo.** In the data both become **leaf reddening** (38 of 40 new photos) | Too few sources, perhaps labels |
| 4 | Answers change after a small crop | **Yes**, V1, mostly in new places | Unsure model in unknown places |
| 5 | Unknown diseases get known names | **Yes**, V1 53 of 65 and 58 of 116; V3 X2 50 of 116 for groundnut | No unknown class. V3 rejects places, not diseases |
| 6 | Confidence does not show correctness | **Yes in new places. No in known ones** | Too few sources |
| 7 | Crop check generalises poorly | **Yes**, V2: 0 of 630 in Kenya, 96 of 485 in Pakistan | Too few sources |
| 8 | Gujarat not established | **Yes.** No such photo exists here | No field data |

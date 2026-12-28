# 06. Protocol for a real field test

For: the project lead, Member 1, field partners and experts. Date: 27 December 2026.

**Status: draft. No farm, farmer, expert or KVK (Krishi Vigyan Kendra) was contacted. No photo was collected.**

> 1. **A farm belongs to one part only:** training, tuning or locked test. Never to two.
> 2. Cotton and groundnut are tested and reported **separately**.
> 3. The locked test is opened **once**, for one finished model.

It adds disease rules to the [crop identity roadmap](../prediction-quality/28_FUTURE_CROP_IDENTITY_MODEL_ROADMAP.md) and the [field package](../e6-field-validation/01_VALIDATION_PROTOCOL.md). One visit can serve both.

## 1. What the test must contain

For each crop:

| Condition | Rule |
| --- | --- |
| **Unseen farms** | At least 30 farm groups in at least 3 districts that gave no training photo |
| **Farmers and phones** | At least 10 phone models new to the project. Some photos by the farmers themselves |
| Light | Sun, cloud, shade, morning and evening. Record it |
| Background | Field, soil, hand, sheet. The same ones for sick and healthy leaves |
| Growth stage | Early, middle, late |
| Healthy leaves | About half, **from the same farms as the sick ones** |
| Known diseases | Each supported class from at least 10 farms, otherwise "not judged" |
| **Unknown diseases** | At least 3 not in the model, from at least 10 farms together |
| Other crops | Tomato from 30 fields, and look-alikes |
| No leaf | Soil, tools, hands, sky |
| Gujarat | Kharif season, normal phones, normal internet |
| Difficult photos | Small leaf, part of a leaf, several leaves, blur. Marked, and counted separately |

**Why 30 farms?** Photos of one farm resemble each other. If all 60 independent photos are right, the true error can still be up to about 5 %. Farms count more than photos.

## 2. Labels

| Step | Rule |
| --- | --- |
| 1 | The collector records crop, farm code, visit, stage and what the farmer sees |
| 2 | Two experts give a label **without** seeing the model's answer or each other's |
| 3 | If they disagree, a third decides. Otherwise "uncertain", which counts neither as right nor wrong |
| 4 | If two diseases look alike, a laboratory test for a part of the leaves |
| 5 | Several diseases on one leaf: write down all of them |

A website, a file name or a model is never a label.

## 3. Keep farmer data apart

| Data | Place |
| --- | --- |
| Photos for the test | Locked folder, only for the data keeper |
| Photos for training | Other folder, other farms |
| Consent, name, phone | Separate from the photos, never in the repository |
| Photos that users upload in the app | **Not used** for training or test without new consent |

Remove place and camera data before photos are shared. Use codes for farm, farmer and phone. Consent in Gujarati, and farmers may withdraw. This is not legal advice.

## 4. Prevent leakage when new photos arrive

| # | Check | Stop if |
| --- | --- | --- |
| 1 | Assign the farm to a part **before** any model sees its photos | The farm is already in another part |
| 2 | Same farm, farmer, phone and day, or visit | They cross parts |
| 3 | Same file (SHA-256), also against all public collections | Any hit |
| 4 | Nearly the same photo, also mirrored or cut | A person cannot clear it |
| 5 | **Camera time:** photos less than 10 minutes apart are one series | A series crosses parts |
| 6 | Each class from several farms in every part | One farm gives most of a class |
| 7 | Cover the leaf and test the model on the background | It still finds the class |
| 8 | Freeze model, limits and input step with checksums | Anything changes later |

Checks 5 and 7 are new. They come from the errors found in the present data. Read the camera time first, then remove it from the photo and store only a series code.

## 5. What is reported

For each crop, for known and unknown farms, and for each district and phone group:

- Number of photos and farms, and how many were left out, with the reason.
- Right, wrong, held back with each status, false acceptance and false rejection.
- Recall and precision for each class, confusion table, macro values.
- Wrong crop, no leaf and unknown disease **separately**.
- Calibration error, Brier score, wrong answers with 90 % or more.
- 95 % intervals that draw **whole farms**, not photos.
- The worst district and the worst class first.

**Too few farms means "inconclusive", not "passed".** The limits are in [document 05](05_MODEL_IMPROVEMENT_ROADMAP.md#3-when-may-a-new-model-be-proposed).

## 6. Order

| Step | Content | Decision |
| --- | --- | --- |
| 1 | Two farms, to test consent, forms and labels | Does the process work? |
| 2 | 10 farms for each crop, measuring only | How alike are the photos of one farm? Correct the sizes |
| 3 | Training and tuning farms | Do more farms still help? |
| 4 | Locked farms, other districts, if possible other people | One test |

Two farms and the first 10 farms are never part of the locked test.

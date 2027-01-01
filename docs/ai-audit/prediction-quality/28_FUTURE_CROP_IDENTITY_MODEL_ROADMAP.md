# 28. Roadmap for a crop identity model

For: the project lead, Member 1, Member 2 and field partners. Date: 27 December 2026.

**Status: proposal. Nothing is approved. No photo was collected or downloaded, and nothing was trained.**

> 1. **The present check fails in new places, and another model design alone does not help.** Photos from many different farms are needed.
> 2. **Tomato needs a class of its own,** and the model must be allowed to say "uncertain". A model that knows only cotton and groundnut cannot reject tomato.
> 3. The final test needs 30 new farm groups for each crop. They stay locked away until the end.
> 4. **The first step is small:** 10 farms for each crop, then a new decision.

This page builds on the [plan for a general crop check](../../ai-reliability/generalizable-crop-check/08_FINAL_GENERALISED_CROP_CHECK_PLAN.md) of 26 December. New here: the class tomato, what the [shadow mode measurements](27_CROP_IDENTITY_SHADOW_MODE_REPORT.md) showed, the contract with V1, and the gates for use. All numbers for the future are proposals.

## What we know

We showed the same photos to four models that already exist. The table shows how often the true crop got the highest score, without limits and without "uncertain".

| Photos | V2 crop check | V3 X0 | V3 X1, stronger picture changes in training | V3 X2, also learned from Kenya and Pakistan |
| --- | ---: | ---: | ---: | ---: |
| Cotton, familiar (82) | 100 % | 98.8 % | 97.6 % | 98.8 % |
| Groundnut, familiar (93) | 100 % | 100 % | 100 % | 100 % |
| Other crops, familiar (150) | 98.7 % | 99.3 % | 98.7 % | 98.7 % |
| **Groundnut, Kenya (249)** | **0 %** | 2.4 % | 4.4 % | **95.6 %** |
| **Cotton, Pakistan (268)** | 16.0 % | 13.8 % | 24.3 % | **96.6 %** |
| **Cotton, 6hm6pc3y43 (125)** | 30.4 % | 11.2 % | 15.2 % | 21.6 % |
| Cotton, origin unclear (300) | 74.7 % | 58.0 % | 50.3 % | 58.3 % |

No model learned from the photos in this table. X2 learned from *other* photos of the collections from Kenya and Pakistan.

- **Two different designs fail in the same places,** and stronger picture changes in training help only a little.
- **Photos from a collection help for that collection, not for the next one.** X2 rose to 96 % in Kenya and Pakistan, but stayed at 22 % for 6hm6pc3y43.
- So two or three sources for each crop are not enough. We need many, and the test must use farms that no model has seen.

V3 is a disease model for research, not a crop check. The table is a hint, not a proof. Details: [design_comparison_results.json](../../../ml/experiments/e10_crop_identity_shadow/design_comparison_results.json).

## 1. Classes

| Class | Contains | Today |
| --- | --- | --- |
| **Cotton** | Leaves and plants, healthy and sick | Two collections, one country |
| **Groundnut** | Same | Two collections, one country |
| **Tomato** (new) | Same | Hidden inside "other crop" |
| **Other plant** | Other crops, weeds, above all look-alikes | Mostly chilli, wheat and web pictures |
| **No leaf** | Soil, tools, people, animals, objects, dry plant parts | 325 training photos |
| **Uncertain** | **Not a class.** The answer when the rules of section 9 are not met | Only a small gap between two scores |

- Tomato gets its own class because it is the reported failure. Then we can measure it on its own.
- **This does not solve the next unknown plant.** "Other plant" only knows the plants it has seen, so "uncertain" stays necessary.
- A tomato class does not mean that the app can recognise tomato diseases.
- An agronomist should say which other look-alikes matter. First ideas, not confirmed: okra and castor for cotton, other legumes for groundnut.

## 2. Size and variety of the data

Farms count, not photos. Ten photos from one farm share the soil, the light, the variety and the phone.

| Part, minimum / target | Cotton and groundnut, farm groups **for each** | Tomato, fields (new) | Other plants, fields | No leaf, places |
| --- | ---: | ---: | ---: | ---: |
| Training and tuning | 30 / 55 | 30 / 55 | 60, at least 8 crops | 60, 10 for each of 6 kinds |
| Development test | 5 / 10 | 5 / 10 | 5 / 10 | 5 / 10 |
| **Locked test** | **30 / 40** | **30 / 40** | **60 / 90**, half look-alikes | **60 / 90** |
| Photos in the locked test | 1,620 / 2,160 for each | 300 / 400 | 600 / 900 | 600 / 900 |

| Variety | Rule |
| --- | --- |
| Places | At least 8 districts, 3 of them only in the locked test |
| Phones | 10 phone models in the locked test that were never used before |
| Plants | Early, middle and late stage. About half healthy, half sick. At least 5 varieties of cotton and groundnut |
| **Backgrounds** | **The same ones for all classes:** field, soil, light sheet, dark sheet, hand |
| Tomato | Healthy and spotted leaves, because spots make it look like a sick cotton leaf to V1 |
| Views | Close leaf, several leaves, whole plant, part of a leaf, poor light |
| Files | Camera original and the smaller file that the app makes |

- The numbers for cotton, groundnut, other plants and no leaf come from the [collection plan](../../ai-reliability/generalizable-crop-check/03_DATA_COLLECTION_REQUIREMENTS.md). The development numbers for other plants and no leaf, and all tomato numbers, are new.
- **Why 30 tomato fields?** With 10 photos each, a model that really accepts 0.5 % of tomato photos passes the limit of section 10 in about 94 % of tests. One that really accepts 5 % passes in about 1 %. This uses the [calculation](../../ai-reliability/generalizable-crop-check/05_ACCEPTANCE_LIMITS_AND_SAMPLE_SIZE.md#wrong-acceptances) for mixed-up crops.
- For training, no formula exists. We train with 5, 10 and 20 farms and look whether more farms still help.

## 3. Collection in Gujarat and India

| Step | What | Then decide |
| --- | --- | --- |
| 0 | Two farms, to test the process | Do consent, tables and labels work? |
| 1 | **10 farms for each crop, 10 tomato fields, 10 places without plants,** in at least 2 districts | How alike are photos of one farm? Measure V1 and the present check on them. Correct the numbers above |
| 2 | Farms for training and tuning, in other districts | Do more farms still help? |
| 3 | Locked farms in at least 3 more districts of Gujarat, if possible by other people | One final test |

| Topic | Proposal |
| --- | --- |
| Districts | Public information points to Vadodara and Bharuch for cotton, Junagadh, Rajkot and Amreli for groundnut, Anand and Kheda for other plants ([field research](../../ai-audit/e6-field-validation/field-execution/01_GUJARAT_FIELD_RESEARCH.md)). A Krishi Vigyan Kendra (KVK) must confirm this. **For tomato we have no information yet** |
| Season | June to November 2027 for rain-fed cotton and groundnut. The whole plan needs about two seasons |
| Rest of India | Training photos from universities or KVKs in other states would add variety, but only with written permission |
| On one farm | 10 plants, at least 5 m apart. Cotton and groundnut: 54 photos with a second phone, the farmer's own photos and difficult photos. Tomato and other plants: 10 photos |
| Farmers | Written consent first, in Gujarati. No name, face, phone number or exact position. Village only as a code |
| Public collections | Research only, each after a licence check. A new download needs its own approval |

**The locked test comes from Gujarat, so its result is valid for Gujarat only.** Another state needs its own test.

No farm, KVK or expert has been asked.

## 4. Labels

| Photos | Who decides what it shows |
| --- | --- |
| Cotton, groundnut, tomato | Field record of the collector and the farmer, **and** two trained people who see only the photo |
| Look-alike plants | An agronomist or botanist with checked credentials, always |
| No leaf | One trained person |
| No agreement | The expert. Otherwise "uncertain", which never counts as right or wrong |
| Control | The expert checks 1 in 10 of the locked photos. One mistake means that all are checked again |

File names, web texts and answers of a model are never labels. Reviewers do not see what a model said. The label levels are in the [test protocol](../../ai-reliability/generalizable-crop-check/04_SOURCE_SEPARATED_EVALUATION_PROTOCOL.md#who-decides-which-crop-it-is).

## 5. Split by source and farm

- **One source belongs to one part, forever.** One source is: one farm group, one person with one phone on one day, one published collection, or one group of authors.
- A fixed random rule assigns the farms **before** any model sees a photo.
- A data keeper stores the locked test. The people who train cannot open it.
- The locked test is opened once, for one finished model. If anyone changes the model afterwards, a new locked test is needed.
- Results are always given separately for familiar and unseen sources, and for each crop, district and phone. The worst group comes first.

## 6. Preventing leakage

| Danger | Check | Seen before? |
| --- | --- | --- |
| The same file in two parts | SHA-256 | Prevented so far |
| Nearly the same photo, also mirrored or cut | Picture fingerprint, people check the borderline cases | Yes, inside public collections |
| The same plant or visit | Plant, visit and session codes stay together | Not recorded in the public collections, except photo groups in CoSEV |
| **The same collection in training and test** | Rule of section 5 | **Yes. This is why the check looked good in its own test** |
| Background shows the crop | Same backgrounds for all classes. Cover the plant and test whether the model can still guess | **Yes.** On white paper there were 635 cotton photos and no groundnut in training |
| Limits chosen on test photos | Limits come from tuning farms only. Record the hashes of model and limits before the test | Prevented so far |
| Photos with known results used as proof | The 4,307 photos of document 27 and the six reported photos may be used for research or as examples, never as a final test | Would be possible |

## 7. Model options

| Option | For | Against | What we know |
| --- | --- | --- | --- |
| **A. Present small design, five classes, new photos** | Small, fast, known | May learn backgrounds again | Fails today. Unknown with new photos |
| **B. Small classifier on general picture features** (for example DINOv2, licence not checked) | Needs less training, may work better in new places | Larger, new files, licence | Not tested |
| **C. Likeness to known photos,** added to A or B | Notices unfamiliar photos | Also refuses good photos from new places | A simple version refused 539 of 558 leaves in document 25 |
| D. Crop from the disease model, as in V3 | One model | V1 would have to be replaced. Same weakness | Fails in the same places |
| E. Find the leaf first, then the crop | Less background | People must draw outlines. Two steps can fail | Not tested |
| F. Several photos of one plant | More to see | More work for farmers, change in the app | Not tested |
| Yes or no: "cotton or groundnut?" | Simple | **Cannot see a mixed-up crop or tomato** | Not an option |

**Order of work:** A first, because it shows what the photos alone can do. Then B and C on the same development farms. Each training is repeated three times. No design is recommended before that.

**Stop if** 20 farms are not better than 10, or if two rounds miss the limits on the development farms.

## 8. Confidence

- One temperature for the model, fitted on tuning farms only.
- Then measure on unseen farms how often the model is right at each confidence, for each crop.
- **A temperature does not repair a model that is sure and wrong.** The present check has one, and it was wrong with 0.9 or more for 579 of 1,781 unseen photos.
- Report "sure but wrong" in every test, next to accuracy.
- The farmer never sees a percentage for the crop.

## 9. Unknown plants and things

The answer is **uncertain** if at least one of these is true:

1. The best score is too low.
2. The two best answers are too close.
3. The photo is unlike all training photos.
4. The photo is too poor.
5. The photo seems to show two crops.

| Rule | Why |
| --- | --- |
| Set the limits so that 97 % of the real crops on the tuning farms still pass | New places will be worse |
| Use **different** unknown plants for training, for setting the limits and for the test | Otherwise the model only remembers them |
| At least half of the locked fields with other plants show species that no other part contains | This is the real test for "unknown" |
| The same for things without a leaf | Same reason |
| "Uncertain" is never treated as "yes" | A wrong name is worse than no name |

Today only rule 2 exists in the check, and rule 4 in front of it.

## 10. Limits for passing

Proposed, not approved. All limits must be met, for each crop. An average never decides.

| In new places | At least or at most | End of the 95 % interval | Present check on unseen photos |
| --- | --- | --- | --- |
| Right crop confirmed | At least 95 % | At least 90 % | Cotton 14.2 %, groundnut 0 % |
| Something false said about a real leaf | At most 2 % | At most 5 % | Cotton 62.6 %, groundnut 90.9 % |
| Each district, stage, background, new phones, farmers' own photos | At least 90 % | At least 80 % | Not measurable |
| Cotton accepted as groundnut, groundnut as cotton | At most 2 % | At most 5 % | 1.7 %, 9.7 % |
| **Tomato accepted** as cotton or groundnut (new) | At most 2 % | At most 5 % | **Not measurable** |
| All unsupported plants accepted, tomato included | At most 1.5 % | At most 3 % | 0.4 % and 0.5 %, chilli only |
| Photo without a leaf accepted | At most 1.5 % | At most 3 % | Not measurable |
| Unknown species accepted (new) | At most 3 % | Report | Not measurable |
| Wrong with a confidence of 0.9 or more (new) | At most 1 % | Report | 32.5 % |

- Aim for 98 % and 0.5 % on the development farms. A model that is only just good enough there will probably fail the locked test.
- **If fewer farms are found, the result is "inconclusive".** The limits do not get lower.
- A statistician should check the numbers before they are approved.

## 11. Computer and speed

| Need | Proposal | Measured for the present check |
| --- | --- | --- |
| Graphics card in use | None | None |
| Time for one photo on this computer | At most 50 ms, 95 % below 100 ms | 11 ms, 13 ms |
| Model file | At most 50 MB | 6.2 MB |
| Extra memory | At most 200 MB | About 15 MB |
| FastAPI | Same loading with checksum, same record as today | Works |
| Training of option A | The present graphics card with 4 GB is enough for a model of this size | Done before for V2 and V3 |
| Storage | About 10,000 photos for the whole minimum plan. At 3 to 5 MB each this is 30 to 50 GB | **This computer has only about 2 GB free** |

A separate encrypted disk and a backup are needed before the first photo.

## 12. Contract with V1

Draft for both members. **Nothing of this is active.** It needs gate 9 of section 13 first.

| Answer of the crop step | Disease name shown? | `prediction_status` | `decision_reasons` | Proposed text |
| --- | --- | --- | --- | --- |
| Chosen crop confirmed | As V1 decides | As today | As today | As today |
| Other supported crop | No | `REVIEW_REQUIRED` | `CROP_NOT_CONFIRMED` | "This may be a groundnut leaf. Please check your choice." |
| Tomato or other plant | No | `REVIEW_REQUIRED` | `CROP_NOT_CONFIRMED` | "We could not confirm that this is a cotton leaf." |
| No leaf | No | `REVIEW_REQUIRED` | `CROP_NOT_CONFIRMED` | "Please take a photo of one leaf." |
| Uncertain | No | `REVIEW_REQUIRED` | `CROP_NOT_CONFIRMED` | "We could not confirm the crop. Please take another photo." |
| **Crop step fails** | **No** | `REVIEW_REQUIRED` | `CROP_NOT_CONFIRMED` | "We could not check this photo. Please try again." |

Optional new field, for tests and support:

```json
{ "crop_identity": { "status": "OTHER_CROP", "model_version": "crop-identity-1.0.0" } }
```

| Rule | Reason |
| --- | --- |
| **Shadow mode lets V1 answer when the check fails. A real crop step must hold the name back** | Otherwise a fault switches off the protection without anyone noticing |
| V1 still runs, and its name is held back | The backend refuses an answer without `predicted_class`. So its code can stay as it is |
| The text never says "this is not cotton" | The check can be wrong |
| `crop_identity_checked` stays `false` until gate 6 is passed, and is `true` only if the step really ran | The app tells farmers what was checked |
| The five present status values stay | Older versions of the app hold back everything except `ACCEPTED` |
| No percentage and no tomato disease | See sections 1 and 8 |

| Who | Work, later |
| --- | --- |
| Member 1 | Crop step behind a setting that is off by default, new reason, tests, contract examples |
| Member 2 | Texts in English and Gujarati for the new reason. Add `crop_identity` to the fields that leave the backend, if it is wanted there. No change of the database |
| Both | Agree on the texts, and on what happens after a second uncertain photo |

A new model can first run in the [shadow mode](27_CROP_IDENTITY_SHADOW_MODE_REPORT.md#3-how-the-shadow-works) that now exists. It needs a function `look(photo, selected_crop)` and a new status for tomato in the record.

## 13. Gates before use

| Gate | Question | Who decides | If not |
| --- | --- | --- | --- |
| 1 | Are this roadmap, the limits and the budget approved? | Project lead | Stays a proposal |
| 2 | Are consent form, storage and field work approved? | Institution | No photo is taken |
| 3 | After two farms, and again after 10: does the process work, and are the numbers right? | Project lead | Correct or stop |
| 4 | May we train? Are the rights to photos and starting weights clear? | Project lead | No training |
| 5 | Do more farms help, and are the limits met on the development farms? | Project lead, with Member 1's report | Stop or make the task smaller |
| 6 | **Locked test, once: all limits met for each crop?** | Data keeper runs it, project lead decides | Not usable |
| 7 | Shadow mode with the new model, internal photos | Project lead | Stays a study |
| 8 | Shadow mode with photos of consenting farmers, as its own process | Project lead and institution | Skip or stop |
| 9 | Crop step in front of V1, internal tests, off by default | Project lead and Member 2 | Stays in shadow mode |
| 10 | Small pilot with farmers and an expert | Project lead and institution | No farmer use |
| 11 | On by default | Separate decision of all | Stays off |

Gates 1 to 6 cover the gates G0 to G6 of the [earlier plan](../../ai-reliability/generalizable-crop-check/08_FINAL_GENERALISED_CROP_CHECK_PLAN.md#gates). **Passing one gate never opens the next one.** Until gate 11, V1 stays the default, and the files, limits and settings of V1, V2 and V3 stay as they are.

## Target for farmers, future only

```mermaid
flowchart TD
    A[Photo] --> B{Good enough?}
    B -- no --> X[Ask for a new photo]
    B -- yes --> C{Chosen crop confirmed?}
    C -- no or uncertain --> Y[No disease name. Ask to check the crop or take a new photo]
    C -- yes --> D[Disease model of this crop]
    D --> E{Sure, and a known condition?}
    E -- no --> Z[No disease name. Way to an expert]
    E -- yes --> F[One final safety decision]
    F --> G[Result for the farmer]
    F -. own approval .-> H[Agentic Advisory, separate]
```

**Shadow mode does not enforce any of this,** and nothing in the app has changed. The advisory stays switched off and can never turn a held-back result into a disease.

## Risks

- We do not know whether these limits can be reached.
- **A confirmed crop does not make the disease right.** In document 25, V1 gave 51 names for real cotton photos from a new source, and 37 were wrong. The disease models need photos from more places too.
- Farms are found through helpers, not by chance. The result is valid for similar farms only.
- One season is not every season.
- The work is large for a small team. Step 1 shows early whether it is possible.

## Decisions needed

| # | Decision | Who |
| --- | --- | --- |
| 1 | Approve or change this roadmap and its limits | Project lead |
| 2 | Prepare step 0 and step 1: forms, institution, KVK, expert | Project lead |
| 3 | Training, later and separately | Project lead |

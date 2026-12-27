# 06. Options for a future model

For the AI team and the project lead. 26 December 2026. A comparison only. Nothing was built or trained.

> **We cannot recommend a model type yet.** No option was tested on enough independent sources. The present failure is at least partly a data problem, so a new model alone will probably not fix it.
>
> We do recommend a **research order**: first new sources with the present design, then the alternatives, all on the same development test.

## Comparison

| Option | Strength | Main failure | Data needed | In new places | Limits to tune |
| --- | --- | --- | --- | --- | --- |
| **1. Supported or not** | Simple | **Cannot see the wrong crop.** V1 alone named 608 of 1,201 wrong-crop photos | Both crops, many negatives | High risk: "not supported" is endless | One |
| **2. Cotton, groundnut, other** | Sees the wrong crop | Must always choose. Unfamiliar photos get a sure wrong answer | Same, with real non-plants in "other" | High risk | Few |
| **3. Several classes with "uncertain"** | Can refuse. Clear messages | "Uncertain" based on scores alone fails when the model is sure and wrong | Same, plus a separate tuning source | High to medium | Scores and margin |
| **4. Similarity to known photos** (embeddings, unfamiliar-photo check) | Notices strange photos. New crops can be added with examples | **Also rejects good photos from new places.** V2's own check rejected 33 known groundnut photos | Varied examples of both crops | Medium, if the features are general | Distance limit, for each crop |
| **5. Crop model and photo quality check** | Separates "bad photo" from "wrong crop" | Two chances to refuse a good photo. Quality limits depend on the phone | Real poor photos, which we do not have | Medium | More |
| **6. Farmer chooses, the model only checks** | Uses what the farmer knows. The check can be mild | Farmer's slips. A sure but wrong check still blocks | Same, plus how often farmers choose wrongly | Medium | Different limits for "matches" and "clearly another crop" |
| **7. V2's design, new sources** | Known, small and fast. Shows what the data alone can do | May still learn backgrounds | New training sources | Unknown | As now |

| Option | Time | Can it be explained? | Upkeep |
| --- | --- | --- | --- |
| 1, 2, 3, 7 | About 17 ms here, measured for V2's small check | Weak. Heat maps show an area, not a reason | Low |
| 4 | Like the above for a small model, more for a large one. Not measured | Better: it can show the most similar known photos | Medium. The examples must stay cleared and up to date |
| 5 | Plus a few milliseconds | Good for quality: "too dark" | Medium |
| 6 | Same as the model inside | Good: "you chose cotton, the photo looks different" | Medium. Needs Member 2 |

For comparison, V1 needs about 46 ms on the same computer.

These options can be combined. The app already asks for the crop (6), and V2 already has several classes, a margin (3), a quality check (5) and an unfamiliar-photo check (4). **So the present design already contains most ideas from this table, and still failed in new places.** This is the strongest reason to look at the data first.

## What the evidence supports

| Statement | Evidence |
| --- | --- |
| Option 1 is not enough | Strong. It cannot stop the wrong crop |
| Scores alone do not find unfamiliar photos | Strong. 307 of 616 Kenyan photos were rejected with great certainty |
| More independent sources are needed | Strong for testing. **Plausible, not tested**, for better results |
| A larger or newer model would be better | None |
| The farmer's choice helps | Plausible. Nobody measured how often farmers choose wrongly |

A good score on today's known sources says almost nothing. V2's check had 100% and 98.3% there.

## Proposed research order, after approval

| Step | Experiment | Question |
| --- | --- | --- |
| 1 | **Backgrounds only**, with V2's design and old sources | How much can be guessed from the background? This tests the main suspicion |
| 2 | **Leave one source out**, with old sources | How large is the drop in a new source? |
| 3 | Option 7: V2's design with 5, 10 and 20 new farms, same backgrounds for all crops | Do more farms help, and when does it stop? |
| 4 | Same data, with stronger changes of light, distance and background in training | Does practice replace some farms? |
| 5 | Option 4 with general features, against step 4 | Is similarity better at saying "uncertain"? |
| 6 | Best of 3 to 5, with farmer's choice and quality check | Does the whole chain meet the limits on the development test? |
| 7 | One frozen candidate | Locked test, once |

Steps 1 and 2 need no new photos, **but they do need permission to train**, and their results are for research only.

**Rules:** compare on the development test, for each source and crop, with the worst group first. Repeat each training at least 3 times, because small differences can be chance. Write down every attempt. Starting weights need a licence check: the [present ones](../../agricultural-intelligence/commercial-readiness/03_PRETRAINED_WEIGHT_LICENCE_AUDIT.md) are cleared for research only.

**Stop if** 20 farms are not better than 10, or if two rounds do not reach 95% on the development test. Then rethink the task: perhaps the check should only stop clear non-plants and clear other crops, and trust the farmer's choice otherwise.

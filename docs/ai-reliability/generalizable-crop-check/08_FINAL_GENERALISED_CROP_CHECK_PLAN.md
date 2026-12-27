# 08. Plan for a crop check that works in new places

For the project lead, the AI team and Member 2. 26 December 2026.

> **The plan is ready for the project lead's review. It is not approved, and nothing was built.**
>
> The present crop check failed because we could not see its weakness: its test photos came from the same phones, days and places as its training photos. The plan fixes the test first, and the model second.

**No claim:** we do not know if a reliable crop check is possible with these means. Only the locked test can show it.

## What went wrong

| Evidence | Result |
| --- | --- |
| Real cotton from a new source rejected | 94 of 123 (76%, 68–84%) |
| Real groundnut from a new source rejected | 616 of 616 (100%, 99–100%) |
| That groundnut accepted as cotton | 71 of 616 (12%) |
| Wrong-crop names of V1 stopped, new sources | 315 of 375 (84%, 80–88%) |
| Real non-plants | Not testable |
| V1 agrees with the label in new places | 59 of 285 named answers |

**New from this audit:**

1. **Every source was split across training, tuning and test**, although the project's own protocol asked to keep one whole source apart.
2. **All 2,127 SAR-CLD cotton photos come from one phone model on four days.** That is two thirds of the cotton photos.
3. **Cotton is from Bangladesh, groundnut from India.** Crop, country and photo style always go together.
4. **White backgrounds mean cotton in the training data:** 635 cotton, 156 other crops, 0 groundnut. Kenyan groundnut on white was seen as cotton more often: 21 of 81, against 50 of 535 on other backgrounds.
5. **Half of the "other crop" test was very easy:** 927 of 1,801 photos show a wheat blade on pure black.
6. For new places, the 609 cotton photos are worth about 4 independent ones, and the 1,331 groundnut photos about 3.

That the check learned photo styles is now **more likely, but still not proven**.

## The plan

| Part | Decision |
| --- | --- |
| Results | Cotton, groundnut, other crop, non-plant, **uncertain** |
| Safety | No disease name unless the chosen crop was confirmed. Never "this is not cotton" |
| Sources | Whole farms, people, phones, days and datasets stay together |
| Backgrounds | The same ones for every crop |
| Locked test | New farms, districts, phones and photographers. Opened once |
| Order | Measure first, then data, then model |

## Required data

| | Cotton | Groundnut |
| --- | ---: | ---: |
| Training farm groups, minimum / target | 20 / 40 | 20 / 40 |
| Tuning | 10 / 15 | 10 / 15 |
| Development test | 5 / 10 | 5 / 10 |
| **Locked test** | **30 / 40** | **30 / 40** |
| Plants in the locked test | 300 / 400 | 300 / 400 |
| Photos in the locked test, with second phone, farmer's and difficult photos | 1,620 / 2,160 | 1,620 / 2,160 |

Shared: **600 / 900 photos of other crops** from 60 / 90 fields, half of them look-alikes, and **600 / 900 real non-plant photos** from 60 / 90 places. One farm with both crops can count for both.

**Why 30 farms?** A model that really accepts 97% to 98% then passes the main limit in 87% to 95% of the tests, if photos of one farm are moderately alike (0.1). One that really accepts 90% passes in 1%. With 10 farms, the good model would pass in only 30% to 49%.

**The size is a serious problem.** The present plan has 10 farms. We propose going step by step, and stopping if a step fails.

## Main limits

For each crop separately, all together:

| Limit | Result | End of the 95% interval |
| --- | ---: | ---: |
| Real crop accepted in new places | At least 95% | At least 90% |
| False statement about a real crop | At most 2% | At most 5% |
| Every district, stage, background, health state; new phones; new photographers | At least 90% | At least 80% |
| Cotton as groundnut, groundnut as cotton | At most 2% | At most 5% |
| Other crops accepted | At most 1.5% | At most 3% |
| Real non-plants accepted | At most 1.5% | At most 3% |

[All limits and calculations](05_ACCEPTANCE_LIMITS_AND_SAMPLE_SIZE.md)

## Gates

| Gate | Question | If not |
| --- | --- | --- |
| G0 | Are the plan, limits and size approved? | Change the plan |
| G1 | Do consent, labels and tables work on two farms? | Repair the process |
| G2 | After 10 farms: how alike are photos of one farm? | Correct the number of farms, before the locked test |
| G3 | Is training approved, and are the rights clear? | No training |
| G4 | Do more farms help, and does the development test reach the limits? | Stop, or make the task smaller |
| G5 | Is everything frozen, and are there enough locked farms? | Do not open the test |
| G6 | **Locked test passed, every limit, both crops?** | Not usable. New locked farms for a new claim |
| G7 | Internal pilot approved? | Stays a study |

Passing G6 does not switch anything on. V1 stays the default until a separate decision.

## Is the plan complete?

| Requirement | Where | State |
| --- | --- | --- |
| Data and overlap audited | [01](01_EXISTING_DATA_AND_SOURCE_AUDIT.md) | Done |
| Task, failures, farmer messages | [02](02_CROP_CHECK_REQUIREMENTS_AND_FAILURE_MODES.md) | Done |
| Separate needs for cotton and groundnut, real non-plants | [03](03_DATA_COLLECTION_REQUIREMENTS.md) | Done |
| Separated parts, new places and phones, label review | [04](04_SOURCE_SEPARATED_EVALUATION_PROTOCOL.md) | Done |
| Limits, sample size, limits of the statistics | [05](05_ACCEPTANCE_LIMITS_AND_SAMPLE_SIZE.md) | Done. A statistician should check it |
| Model options | [06](06_FUTURE_MODEL_OPTIONS.md) | Done. No model type recommended |
| Approvals and data rules | [07](07_APPROVALS_AND_COLLECTION_DEPENDENCIES.md) | Done. All approvals are open |

## Open decisions for the project lead

1. Is a study of this size possible, over perhaps two seasons?
2. Are the limits right for the farmers?
3. May a farmer insist after "uncertain"? We propose no.
4. May the AI team run research steps 1 and 2 with the old photos? This is training, so it needs a clear yes.
5. **What protects V1 until then?** At present, nothing does.

## For Member 2

- **Nothing to build now.**
- Later, the app and backend need the five results, the [messages](02_CROP_CHECK_REQUIREMENTS_AND_FAILURE_MODES.md#what-the-farmer-should-see), a second photo and a way to a person.
- Useful to know: how often do users choose the wrong crop or send a poor photo? Counting this needs a privacy check first.

## Next task for Member 1

**After approval of this plan: prepare the tables and checking tools for it**, without photos and without training. This means the missing fields, the parts "development" and "locked", grouping by session, and the analysis program tested with made-up data.

If the project lead approves research steps 1 and 2, the background test comes first. It is cheap, needs no new photos, and shows whether our main suspicion is right.

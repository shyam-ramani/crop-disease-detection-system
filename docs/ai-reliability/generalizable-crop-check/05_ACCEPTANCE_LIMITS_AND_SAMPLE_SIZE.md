# 05. Pass limits and sample size

For the project lead and the AI team. 26 December 2026. **Proposed limits, not results.** They must be approved before any training.

> **A model passes only if every limit is met, for cotton and for groundnut.** An overall average never decides.
>
> The final test needs at least **30 new farm groups and 300 plants for each crop**, plus **600 photos of other crops from 60 fields** and **600 real non-plant photos from 60 places**.

The [calculation script](calculations/sample_size.py) prints most numbers on this page. We calculated the photo counts for independent photos (115, 145, 85, 100 and 855) separately, with the exact interval. They are the sizes from which the chance of success stays above the target.

## Words

| Word | Meaning |
| --- | --- |
| Accepted | The check named the right crop. "Uncertain" and rejections are **not** accepted |
| False statement | The check said "other crop", "non-plant" or the wrong supported crop about a real cotton or groundnut plant. "Uncertain" is not a false statement |
| Wrong acceptance | The check accepted a photo that does not show the chosen crop |
| Lower / upper limit | End of the 95% confidence interval. With the lower limit we ask: how bad could it really be? |

## A. Real cotton and groundnut

Each line applies to **each crop separately**.

| # | Test | Counted | Result at least | Lower limit at least | Photos |
| --- | --- | --- | ---: | ---: | --- |
| A1 | **New places** (L1) | Accepted main photos ÷ all main photos | **95%** | **90%** | 300, 30 farms |
| A2 | New places, false statements | False statements ÷ all main photos | At most **2%** | Upper limit at most **5%** | Same |
| A3 | Each new district | As A1 | 90% | 80% | 100, 10 farms |
| A4 | New phones (L2) | As A1, by phone | 90% | 80% | 300, 10 models |
| A5 | New photographers (L3) | As A1, farmers' own photos | 90% | 80% | 300, 30 people |
| A6 | Healthy, and sick | As A1, for each | 90% | 80% | 150, 30 farms |
| A7 | Early, middle and late stage | As A1, for each | 90% | 80% | 100, 10 farms |
| A8 | Each background: soil, light sheet, dark sheet | As A1, for each | 90% | 80% | 90, 30 farms |
| A9 | Partly hidden or damaged leaf, far view, whole plant | As A1, for each | Report only | – | 90, 30 farms |
| A10 | Blur, low light, too bright | False statements | At most 5% | Report the upper limit | 90, 30 farms |

- **A9:** "uncertain" can be right here, so acceptance has no limit yet. The pilot should help to set one, **before** the locked test.
- **A10:** the wanted answer for a really poor photo is "uncertain". A high acceptance would not be a success.
- **Single farm or phone:** 10 or 30 photos are too few for a verdict. List every farm and phone below 80%, and look into each one.

### Are 95% and 90% right?

The proposed starting values were 95% overall and no large group below 90%. We keep both, with two additions:

| Point | Decision | Why |
| --- | --- | --- |
| 95% accepted | **Keep** | 1 of 20 farmers would need a second photo. The earlier limit of 98% was met on known sources and said nothing about new places |
| No group below 90% | **Keep**, and add a lower limit of 80% | 90 of 100 alone could still mean 82% |
| Lower limit of 90% for the main test | **Add** | 95% measured on 40 photos could mean 83% |
| Limit for false statements | **Add** | "We are not sure" costs a second photo. "This is another crop" is false and can end the farmer's trust |

A stricter lower limit of 95% would need about 855 *independent* photos for a model that really accepts 97%, and far more with farms. That is out of reach for a first study.

**A second photo does not fix everything.** Two photos of one plant by one person fail for the same reason, so 95% does not become 99.8% with a second try.

## B. Wrong crop and other crops

| # | Test | Counted | At most | Upper limit at most | Photos |
| --- | --- | --- | ---: | ---: | --- |
| B1 | **Cotton accepted as groundnut** | Wrong acceptances ÷ all cotton main photos | 2% | 5% | 300, 30 farms |
| B2 | **Groundnut accepted as cotton** | Same, for groundnut | 2% | 5% | 300, 30 farms |
| B3 | Groundnut on a light sheet accepted as cotton, and the reverse | Same | 2% | Report | 90, 30 farms |
| B4 | **Other crops and look-alikes accepted**, as cotton and as groundnut | Wrong acceptances ÷ all other-crop photos | 1.5% | 3% | 600, 60 fields |
| B5 | Look-alikes alone | Same | 3% | Report | 300, 30 fields |

- **B1 and B2** allow a little more than B4. This mistake needs two errors at once: the farmer chooses the wrong crop, and the check misses it. The result is still a wrong disease name, so 5% is the most we would accept.
- B1 and B2 are linked with A2, because every such photo is also a false statement. We keep them apart because they cause different harm.
- For B4, count each crop choice separately: 600 photos with cotton chosen, and the same 600 with groundnut chosen.

## C. Real non-plants

| # | Test | Counted | At most | Upper limit at most | Photos |
| --- | --- | --- | ---: | ---: | --- |
| C1 | **Real non-plants accepted** as cotton or groundnut | Wrong acceptances ÷ all real non-plant photos | 1.5% | 3% | 600, 60 places |
| C2 | Each kind: soil, equipment, objects, animals, people, dry plant parts | Same | Report each | – | 100, 10 places |
| C3 | Drawings, screenshots | Same | Report apart | – | 50 each |

- "Other crop" and "uncertain" both stop the disease model, so they count as correct here.
- Drawings and noise **never** count towards C1.

## D. When to say "uncertain"

| Decision | Rule |
| --- | --- |
| Say "uncertain" | The two best answers are too close, the photo is unlike the training photos, it is too poor, or it seems to show two crops |
| Set these limits | On the tuning part only. Take the strictest limit that still accepts 97% of real crops there, because new places will be worse |
| Ask for another photo | At the first "uncertain" or poor photo, with one concrete tip |
| Ask the farmer to check the crop choice | When the check clearly sees the other supported crop |
| Stop the disease model | **Always**, unless the check accepted the chosen crop |
| Give up | After the second photo. Offer a person, not a guess |

## E. How the intervals are calculated

| Case | Method |
| --- | --- |
| Photos from farms, places, phones or photographers | **Korn-Graubard interval.** It is an exact interval for a smaller number of photos, reduced by how alike the photos of one group are |
| Truly independent photos | Exact Clopper-Pearson interval |
| Same plant, two phones or backgrounds | Difference for each plant, with intervals from resampling whole farms |

- The group is the farm for A1 to A3, A6 to A10 and B1 to B3; the phone for A4; the photographer for A5; the field or place for B4 to C2.
- With few errors, the data cannot show how alike the photos are. We then assume at least 0.05 for farms and 0.02 for places. **These are assumptions.**
- In our simulation, the main interval contained the true value in 98% of the runs with 30 farms.
- All limits must be met together, so we need no correction for a *false pass*. The price is more *false failures*, as shown below.

## Sample size

### If every photo were independent

| Question | Photos |
| --- | --- |
| Show at least 90%, if the model really accepts 97% (chance of success 80% / 90%) | 115 / 145 |
| Same, if it really accepts 98% | 85 / 100 |
| Show that at most 3% are wrongly accepted, with 0 / 1 / 2 / 3 / 4 / 5 errors | 122 / 184 / 239 / 290 / 339 / 386 |
| Same for at most 2% | 183 / 277 / 359 / 436 / 509 / 581 |

**They are not independent.** Ten plants on one farm share the soil, the light, the variety, the phone and the person.

### With farms

Chance to pass A1. The columns show what the model can really do. "Alike" is how similar the photos of one farm are: 0 means independent, 1 means all the same.

| Farms × plants | 98%, alike 0.05 | 98%, alike 0.1 | 97%, alike 0.05 | 97%, alike 0.1 | 97%, alike 0.25 | **Really 90%** (should fail) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 × 10 | 46% | 49% | 26% | 30% | 41% | 0% |
| 10 × 30 | 83% | 72% | 66% | 57% | 50% | 1% |
| 20 × 10 | 93% | 85% | 81% | 72% | 56% | 2% |
| 20 × 15 | 96% | 89% | 89% | 77% | 59% | 2% |
| **30 × 10** | **99%** | **95%** | **94%** | **87%** | **67%** | **1%** |
| 30 × 20 | 100% | 98% | 97% | 93% | 71% | 0% |
| **40 × 10** | 100% | 99% | 97% | 94% | 78% | 0% |
| 60 × 10 | 100% | 100% | 99% | 97% | 92% | 0% |

What this shows:

- **More farms help more than more plants.** 300 photos from 30 farms pass more often than 300 photos from 10 farms.
- **30 farms are the minimum.** With 10 farms, even a good model would often fail.
- **A model that really accepts 93% passes in 17% of the tests.** The limit is a filter, not a proof of 95%.
- **One farm that is rejected completely is enough to fail**, even if 98% pass elsewhere. We want this, because it is the failure we saw.
- If all 30 farms look good, up to 10% of all farms could still be bad. With 10 farms, up to 26%.

### Groups

Chance to pass 90% with a lower limit of 80%, "alike" 0.1:

| Group | Clusters × photos | Really 97% | Really 95% | Really 80% (should fail) |
| --- | --- | ---: | ---: | ---: |
| Too small | 5 × 15 | 55% | 33% | 0% |
| District, growth stage | 10 × 10 | 89% | 75% | 1% |
| Phones | 10 × 30 | 94% | 87% | 1% |
| Photographers | 30 × 10 | 100% | 100% | 0% |
| Healthy or sick | 30 × 5 | 100% | 99% | 0% |
| Background, difficult kind | 30 × 3 | 99% | 94% | 1% |

Three districts and ten phones say little about *all* districts and phones. They can show a problem, but not exclude one.

### Wrong acceptances

| Test | Clusters × photos | Chance to pass, by true error rate |
| --- | --- | --- |
| B1, B2 (at most 2%, upper 5%) | 30 × 10 | 0.5%: 94%. 1%: 85%. 2%: 52%. **5%: 1%** |
| B4, C1 (at most 1.5%, upper 3%) | 30 × 10 | 0.5%: 77%. 1%: 42%. **3%: 1%** |
| | **60 × 10** | 0.5%: **98%**. 1%: 81%. **3%: 1%** |
| | 60 × 15 | 0.5%: 100%. 1%: 89%. 3%: 1% |

### What a model needs in practice

Limits are met together, for two crops. If a model really accepts 98% ("alike" 0.1), it passes A1 for both crops in about 90% of the tests. At 97%, only in about 76%. The other limits lower this further.

> **Aim for 98% or more and under 0.5% wrong acceptances on the development test.** A model that is just good enough there will probably fail the locked test.

## Limits of these numbers

- **"Alike" is a guess.** We have no photos with farm codes. Between today's *sources* it is 0.8 to 1.0, and between days in the AgML set about 0.25, where the disease also changed with the day. Farms could be worse than 0.1. **Step 1 with 10 farms must measure it.** Above 0.2, use 40 to 60 farms.
- The simulation assumes equal farms and a smooth spread from good to bad farms. A few totally failing farms look different.
- Farms are found through a KVK and volunteers, not by chance. The intervals are valid only for farms *like these*.
- No interval covers a district, season, phone or variety that is missing from the test.
- One season is not every season.
- **If fewer farms are found, publish the result as "inconclusive".** Do not lower the limits.

## Present check against these limits

For orientation only, because these photos were not a locked test:

| | V2's crop check in new places | Limit |
| --- | --- | --- |
| Cotton accepted | 29 of 123, 24% | 95% |
| Groundnut accepted | 0 of 616 | 95% |
| Cotton accepted as groundnut | 10 of 123, 8.1% | 2% |
| Groundnut accepted as cotton | 71 of 616, 11.5% | 2% |
| Other crop accepted (chilli) | 4 of 561, 0.7% | 1.5% |
| Real non-plants | Not testable | 1.5% |

## Method sources

- C. J. Clopper and E. S. Pearson (1934), *Biometrika* 26, 404–413: exact interval.
- E. L. Korn and B. I. Graubard (1998), *Survey Methodology* 24, 193–201: interval for grouped data with few errors.

We cite both from memory and did not open them for this task. **A statistician should check this page before it is approved.**

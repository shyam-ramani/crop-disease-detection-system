# Phase 9 — Statistical analysis plan

For: the project lead, a statistician and the AI team. Date: 27 December 2026.

**Status: `PROVISIONAL`. All numbers on this page are examples with stated assumptions. They are not a standard and not a target. A statistician should check
the plan before it is agreed.**

The plan must be final and signed before the test photos are used.

## 1. Questions

| # | Question | Unit | Main measure |
| --- | --- | --- | --- |
| 1 | How often is the name right, for each confirmed condition? | Plant | Share of right names for each class |
| 2 | How often is a wrong name shown? | Plant | Share of wrong names among all, and among the shown ones |
| 3 | How often are sick plants shown as healthy? | Plant | Share |
| 4 | How often is a name shown for a wrong crop, an unknown disease or a photo without a plant? | Photo | Share for each situation |
| 5 | Can the stated confidence be trusted? | Photo | Calibration table, ECE, Brier score |
| 6 | Do experts agree? | Plant | Kappa or alpha |
| 7 | Is V2 different from V1 on the same photos? | Photo, in pairs | Difference |

Everything else is exploration and is called so.

**One photo for each plant and visit.** The main analysis uses the upper side of one leaf (`leaf_upper`), because more photos of one plant are not more
evidence. The `photo-set` command chooses it. Other views can be tested in a separate run.

## 2. Sampling

| Item | Plan |
| --- | --- |
| Population | Cotton and groundnut plants on farms in the visited districts, in the visited season. **Not all of Gujarat** |
| Sampling unit | First the farm, then plants in the field |
| Unit of analysis | Plant, grouped by farm group |
| Sampling frame | A list of farms, from a KVK or a state department, before anybody is chosen. We have none yet |
| Choice of farms | Draw at random within district and crop, if a list exists. If only volunteers take part, say so: results then hold for farms like these |
| Choice of plants | Random plants or a fixed walking pattern, for the survey counts. For rare diseases, sick plants may be sought in addition. They are not part of the survey counts, so they never say how common a disease is |
| Include | Consent, known crop, plant code, date, district, photo from the visit |
| Exclude | No consent, person in the photo, photo from elsewhere, plant already known to the model. **Never exclude a photo because it is difficult or the model fails** |
| Healthy plants | From the same fields, in similar number, chosen the same way |
| Return visits | Help to see a disease develop. Two visits to one plant are not two plants |
| Disease confirmed | By experts with valid approvals. Ten diseases also need a laboratory. See the [field protocol](03_GUJARAT_FIELD_PROTOCOL.md#3-five-kinds-of-cases) |
| Uncertain labels | Counted and shown. Not used as right or wrong |

**Known sources of error**

| Error | What we do |
| --- | --- |
| Volunteers may have better farms | Record how each farm was found, in `notes` of the farm table |
| Collectors like to photograph clear symptoms | Random plants, and severity written down |
| All sick plants from one farm | Healthy plants from the same farm, and farm as the unit |
| Experts see the photo only | Laboratory where a photo cannot decide |
| Difficult photos disappear | Count every excluded photo with its reason |
| Season and phone change together | Show who used which phone, where and when |

**Many photos from one farm are not a test for Gujarat**, however many they are.

## 3. How many plants and farms?

**No universal number exists.** It depends on what we want to know. The program asks for each assumption with its source and has no default values.

| Assumption | Meaning |
| --- | --- |
| Expected share | For example, 90% right names |
| Half width | How exact the answer should be, for example ±10 points |
| Likeness | How similar plants of one farm are. 0: not at all. 1: all the same. **Not known for Gujarat** |
| Plants for each farm | |
| How common the condition is | Decides how many plants must be inspected |
| Number of statements | Each class, district or season with its own result needs its own plants |
| Expert time | Reviews for each plant, and reviews a person can do in a day |

**Method.** Find the smallest number of independent plants for which the exact 95% interval is narrow enough. Then multiply it by
`1 + (plants per farm − 1) × likeness`, because plants of one farm are alike. The same type of interval is used later for the results.

**Examples for one class. Every input is only an assumption.**

| Expected | Exactness | Likeness | Plants per farm | Independent plants | **Plants needed** | **Farm groups** |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 90% | ±10 points | 0.1 | 1 | 44 | 44 | 44 |
| 90% | ±10 points | 0.1 | 10 | 44 | 84 | 9 |
| 90% | ±10 points | 0.1 | 30 | 44 | 172 | 6 |
| 90% | ±10 points | 0.3 | 5 | 44 | 97 | 20 |
| 80% | ±10 points | 0.1 | 10 | 70 | 133 | 14 |
| 90% | ±5 points | 0.1 | 10 | 158 | 301 | 31 |
| 90% | ±5 points | 0.3 | 10 | 158 | 585 | 59 |

What the examples show:

- **More farms help more than more plants on the same farm.**
- To show that a model with 90% is really better than 80% (power 80%, one-sided error 5%), 83 independent plants are needed. That is 158 plants from
  16 farm groups at a likeness of 0.1.
- If only 5 of 100 plants have the disease, 84 sick plants mean about 1,680 inspected plants.
- Nine classes with 84 plants each, two reviews for each plant and 60 reviews a day: 756 plants, 1,512 reviews, 26 expert days.
- With fewer than 10 farm groups, our program marks a result as too small for a conclusion. That is a rule of this project, not a theorem.

The likeness must be measured in the pilot. Then the plan is calculated again. Older pages of this project name other targets, such as 300 plants from
10 farms. **They are proposals too. No target is agreed.**

## 4. Methods

| Purpose | Method | Why | Not suitable when |
| --- | --- | --- | --- |
| Share with interval | Korn-Graubard: exact interval with a smaller number of plants, because plants of one farm are alike | Works also near 0% and 100% | Only one farm group: no interval is given |
| F1, ECE, kappa, differences | Bootstrap that redraws whole farm groups, 95% | These have no simple formula | Few farms: the interval is too narrow. Below 10 groups we show it with a warning |
| V1 against V2 on the same photos | Test that swaps the two models within whole farms | Respects farms | One farm group |
| The same, one photo from each farm | Exact McNemar test | The usual test for pairs | **Several photos from one farm.** It treats them as independent. We print it only for comparison |
| Two experts | Cohen's kappa with a farm interval | Corrects for agreement by chance | Almost all photos show one disease |
| Several experts, gaps in the table | Krippendorff's alpha | Any number of experts | No photo has two reviews |
| Several questions at once | Holm correction | Otherwise something is always "significant" | One main question |
| Sensor against reference | Mean difference and 95% limits of agreement | Shows size and direction of the error | Differences grow with the value. Then show them by range |

A small p-value does not mean that a difference matters in the field. We report the difference and its interval first.

## 5. Rules for difficult points

| Point | Rule |
| --- | --- |
| **Farms** | Every interval and test uses farm groups, never single photos |
| **Unequal classes** | Results for each class, macro F1 and balanced accuracy. Overall accuracy only beside them |
| **Missing data** | Never guessed or filled in. `check` counts empty and unknown values in each column. If plants with missing data differ from the others, say how |
| **Uncertain labels** | Main analysis: confirmed labels only. Beside it: the lowest and highest result that the photos on which experts differ or cannot decide could cause. All other unconfirmed photos are only counted |
| **Disagreement of experts** | Shown as such. These photos are not judged |
| **Groups** | Phone, light, background, stage, severity, district and month are looked at. They can show a problem. They cannot prove that there is none |
| **Places** | Results for each district. A total for several districts names them. No statement about districts without farms |
| **Season** | One season is one season. The report names the months |
| **Many comparisons** | One main question for each crop, fixed before. Holm correction for the classes |
| **Several looks at the data** | The final test is opened once. A result on development photos is called a development result |

## 6. Fixed before the final test

- [ ] Main question for each crop, and the classes with an own statement
- [ ] Assumptions of section 3, with the likeness from the pilot
- [ ] Limits for a good result, signed by the project lead and an expert
- [ ] Which photo of each plant is used
- [ ] How uncertain and missing data are treated
- [ ] Version and checksum of the model and of this package
- [ ] What the report says if fewer farms than planned take part: **"inconclusive"**. The limits are not lowered

## 7. Every report must show

1. Number of photos, plants, farm groups, districts and months
2. Excluded photos, with reasons
3. Results for each class with intervals, and classes without photos
4. Wrong names that were shown, and sure but wrong answers
5. The twelve [situations](06_MODEL_VALIDATION_METHODOLOGY.md#6-wrong-crops-and-unknown-problems), also those that were not measured
6. What the sample cannot show

## 8. Limits of these methods

- With few farms, no method is reliable. The interval is then only a rough picture.
- The likeness between plants is estimated from the same data. If a class has almost no errors, a small value (0.02) is assumed.
- The sample size method assumes farms of equal size and one simple measure of likeness.
- The formulas were tested with published examples and simulations. A statistician has not checked the plan.

## Sources

| Topic | Source |
| --- | --- |
| Krippendorff's alpha, with examples that our tests repeat | [Krippendorff 2011](https://www.asc.upenn.edu/sites/default/files/2021-03/Computing%20Krippendorff%27s%20Alpha-Reliability.pdf) |
| Exact interval with a reduced sample size | [NCHS tutorial](https://wwwn.cdc.gov/nchs/nhanes/tutorials/reliabilityofestimates.aspx) |
| Methods for grouped pairs, and why the simple McNemar test does not fit | [R package clust.bin.pair](https://cran.r-project.org/web/packages/clust.bin.pair/refman/clust.bin.pair.html) |

## Command

```powershell
ml\.venv\Scripts\python.exe -m ml.field_validation sample-size --assumptions "D:\private\assumptions.json"
```

Each assumption looks like this: `"likeness": {"value": 0.1, "source": "assumption, to be measured in the pilot"}`. Without a source, the program refuses.

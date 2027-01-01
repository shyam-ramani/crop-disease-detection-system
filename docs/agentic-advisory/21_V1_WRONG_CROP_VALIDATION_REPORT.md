# What happens if the wrong crop is chosen?

For: the project lead, Member 1 and Member 2. Date: 27 December 2026.

**Not solved. V1 never checks the crop. With the wrong crop chosen, it still named a disease for 126 of 240 photos today. A small patch stops mistakes that the
records can show. The rest needs a crop check that works in new places, and that needs new photos.**

## 1. How the crop reaches the model

| Step | What happens | Check |
| --- | --- | --- |
| App | The farmer chooses the crop, or it is filled in from the field | None |
| Backend | The chosen name wins over the crop of the field ([line 101](../../backend/src/services/prediction.service.ts#L101)) | Only: is it cotton or groundnut? |
| AI service | `/predict/{crop}` loads the model of that crop | Photo quality, not the crop |
| Model | Knows only the classes of its own crop, so it always picks one of them | None |

The answer says this openly: `crop_identity_checked` is always `false`.

**Two mistakes found in the app and backend**

| Mistake | Example |
| --- | --- |
| The app keeps the old crop when another field is chosen ([line 167](../../frontend/src/pages/DiagnosePage.jsx#L167)) | Cotton field, then groundnut field: "cotton" is still sent |
| The backend accepts a crop that contradicts the field | Field recorded as groundnut, photo checked as cotton |

## 2. Measurement of today

598 photos of the project, up to 60 for each group and crop, through the real V1 answer. No model, limit or setting was changed. The rules were written down before the run.
"Named" means a disease or "healthy" is shown as `ACCEPTED`.

| Photos | Number | Named today | Limit 0.95 | Limit 0.99 | Other model less sure | Other model accepts nothing |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Wrong crop, known sources** | 120 | **59** | 18 | 4 | 13 | 4 |
| **Wrong crop, new source** | 120 | **67** | 21 | 5 | 43 | 34 |
| Other plants | 120 | **37** | 9 | 3 | 29 | 22 |
| Right crop, known sources: right names | 120 | 108 | 102 | 90 | 105 | 58 |
| Right crop, new source: right names | 118 | 21 | 8 | 7 | 18 | 15 |

In the first three rows every name is wrong. In the last two rows a smaller number means lost right answers.

**A higher limit is not enough.** At 0.95, 39 of 126 wrong names stay, and in new places 13 of 21 right names are lost. V1 can be very sure about the wrong crop.

Limits of this measurement: labels come from the publishers, the photos were used in earlier studies, "new source" means one source for each crop, and nothing comes
from Gujarat. Raw numbers: [wrong_crop_results.json](../../ml/experiments/e8_advanced_analysis/wrong_crop_results.json).

## 3. The four options

| Option | Stops | Does not stop | Status |
| --- | --- | --- | --- |
| A. Check the input against the field | A choice that contradicts the record | A wrong photo, or a wrong record | **Patch ready**, for Member 2 |
| B. Compare with the model of the other crop | 46 of 59 in known sources, 24 of 67 in the new source | Most other plants: 29 of 37 stay. 43 of 67 in the new source | Idea only. Changes live answers and doubles the time |
| C. A crop check of its own | All of it, if it works | | The present one fails: in [an earlier trial](../ai-reliability/crop-check-guard-trial/05_FINAL_CROP_CHECK_GUARD_TRIAL_REPORT.md) it refused 94 of 123 real cotton and 616 of 616 real groundnut photos from new sources |
| D. Hold back and ask an expert | Harm from uncertain results | Results where V1 is sure and wrong | [Patch ready](20_P0_PREDICTION_SAFETY_PATCH_REPORT.md), for Member 2 |

## 4. What was built

[member2-crop-choice-check.patch](../integration-resolution/proposals/member2-crop-choice-check.patch), applied after revision 3. It changes no model.

| Part | Change |
| --- | --- |
| App | The crop of the newly chosen field replaces the old choice |
| Backend | Field recorded as groundnut, cotton chosen (or the reverse): 400 with "Please check which crop is on the photo". No model runs, nothing is stored |

A field with another name, such as "Bt cotton" or "Kapas", is **not** refused, because the rule does not know these names. Without a field there is nothing to compare.

Tested in the copy: backend and app tests, and once in the real chain, where the contradiction got 400.

## 5. Proposals that need approval

| # | Proposal | Who decides | Our view |
| --- | --- | --- | --- |
| 1 | Apply the crop choice patch | Member 2 | Yes |
| 2 | Option B as a rule for `REVIEW_REQUIRED` | Project lead | Test first with new photos and a pass limit fixed before. It costs 3 of 108 right names in known sources and 3 of 21 in the new source |
| 3 | A new crop check with new photos | Project lead | Follow the [existing plan](../ai-reliability/generalizable-crop-check/08_FINAL_GENERALISED_CROP_CHECK_PLAN.md). Training is a separate decision |

**Until number 3 has passed its test, nobody should say that the crop is checked, and V1 stays in internal tests.**

## 6. Repeat the measurement

```powershell
$env:CUDA_VISIBLE_DEVICES = ""
ai-service\venv\Scripts\python.exe ml\experiments\e8_advanced_analysis\measure_wrong_crop.py 60   # about 2 minutes
```

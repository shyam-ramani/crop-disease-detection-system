# 02. Experiment design

For the AI team. 26 December 2026. Written before the test tool and before any result of this trial.

> **Every photo goes through V1 alone and through "crop check, then V1". Only the crop check of V2 is loaded, so a disease name from V2 is impossible.**

## The two pipelines

| Step | A. V1 alone (today) | B. Crop check, then V1 (trial only) |
| --- | --- | --- |
| 1 | The service's own photo check | The same result |
| 2 | – | Crop check. A rejection ends here |
| 3 | V1 answers | V1 answers, only after an acceptance |

## Decision of the crop check

The rules, limits and names are the service's own. We changed nothing.

| Order | If | Result |
| --- | --- | --- |
| 1 | The two best classes are less than 0.30 apart | `REJECTED_LOW_GATE_MARGIN` |
| 2 | Best class is "not a plant" | `REJECTED_NON_PLANT` |
| 3 | Best class is not the chosen crop | `REJECTED_UNSUPPORTED_CROP` |
| 4 | Otherwise | `ACCEPTED`, V1 runs |

V2's blur, light and unfamiliar-photo checks are **not** part of the guard. Numbers in the earlier V2 report used all of V2's checks, so they can differ from ours.

## Safety rules

- If the crop check fails, the result is `GUARD_ERROR`. No disease is named and V1 does not run.
- If V1 fails after an acceptance, the result is `V1_ERROR`. It never counts as correct.
- A photo that the photo check refuses gets `REFUSED` in both pipelines.
- The tool runs in its own process, writes only to its own result folder, and stops if a model file changes.
- The web service, its settings and its default model are not touched.
- Results contain a code made from the photo's hash, not a file name or position.

## Words used

| Word | Meaning |
| --- | --- |
| Named | V1 showed a disease or "healthy" without a warning (`ACCEPTED`) |
| Any label | V1 returned a label, with or without a warning |
| Wrong label | A label on a photo of another crop or no plant, on a disease V1 does not know, or one that differs from the published label |
| False rejection | The guard rejected a real photo of the chosen crop |

A rejected photo is never counted as a correct prediction. A rejection does not prove that a photo shows another crop.

## Measurements

1. **Wrong photos:** wrong names from V1, how many the guard stops, how many remain.
2. **Real cotton and groundnut:** accepted and rejected, by disease and by source.
3. **Disease results:** agreeing and differing answers kept or stopped, sick called healthy, healthy called sick.
4. **Unknown diseases:** the same, listed separately.
5. **Cost:** time and peak memory on this computer.

Every share comes with its counts and an exact 95% confidence interval. Groups are never added up into one accuracy.

## Limits set before the run

We already knew two earlier results: the crop check recognised none of 616 Kenyan photos and failed 49 of 65 cotton photos with unknown diseases. So these limits are fixed in advance, but they are not blind.

| Question | Limit |
| --- | --- |
| Known sources: false rejections, for each crop | At most 2%. This is the limit used when the crop check was tuned |
| New places: false rejections, for each crop | At most 10% |
| Wrong photos named by V1 that the guard stops | At least 90%, for known and new sources |
| Real non-plant photos tested | At least 100 |

| Decision | When |
| --- | --- |
| **A. Not suitable** | For either crop, false rejections in new places are clearly above 20% (whole confidence interval) |
| **B. Promising, not enough evidence** | Protection works, but a limit is missed or cannot be tested |
| **C. Candidate for an internal pilot** | All limits are met |
| **D. Strong evidence** | As C, with approved field photos and expert labels |

## How to repeat it

From the project folder, on Windows:

```
ai-service\venv\Scripts\python.exe ml\evaluation\crop_check_guard_trial.py run --sets all
ai-service\venv\Scripts\python.exe ml\evaluation\crop_check_guard_trial.py speed
ai-service\venv\Scripts\python.exe ml\evaluation\summarise_crop_check_guard_trial.py
ai-service\venv\Scripts\python.exe -m pytest ai-service\tests\test_crop_check_guard_trial.py
```

The first two write to `ml/evaluation/staging_runs/`, which Git ignores. The third writes the summary, `ml/evaluation/crop_check_guard_results.json`.

# Advanced AI: architecture

For: Member 1 and Member 2. Date: 27 December 2026.

**Nine fixed steps around V1, behind an address that is off by default. A step can hold a result back. No step can make a result stronger.
Research only, not approved for farmers.**

## 1. How a photo moves through the steps

```
POST /v1/image-analyses   (ENABLE_ADVANCED_ANALYSIS=true)
  |
  file checks ............... refuse damaged, oversized or unsupported files
  1 image_quality ........... separate values; blur and light can hold back
  2 disease_classification .. V1, unchanged
  3 crop_identification ..... V2's crop check as a signal
  4 image_enhancement ....... corrected copy, only for difficult light; V1 looks again
  5 unknown_detection ....... is the photo like V1's training photos?
  6 disease_localization .... heat map of the area V1 used
  7 environmental_context ... existing environment service; never changes the result
  8 second_opinion .......... old ResNet18
  9 verification ............ fixed rules -> final status, category, research case

POST /v1/observation-comparisons
  records fit? -> photos good enough? -> line up both photos -> alike enough? -> compare the shared part
```

V1 runs before the crop check, because no step may depend on the crop check being right.

## 2. Who does what

| Part of the task | File in `ai-service/app/services/image_analysis/` | State |
| --- | --- | --- |
| Image understanding | `models.py` (`CropSignal`) | Only "plant or not" and "other crop", as a signal |
| Quality | `quality.py`, `pixels.py` | Implemented and tested |
| Corrected copy | `enhancement.py` | Implemented and tested |
| Crop identification | `models.py`, `orchestrator.py` | Signal only, never confirmed |
| Disease classification | Existing V1 | Reused, unchanged |
| Place of the symptom | `localization.py` | Rough area only |
| Several diseases | `localization.py` (overlap), `ml/experiments/e8_advanced_analysis/multi_label.py` | Tools only. Needs data |
| Environment and knowledge | Existing services | Reused, unchanged |
| Second opinion | `models.py` (`SecondModel`), `models.json` | Implemented and tested |
| Verification and category | `verification.py` | Implemented and tested |
| Follow-up | `progression.py` | Implemented, tested with software-made changes |
| Order, time limit, trace | `orchestrator.py` | Implemented and tested |

The "agents" of the task are these steps. They are ordinary functions with checked input and output.

## 3. Rules that always hold

| Rule | How |
| --- | --- |
| Only towards caution | `verification.py`. The answer format also refuses an accepted result that has reasons against it |
| No loops | The order is fixed, and each step runs once |
| Time | One limit for the request (12 seconds). After it, no further step starts |
| No repeated tries | The same photo gives the same answer, so a second try has no use |
| A step fails | Result is held back with `CHECK_MISSING`. If V1 fails, the request fails |
| Changed model file | The step is switched off, not the service |
| No language model | None is used |
| No storage | Nothing is kept. Uploads above 1 MB are in a temporary file for the time of the request, as in `/predict` |
| V1 and V2 | Not changed. V2's disease models are never loaded here |

## 4. Photo quality and the corrected copy

| Value | Effect | Limit |
| --- | --- | --- |
| Blur, brightness (middle of the photo) | Hold back, "take the photo again" | V1's own limits |
| Resolution, sharpness of the whole photo, contrast, noise, lost dark and bright parts, share of leaf colours | Note only | Unusual among 603 tuning photos of V1. `NOT_APPROVED` |
| Something covers the leaf, distance, direction of the leaf | Reported as `NOT_MEASURED` | None |

The copy changes only brightness and contrast, and removes grain if the photo is noisy. **White balance is left out, because the colour of a leaf is the
evidence. Sharpening is left out, because it invents details.** A good copy never rescues a poor original.

## 5. What each status means

| Final status | When |
| --- | --- |
| `ACCEPTED` | V1 is sure, and every other step ran and had no objection. **Still not a confirmed diagnosis** |
| `LOW_CONFIDENCE`, `AMBIGUOUS` | As decided by V1 |
| `REVIEW_REQUIRED` | V1 is sure, but the photo is poor, a check is missing, or steps disagree |
| `UNKNOWN` | Not recognised as a plant or as the chosen crop, or unlike V1's training photos |

| Category | Can it occur? |
| --- | --- |
| `NON_PLANT_IMAGE`, `UNSUPPORTED_CROP`, `OTHER_CROP` | Yes, from the crop signal |
| `POOR_QUALITY_IMAGE`, `UNCERTAIN_RESULT`, `KNOWN_DISEASE`, `HEALTHY_PLANT` | Yes |
| `UNKNOWN_DISEASE` | Yes. It means "looks like this crop, but unlike the known classes". It is no discovery |
| `UNRELATED_IMAGE` | **Never.** Nothing here can tell it from other photos without a plant |

People, animals, vehicles, buildings and soil have names in the contract, but the service never returns them.

## 6. Comparing two photos of one plant

1. Same farm, plant and crop? Right order in time? Both photos good enough?
2. Line up the photos by rotation, size and position.
3. Not alike enough: `COMPARISON_UNRELIABLE`. This is the normal answer in case of doubt.
4. Even out the light, using the part that both photos share.
5. Compare one value: the share of leaf-coloured pixels that are not green.

**This value is no spot area and no severity.** Autumn colours or a brown background can change it as well. If more than half of the leaf changes its
colour, step 4 hides a part of the change, or step 3 stops the comparison.

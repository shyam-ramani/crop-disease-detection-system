# Advanced AI: measurements and tests

For: Member 1, the project lead and reviewers. Date: 27 December 2026.

**The added checks stop most wrong disease names on photos from new sources. They also stop most of the few right ones there, and every groundnut
photo. So this is caution, not better recognition. Nothing was tested with photos from Gujarat.**

"Right" means "same as the publisher's label". Raw numbers: [chain](../../ml/experiments/e8_advanced_analysis/chain_results.json),
[familiarity](../../ml/experiments/e8_advanced_analysis/familiarity_results.json),
[comparison](../../ml/experiments/e8_advanced_analysis/comparison_results.json).

## 1. V1 alone and with all checks

Up to 100 random photos per group and crop, 1,221 photos in total. The table counts photos for which a class is accepted.

| Photos | Number | V1: right | V1: wrong | All checks: right | All checks: wrong |
| --- | ---: | ---: | ---: | ---: | ---: |
| Same sources, not seen by any of the models | 178 | 159 | 3 | 150 | 1 |
| Same sources, not seen by V1 and ResNet18 | 200 | 170 | 9 | 161 | 8 |
| New source, known disease, cotton | 58 | 14 | 37 | 5 | 1 |
| New source, known disease, groundnut | 100 | 4 | 12 | 0 | 0 |
| New source, unknown disease | 165 | 0 | 101 | 0 | 0 |
| New source, wrong crop chosen | 200 | 0 | 98 | 0 | **7** |
| Other crops | 200 | 0 | 60 | 0 | 0 |

- On new sources with a known disease, wrong names fall from 49 to 1, and right names from 18 to 5.
- **On groundnut from the new source, nothing at all is accepted.** The module is not useful there yet.
- Zero in a group of 100 to 200 photos is no proof of zero in use.
- The photos of the new sources were used in earlier studies of this project. The other-crop photos are of a kind that the crop check may know from its
  training. Real results can be worse.

### Which check stopped the wrong names?

One photo can be stopped by several checks.

| Photos | Wrong names of V1 | Crop signal | Unfamiliar photo | Second model | Corrected copy |
| --- | ---: | ---: | ---: | ---: | ---: |
| New source, known disease | 49 | 45 | 23 | 13 | 0 |
| New source, unknown disease | 101 | 90 | 53 | 51 | 5 |
| Wrong crop chosen | 98 | 81 | 56 | 52 | 1 |
| Other crops | 60 | 60 | 34 | 30 | 1 |

**The crop signal does most of the work, because it rejects most real photos from new sources**, not because it recognises them. The corrected copy
helps very little.

## 2. Unknown photos

Share of photos below the limit of the score:

| Photos | Cotton | Groundnut |
| --- | ---: | ---: |
| Same sources (should stay) | 25 of 492 | 31 of 712 |
| New source, known disease (should stay) | 32 of 58 | 413 of 500 |
| New source, unknown disease | 48 of 65 | 74 of 116 |
| Wrong crop chosen | 520 of 616 | 78 of 123 |
| Other crops | 142 of 150 | 120 of 150 |

**The score notices "different from the training photos". It cannot tell a new disease from a known disease photographed at a new place.**

The score planned first (distance to the middle of a class) was worse for groundnut. We changed to the energy score after seeing these results. The
limit comes only from V1's tuning photos, but the choice of the score is therefore not independent.

## 3. Heat map

264 correctly recognised diseased leaves. We covered the shown area, and then other areas of the same size.

| Covered | Median fall of the score of the class |
| --- | ---: |
| The shown area | 0.89 |
| Other areas | 0.59 |

The shown area mattered more in 197 of 264 photos (75%). In 67 it did not. Covering any part disturbs the model strongly, so the heat map is a hint and no
proof. The field size is 7 by 7. There are no expert outlines, so nobody knows how often it hits the diseased spot.

## 4. Comparing two photos

160 leaves. The second "photo" was made by software. **No real plant was followed over time.**

| Test | Result |
| --- | --- |
| Same leaf, turned, moved, other size or light | Accepted for 152 to 160 of 160, depending on the change. 0 to 6 false changes |
| Another leaf | Wrongly accepted 2 of 480 times |
| Brown patches on 10% of the leaf | Accepted 144 of 160 times, 138 of them found |
| Brown patches on 20% | Accepted 69 times, all found |
| Brown patches on 30% | Accepted 8 times, all found. The other 152 were "unreliable" |

A strong change therefore mostly gives "cannot be compared", not "worse". The limits were set with the same photos.

## 5. Photo quality

40 photos each were blurred, darkened or made too bright by software. None was accepted. The limits for the notes describe what is unusual among V1's tuning
photos. Nobody compared them with the judgement of people.

## 6. Speed

On this computer's processor, 48 photos: median 108 ms, 95% within 381 ms, without the time for the upload. The four steps with the most time are quality,
V1, the second model and the unknown check, each about 22 to 24 ms. The step "heat map" is short because its calculation is part of the unknown check. No
load test was done. Only one analysis runs at a time.

## 7. Tests

| Tests | Passed | Skipped | Failed | Before |
| --- | ---: | ---: | ---: | ---: |
| AI service | 1,019 | 2 | 0 | 931 |
| Knowledge base and field package | 227 | 0 | 0 | 227 |
| Training pipeline | 177 | 0 | 0 | 177 |
| Field validation | 456 | 0 | 0 | 456 |
| Experiments | 81 | 0 | 0 | 73 |
| Backend | 127 | 0 | 0 | 127 |
| Frontend | 7 | 0 | 0 | 7 |

The two skipped tests need a right to create links and a graphics card version of PyTorch. No existing test was weakened. In
[conftest.py](../../ai-service/tests/conftest.py), one name was added to the clean-up list.

| Tested | How |
| --- | --- |
| Each step, each status, each reason | With small untrained models |
| Failed, missing and changed models, time limit, wrong input | Yes |
| Photo analysis over HTTP with the real models | One cotton leaf and one other plant as a test. A groundnut leaf by hand |
| Comparison over HTTP | With small untrained models. The 160 photos of section 4 used the comparison code directly |
| Backend or app together with the new addresses | **No.** Nothing calls them yet |
| Several diseases, soil, animals, vehicles, buildings, people | **`BLOCKED`**, no photos |

## 8. Repeat

```powershell
ai-service\venv\Scripts\python.exe ml\experiments\e8_advanced_analysis\evaluate_chain.py       # about 4 minutes, needs the local photos
ai-service\venv\Scripts\python.exe ml\experiments\e8_advanced_analysis\measure_comparison.py   # about 2 minutes, writes only with --write
```

# 03. Photos that should not get a disease name

For the AI team, Member 2 and the project lead. 26 December 2026.

"Out of distribution" (OOD) means that a photo is unlike the training photos.

> **V2 rejects such photos in every test we could run. V1, the default, does not check for them.**
>
> No system recognises every wrong photo. Real photos of people, soil and equipment could not be tested here.

**Update, same day:** a larger test found one photo of another crop, out of 1,801, that V2 accepted. V2 also named 3 of 65 unknown cotton diseases. See the [staging trial](v2-staging-trial/05_WRONG_PHOTO_AND_OOD_TRIAL.md).

## V2's layers

V2 already had these layers, so we added no second system. No limit was changed.

| Order | Check | Answer |
| --- | --- | --- |
| 1 | File, format, size and shape | `400`, `413`, `415` |
| 2 | Blur and light | `REJECTED_QUALITY` |
| 3 | Not a plant | `REJECTED_NON_PLANT` |
| 4 | Another crop, or the wrong crop chosen | `REJECTED_UNSUPPORTED_CROP` |
| 5 | Crop check undecided | `REJECTED_LOW_GATE_MARGIN` |
| 6 | Crop is right, but the photo is unfamiliar | `REJECTED_OOD` |
| 7 | Label is uncertain | `ACCEPTED`, with `low_confidence` and a status |

After a rejection, `disease_prediction` is empty, `prediction_status` is `UNKNOWN`, and `decision_reasons` names the check. A rejection never says "healthy" and never names a disease.

## Results

| Test | V2 | V1 |
| --- | --- | --- |
| 300 photos of chilli, tomato, wheat and other crops | **0 accepted.** 154 quality, 144 other crop, 2 undecided | **85 (28%) got a disease name without a warning** |
| Leaf photo sent as the wrong crop | Rejected | Not checked |
| Drawings of a house and a vehicle, brown noise, checkerboard | Rejected | Held back as uncertain |
| Colour noise | Rejected | `bacterial_blight` with confidence 1.0 |
| Cotton leaf with red and blue swapped | Passes the crop check, then `REJECTED_OOD` | Accepted with confidence 0.85 |
| Tiny or very thin photos | Rejected | Held back with a warning |
| Cotton leaf with one half black | **Accepted**, with the right label | Accepted, with the right label |

The cost: V2's last check also rejected 14 of 486 real cotton photos and 33 of 715 real groundnut photos. Without it, 11 of those 47 would have had a wrong label.

## Unknown diseases

An [earlier experiment](../agricultural-intelligence/06_MISSING_DISEASE_TRAINING_REPORT.md) used 616 groundnut photos from Kenya. They include web blotch, a disease that neither model knows.

- V1 gave all 116 web blotch photos the name of another class.
- V2's crop check recognised **none** of the 616 as groundnut, so it would reject them all. That is safe, but it also shows that V2 may reject real groundnut photos from a new place.

So V2 has not shown that it can recognise an unknown **disease**. It rejects unfamiliar **photos**.

## Test status

| Case | Status |
| --- | --- |
| Cotton, groundnut, another crop, blurry, dark, corrupted, empty, oversized, odd sizes | Tested |
| Non-plant | Partly tested: drawings and noise only |
| Unfamiliar photo after the crop check | Tested with the real models |
| Real photos of soil, people, animals and equipment | **Blocked.** The 650 project photos are no longer on this computer |
| Unknown disease on Indian photos | **Blocked.** No such photos |

Tests: [test_rejection_matrix.py](../../ai-service/tests/test_rejection_matrix.py), [test_v2_reliability.py](../../ai-service/tests/test_v2_reliability.py). One test records V1's limit on purpose, so that nobody mistakes high confidence for a crop check.

## Recommendation

**Try V2 in staging.** It is the only tested protection against photos of the wrong thing. Turning it on needs the project lead's approval and a setting in both services. Watch how many real groundnut photos it rejects.

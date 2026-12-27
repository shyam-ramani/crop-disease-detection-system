# 05. Photos that should not get a disease name

For the project lead, the AI team and Member 2. 26 December 2026.

> **V2's protection against photos of other crops is reproducible.** With all 1,801 photos instead of 300, V2 let one through. V1 named a disease for 461.
>
> **V2 does not recognise unknown diseases.** Two photos of Cercospora were called leaf reddening, and one of grey mildew was called healthy.

"Named" means that a label was shown without any warning.

## Results

| Photos | Status | Count | V1 named | V2 named | Why V2 rejected |
| --- | --- | ---: | ---: | ---: | --- |
| Cotton leaf sent as groundnut, or the reverse (sample of 1,201) | Tested | 300 | 144 | **0** | 287 other crop, 11 blurry, 2 undecided |
| Other crops, the same 300 as before | Tested | 300 | 80 | **0** | 154 blurry, 144 other crop, 2 undecided |
| Other crops, all test photos | Tested | 1,801 | 461 | **1** | 951 blurry, 831 other crop, 12 undecided, 4 unfamiliar, 1 not a plant |
| Drawings of a house and a vehicle, patterns, noise | Tested | 12 | 2 | **0** | 8 not a plant, 2 other crop, 2 undecided |
| Damaged files, text, GIF | Tested | 8 | 0 | 0 | Refused before any model runs |
| Unknown disease: groundnut web blotch, Kenya | Partly tested | 116 | 58 | 0 | 102 other crop, 10 undecided, 4 blurry |
| Unknown disease: cotton Cercospora and grey mildew | Partly tested | 65 | 53 | **3** | 34 other crop, 15 undecided, 7 unfamiliar, 1 blurry |
| Real soil, tools, objects and surroundings | **Blocked** | 0 of 650 | – | – | Photos are not on this computer |
| Real people and animals | **Blocked** | 0 | – | – | No photos exist in the project |

Correct cotton and groundnut photos are in reports [03](03_COTTON_V1_V2_COMPARISON.md) and [04](04_GROUNDNUT_V1_V2_COMPARISON.md).

## Compared with the earlier findings

- **300 photos, V2:** reproduced exactly, check by check.
- **300 photos, V1:** reproduced. V1 was confident about the same 85 photos. We now count 80, because 5 of them get another warning: 4 for quality and 1 for rosette.
- **New:** the full set shows that "V2 accepts none" was a result of the sample size. V2 called a maize leaf "herbicide growth damage" on cotton, with a confidence of 0.80. With 1 in 1,801, the true rate may be up to 0.3%.

## How far to trust this

- **The other-crop photos come from the same datasets that trained the crop check.** New crops and cameras may give worse results.
- **927 of the 1,801 photos are one wheat dataset**, and nearly all of them failed the blur check. Without it, V2 let 1 of 874 photos through and V1 461.
- **The crop check does the work.** Alone, it would have stopped 1,795 of the 1,800 readable photos. The unfamiliar-photo check stopped 4 of the other 5.
- **The unknown diseases were rejected mostly for the wrong reason.** V2 said "this is another crop" about real cotton and groundnut. That is safe, but it means that V2 may [refuse real photos from new places](02_GROUNDNUT_FALSE_REJECTION_INVESTIGATION.md#a-larger-risk-photos-from-new-places).
- **The unknown-disease labels** come from the publishers, and no expert has checked them. A copy of the cotton dataset mentions synthetic pictures.
- Rejecting an unfamiliar photo is not the same as recognising an unknown disease. We make no claim that V2 finds every wrong photo.

## New problem: some camera photos are refused

**63 of the 65 unknown-disease cotton photos were refused by both versions as an unsupported format.** One of the 1,801 other-crop photos was refused too.

These are `.jpg` files with a second picture inside (MPO format). Some cameras and phones save photos this way. The service accepts only plain JPEG, PNG and WebP, so it answers `415`.

- For the table above, we saved the first picture of each file as PNG.
- We did not change the service, because this trial must not change production behaviour.
- **Fixed after the trial:** see the [MPO report](../mpo-compatibility/05_FINAL_MPO_COMPATIBILITY_REPORT.md). It also corrects the origin: the 63 photos come from one camera model, and we have none from a phone.

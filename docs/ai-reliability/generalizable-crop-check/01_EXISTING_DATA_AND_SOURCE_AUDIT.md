# 01. The photos we have, and where they come from

For the project lead and the AI team. 26 December 2026. Audit only: nothing was trained or changed.

> **We have thousands of photos but very few independent sources.** All cotton training photos come from Bangladesh, and two thirds of them from one phone on four days. All groundnut training photos come from India. Each crop has its own photo style, so a model can learn the style instead of the crop.
>
> **No source we have can serve as a locked test.** Every one was used for training, tuning or an earlier evaluation.

We measured all 16,554 photos on this computer that belong to the crop check or to later tests. The [audit script](calculations/audit_sources.py) repeats this.

## Cotton and groundnut sources

| | SAR-CLD | Ripon | AgML | 10361 | 1720 | Kenya |
| --- | --- | --- | --- | --- | --- | --- |
| Crop | Cotton | Cotton | Cotton | Groundnut | Groundnut | Groundnut |
| Original page | [b3jy2p6k8w](https://doi.org/10.17632/b3jy2p6k8w.2) | [t9hgvk2h9p](https://data.mendeley.com/datasets/t9hgvk2h9p/1) | Copy of [6hm6pc3y43](https://data.mendeley.com/datasets/6hm6pc3y43/2) | [22p2vcbxfk](https://doi.org/10.17632/22p2vcbxfk.3) | [x6x5jkk873](https://data.mendeley.com/datasets/x6x5jkk873/1) | [Zenodo 17053222](https://doi.org/10.5281/zenodo.17053222) |
| Photos used | 2,127 | 1,124 | 123 of 132 | 3,058 | 1,695 | 616 of 630 |
| Categories | 7 | 5 | 5 | 5 | 5 | 6 |
| Origin, as published | Gazipur, Bangladesh | Bangladesh | Unclear | Karnataka, India | West Bengal, India | Kenya |
| Farms | Unknown. Positions fall in 6 areas of about 1 km | Unknown | Unknown | Unknown | Unknown | Unknown |
| Camera | **One phone model**, Xiaomi 2201117SI | Unknown, data removed | Nikon D3300 for 124 of 132, plus 2 others | Unknown, data removed | Unknown, data removed | Unknown |
| Days | **4** | Unknown | 7 known, 73 photos on one day | Unknown | Unknown | Unknown |
| Style | Close leaf, in the field or against white | Picked leaf | Leaf in the field, often small | Leaf on the plant, often with a hand | Whole compound leaf on the plant | One picked leaflet |
| White background | 2% | **76%** | 0% | **0%** | **0%** | 13% |
| Several leaves or plants | Sometimes | Rare | Often | Often | Often | No |
| Size | 800 × 800 | 700 × 700 | 6000 × 4000 | 1200 × 800 | 4624 × 3472 | About 960 × 1280 |
| Labels checked by an expert | No evidence | No evidence | No evidence | No evidence | No evidence | No evidence |

"White background" means that the edge of the photo is plain and light. It is measured by a program, so single photos may be wrong. Style is from looking at samples of 12 to 28 photos for each source.

## Other crops and non-plants

| Source | Photos | Origin and camera | Style | White background |
| --- | ---: | --- | --- | ---: |
| Chilli, Mendeley tf9dtfz9m6 | 1,932 | India. Reduced to 256 × 256, camera unknown | Plants on red soil | 0% |
| Tomato rnbsw72zb5 | 1,028 | 2 phone models, 2 days, 714 with position | Leaves on the plant | 0% |
| Tomato rv3kxfv47y | 106 | 3 phone models, 1 known day | Picked leaf on grey paper | 1% |
| Wheat wgd66f8n6h | 406 | Ethiopia. 1 camera, 1 day | Leaf in the field or against clothes | 1% |
| **Wheat th422bg4yd** | 1,370 | India. Camera unknown | **Single leaf blade on pure black** | 0% |
| PlantDoc | 2,354 | Web. 235 camera models among 496 photos | Very mixed, some with text or stock-photo marks | 9% |
| Chilli, Kaggle | 584 of 592 | Web and one greenhouse phone | Fruit, whole plants, leaves | 0% |
| Real non-plants | **0 of 650** | Wikimedia (293 authors) and one soil set. The files are lost | – | – |
| Poor-quality photos | **0 of 480** | Artificially blurred or darkened copies. The files are lost | – | – |

No expert has checked these either. For this task, only "not cotton or groundnut" matters. PlantDoc and Kaggle come from the web, so mistakes are possible.

## Who used what

| Source | V1 trained | V2 trained | Crop check trained | Used to choose limits | In earlier evaluations |
| --- | --- | --- | --- | --- | --- |
| SAR-CLD, Ripon | Yes | Yes | Yes | Yes | Yes |
| 10361, 1720 | Yes | Yes | Yes | Yes | Yes |
| AgML cotton | No | No | No | No | Yes: blocked experiment, V2 trial, guard trial |
| Kenya groundnut | No | No | No | No | Yes. It also trained the blocked web blotch experiment |
| Chilli, both tomato, both wheat, PlantDoc | No | No | Yes | Yes | Yes |
| Chilli, Kaggle | No | No | No | No | Yes: guard trial |
| Non-plants | No | No | Yes | Yes | Yes, before the files were lost |

**AgML, Kenya and Kaggle are also used up.** They shaped the conclusions behind this plan, so any design made from now on has already "seen" them.

## Overlap between sources

| Finding | Meaning |
| --- | --- |
| No file is identical in two sources | Good |
| One chilli web picture appears in both PlantDoc and Kaggle, slightly changed | These two sources must stay in the same group |
| The authors of 10361 (groundnut) also made the Mendeley chilli set | Same people, perhaps the same camera and farms. Keep them in the same group |
| **Every source was split across training, tuning and test** | The test photos come from the same phones, days and farms as the training photos |
| Example: all four SAR-CLD days appear in training, tuning and test | "Unseen photo" does not mean "unseen place" |
| Wheat th422bg4yd: 7,063 near-copy pairs between training and test | All show one blade on black, so we cannot tell copies from look-alikes |
| Groundnut: 1 near-copy pair between training and test, 2 between training and tuning. Cotton: none | Small |
| 10 more pairs between other sources, 9 of them with the wheat blades on black. We did not look at each | Probably chance: dark pictures have similar fingerprints |

A near copy is a pair whose fingerprints differ by 5 of 64 bits or fewer. **This does not find two different photos of the same leaf or plant.** No source records plants or farms, so we cannot check that.

> **The project had planned better.** The [crop check protocol](../../ai-audit/41_CROP_LEAF_EVALUATION_PROTOCOL.md) of 21 December asked to keep at least one whole source of other crops for testing only. The preparation script split every source instead. The same page noted that cotton and groundnut have only two sources each.

## Why this matters for the failure

| | In training | Result in the [guard trial](../crop-check-guard-trial/05_FINAL_CROP_CHECK_GUARD_TRIAL_REPORT.md) |
| --- | --- | --- |
| Photos with a white background | 635 cotton, 156 other crops, **0 groundnut** | Kenyan groundnut on white: 21 of 81 seen as cotton. On other backgrounds: 50 of 535 |
| Picked groundnut leaflets on a plain sheet | Almost none | 616 of 616 rejected |
| Cotton leaf small in a field photo | Rare in the samples we viewed | 94 of 123 rejected |
| Photo changes during training | Only mirror images and turns up to 10 degrees | No practice with other light, distance or background |

This fits the idea that the check learned photo styles. **It is still not proof.** The Kenyan photos on white also show other diseases than the rest, and that could matter too.

**Half of the "other crop" test was too easy.** 927 of its 1,801 photos are wheat blades on pure black. Read earlier results without them: 869 of 874 rejected.

## How much independent evidence is there?

Photos from one source behave alike. In the guard trial, the acceptance rates of the three sources were 99.7%, 100% and 24% for cotton, and 98%, 99% and 0% for groundnut. A standard formula for grouped data then says:

| Crop | Photos | How alike photos of one source are (0 to 1) | Worth about |
| --- | ---: | ---: | ---: |
| Cotton | 609 | 0.80 | 4 independent photos |
| Groundnut | 1,331 | 0.98 | 3 independent photos |

The estimate is rough, because it uses only three sources. The message is clear, though: **for the question "does it work in a new place?", the number of sources counts, not the number of photos.**

## Missing evidence

| Missing | Status |
| --- | --- |
| Any photo from Gujarat | None exists |
| Farm, field or plant codes for any source | None |
| Several phones for one crop in one place | None |
| Real non-plant photos | Lost. None of people or animals ever existed |
| Real blurry, dark or overexposed photos, marked as such | None |
| Cotton from India with a clear origin | None |
| Growth stage or variety | None recorded |
| Expert-checked labels | None |

## Privacy and rights

- 2,127 cotton and 714 tomato photos, and a few others, still store the position where they were taken. They were published that way. This page gives no positions, and nobody should copy them into reports.
- All sources stay **research only and quarantined** for commercial use. See the [inventory](../../agricultural-intelligence/commercial-readiness/01_COMMERCIAL_DATASET_INVENTORY.md).

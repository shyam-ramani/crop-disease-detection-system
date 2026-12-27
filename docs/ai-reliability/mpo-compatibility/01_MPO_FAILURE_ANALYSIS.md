# 01. Why camera photos were refused

For the AI team and Member 2. 26 December 2026. Status: **reproduced on real photos**.

> **The photos were fine, and the software could read them.** The AI service refused them because "MPO" was missing from its list of allowed formats.

## What MPO is

An MPO file is a normal JPEG photo with more pictures behind it, often small previews. Cameras usually save it as `.jpg`. Ordinary image viewers show only the first picture.

## Reproduction, before the change

| Fact | Result |
| --- | --- |
| Photos | 125 real MPO files, already on this computer and not in Git |
| Source | 124 cotton photos from one camera model, Nikon D3300 (Mendeley `6hm6pc3y43`, through a copy), and 1 internet photo of a potato leaf (PlantDoc) |
| File extension | `.jpg` |
| Real format and type | MPO, `image/mpo` |
| Size of the 124 | 118 with 6000 × 4000 pixels, 6 with 4496 × 3000 |
| Pictures inside the 124 | 3: the photo, then previews of 640 × 424 and 1620 × 1080 |
| File size of the 124 | 5.5 to 24.1 MB |
| Answer | **`415`, `UNSUPPORTED_FORMAT`** for all 125 |

## Where it failed

| Question | Answer |
| --- | --- |
| Which library reads photos? | Pillow 13.0.0, in the service and in the ML environment |
| Does it know MPO? | Yes. It reports `MPO` instead of `JPEG` when the file lists more than one picture |
| Is `.jpg` trusted? | No. The service ignores the name and the declared type, and looks at the content |
| Are the other pictures needed? | No. They are previews of the same photo |
| Is camera rotation applied? | Yes, for every format |
| Where was it refused? | In [image_validation.py](../../../ai-service/app/utils/image_validation.py), at the format check: after reading the file header, before decoding the pixels |
| Did a model run? | No. V1 and V2 share this check, so both refused |

## Correction to the trial report

The [trial report](../v2-staging-trial/05_WRONG_PHOTO_AND_OOD_TRIAL.md) said that "some cameras and phones" save photos this way. **Our photos prove it for one camera model only.** We have no MPO photo from a phone.

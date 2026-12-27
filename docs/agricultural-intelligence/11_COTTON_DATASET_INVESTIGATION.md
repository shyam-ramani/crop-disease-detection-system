# 11. Cotton dataset investigation: Mendeley 6b2wxbs9cv

**Decision: do not train with it now.** It looks large, but it has only about 40 original photos per disease. Its test photos overlap its training photos, and its origin is not stated.

We read the dataset's public file list on 26 December 2026. No image was downloaded, so image quality and label accuracy are **not checked**.

| | |
| --- | --- |
| Page | [A Dataset of Cotton Leaf Images for Disease Detection and Classification](https://data.mendeley.com/datasets/6b2wxbs9cv/2), version 2, 5 April 2024 |
| Author | Azeem Ayaz |
| Availability | Open, 1.19 GB, 7,779 files. The page needs a normal browser |
| Licence | CC BY 4.0: commercial use allowed with credit |
| Labels | Aphids, army worm, bacterial blight, boll rot, green boll, healthy, powdery mildew, target spot |
| Who labelled it | Not stated |
| Where, and with which camera | Not stated. An earlier version of document 04 said Pakistan; the page does not confirm that |

## Why it is smaller than it looks

| Check | Result |
| --- | --- |
| Files | 7,779 |
| Different files, by fingerprint (hash) | 5,856. The other 1,923 are exact copies |
| Training photos per class | About 800 to 960 |
| Of those, originals judging by file name | **About 38 to 48.** The rest are flipped, cropped or brightened copies |
| Test photos per class | 38 to 61, 357 in total |

Exact copies of test photos inside the training folder:

| Class | Test photos also in training |
| --- | ---: |
| Bacterial blight | 38 of 40 |
| Army worm | 38 of 40 |
| Powdery mildew | 37 of 38 |
| Target spot | 36 of 41 |
| Aphids | 33 of 39 |
| Healthy | 25 of 39 |
| Green boll | 6 |
| Boll rot | 2 |

A high score on the supplied test folder would therefore mean little. Altered copies may add more overlap, which only a check of the images can show.

## Use for India

- Target spot, boll rot and bacterial blight matter in India. Our models do not know target spot or boll rot.
- About 40 originals is below our minimum of 100 per class.
- The origin is unknown. **Results on these photos would say nothing about accuracy in Gujarat.**

## If a team member wants to examine it

1. Open the dataset page in a browser and choose **Download All**.
2. Save the zip in `ml/datasets/raw/cotton/mendeley_6b2wxbs9cv/`. Run `git status` and confirm that the files are not listed. Do not commit them.
3. Ignore the supplied training and test folders. Keep only files with plain names, without words such as `flipped`, `aug`, `brightness`, `crop` or `vertical`.
4. Remove exact copies, including the 800 loose files directly under "Training Data".
5. Group near-identical photos and keep each group on one side of any split.
6. Ask an expert to check a sample of the labels.
7. Write to the author to ask where the photos were taken and who labelled them.

The originals could later add variety to a set built mainly from Gujarat photos. They cannot replace it.

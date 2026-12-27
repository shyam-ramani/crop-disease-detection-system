# 05. Dataset quality and split protocol

The steps every new photo set goes through before training. They are implemented in `ml/experiments/e7_missing_diseases/prepare_e7.py`, which never changes the original files.

## Steps

1. **Record** the source, licence, place and each file's SHA-256 hash.
2. **Exclude** files that do not open or are smaller than 224 pixels on a side.
3. **Remove copies.** Keep one of several identical files. If identical files have different labels, exclude them all.
4. **Group photos of the same leaf.** Photos join a group when their image features have a similarity of 0.92 or more, or their fingerprints differ by 5 bits or fewer. We chose 0.92 by looking at pairs from the Kenyan set.
5. **Exclude near-copies with different labels** (similarity 0.96 or more).
6. **Split whole groups.** 20% are held out for one final test. The rest form 4 folds for choosing a model.
7. **Check that each class has enough photos.** Otherwise it is `BLOCKED_INSUFFICIENT_DATA`.

If farm or plant codes exist, group by them instead of by similarity. That is much safer.

## Minimum sizes

| Rule | New disease | Class included for comparison |
| --- | ---: | ---: |
| Usable photos | 100 | 60 |
| Separate leaf groups | 60 | No minimum |
| Held-out photos | 15 | 15 |

These are project choices, not published standards. We fixed them before training, but after seeing the raw file counts.

## Results

| | Groundnut, Kenya | Cotton, AgML mirror |
| --- | ---: | ---: |
| Files | 630 | 132 |
| Identical copies removed | 10 | 7 |
| Label conflicts excluded | 4 | 2 |
| Usable | 616 | 123 |
| Unreadable or too small | 0 | 0 |

| Class | Usable | Groups | Held out | Decision |
| --- | ---: | ---: | ---: | --- |
| Groundnut web blotch (new) | 116 | 113 | 23 | Trainable experiment |
| Groundnut early leaf spot | 116 | 113 | 24 | Trainable experiment |
| Groundnut healthy | 165 | 97 | 33 | Trainable experiment |
| Groundnut late leaf spot | 88 | 74 | 17 | Trainable experiment |
| Groundnut rust | 90 | 76 | 18 | Trainable experiment |
| Groundnut rosette | 41 | 31 | 8 | Blocked |
| Cotton Cercospora (new) | 40 | 40 | 8 | Blocked |
| Cotton grey mildew (new) | 25 | 23 | 5 | Blocked |
| Cotton Alternaria, blight, healthy | 18, 22, 18 | 18, 22, 18 | 4 each | Blocked |

## Quality problems the steps cannot fix

- **Backgrounds give the answer away.** In the Kenyan set, some background colours appear with only one or two diseases. A model shown only the background reached a macro F1 of 0.64, against 0.09 for always guessing the most common class.
- Nobody documented who labelled the Kenyan photos or how. Some "rosette" photos look more like leaf variegation.
- Most cotton disease photos were taken on a single day.

## Rules for the future

- Use the held-out photos once, after the model is chosen.
- Augment training photos only, after splitting. Do not accept a set that was already augmented unless the originals can be identified.
- Do not use generated images as disease photos.
- Always test on photos from a different place.
- The current V1 and V2 splits do not follow step 4 (see document 01). Use it if they are ever retrained.

To repeat: `ml/.venv/Scripts/python.exe -m ml.experiments.e7_missing_diseases.prepare_e7` from the repository root.

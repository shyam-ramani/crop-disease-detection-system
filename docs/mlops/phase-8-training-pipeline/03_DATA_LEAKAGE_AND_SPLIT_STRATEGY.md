# Phase 8 — Leakage and how photos are divided

For: the AI team and reviewers of a model. Date: 26 December 2026.

**Key point: related photos always go to the same part, and a test set is fixed once. No present dataset records farms. So no present result
says how a model works on a new farm.**

## What leakage means here

If photos of one leaf are in training and in the test, the model can recognise the leaf instead of the disease. The result looks too good.

## How groups are made

Photos form one group if at least one of these is true:

| Link | Source |
| --- | --- |
| Same farm, field, plant, session or original photo | Codes in the CSV list |
| Exact copy | Checksum. Only one copy is used at all |
| Near copy | Picture fingerprint, at most 5 of 64 bits differ. Every pair is compared |
| Same leaf photographed again | Optional (`visual_similarity`): ImageNet features, similarity 0.92 or more |

The same farm code in two sources counts as two farms.

**We recommend `visual_similarity: 0.92` for datasets without farm codes.** The example plan uses it. The value comes from experiment E7, where
pairs were looked at. It is not a published standard. It finds many more links:

| | Cotton | Groundnut |
| --- | --- | --- |
| Near copies found by fingerprint | 61 pairs | 290 pairs |
| More pairs found by similarity | 1,288 | 1,408 |
| Groups without / with similarity | 3,195 / 2,647 | 4,474 / 3,944 |
| Largest group with similarity | 114 photos | 322 photos |

A large group can come from a chain: A looks like B, B looks like C. That is safe, because the whole group stays together.

## How the parts are filled

1. Shares: 70 % training, 15 % tuning, 15 % test. This repeats earlier project work; it is an engineering default.
2. Each class is filled alone, with whole groups, large groups first.
3. The order depends only on the seed (42) and the photo checksums. The same data and settings always give the same result.
4. If a class cannot fill all three parts, the program stops.
5. At the end the program checks that no group, photo, farm, field, plant or session is in two parts. If one is, it stops.

## Frozen test set

| Rule | How it is kept |
| --- | --- |
| A frozen split is never replaced | Other settings with the same name are refused. A new split needs a new name |
| A changed list is noticed | Its checksum is compared at each use |
| Training never gets test photos | Training receives only two lists. It stops if a test photo is in them |
| The temperature never sees test photos | It gets only the tuning results |
| Every use of the test set is written down | File `test_use.jsonl`, with run and purpose |

**If many runs use one test set, it slowly loses its value**, because people choose the best result. The report of each run shows which runs
have already used it. The program does not forbid it.

## Older test sets

`import_existing` keeps an older split as it is. We used it for the V2 split of both crops, and no photo changed its part. The program reports
related photos in different parts, but does not move them.

## What may be said

| Situation | Allowed statement |
| --- | --- |
| Every photo has a farm code | "Tested on farms that were not used for training" |
| At least one photo has no farm code | "Tested on photos that were not used for training". **Nothing about new farms.** The record says `potentially_leakage_prone: true` |

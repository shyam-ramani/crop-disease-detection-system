# Checking a dataset

For people who prepare or review datasets. Code: `ml/cloud/checks.py`.

`validate` reads every photo once and saves a numbered report, a table with all photos, and a quarantine list. It never deletes, moves or renames a photo, and it never changes a label.

## Results

| Result | Meaning |
|---|---|
| `VALIDATED` | training is possible |
| `REQUIRES_REVIEW` | a data reviewer must accept each open point by name |
| `REJECTED` | an error; nobody can accept it by hand. Fix the data and register a new version |

A connection problem gives no result at all. Run the check again.

## Checks

| Check | Result |
|---|---|
| damaged, empty, missing, wrong size, too many pixels, wrong format | quarantine, review |
| photo differs from its checksum | error |
| label that the dataset does not declare; crop and label do not fit | error |
| class that the service does not know | review |
| same photo twice, same label and part | the second one goes to quarantine |
| same photo with two labels | all of them go to quarantine, review |
| same photo in two parts | error |
| look-alike photos in two parts | the training photo goes to quarantine, review |
| same group (field, plant, series) in two parts | error |
| same collection in training and in the test for new collections | error |
| same collection in training and tuning | warning |
| artificially changed photo in tuning or test | error |
| **photo from the locked X3 tests, or one that waits for a decision** | **error** |
| photo that looks like a locked test photo | quarantine, review |
| class without training photos | review. After it, only a dataset with a locked plan may go on without these photos |
| fewer than 20 training photos in a class | warning |
| unknown, missing or contradicting licence; unknown origin | review |

The locked list comes from `ml/experiments/v3_shared_x3`. Its checksum is compared before each use.

## What a review means

A review accepts open points for research training only. The licence status stays as it is, and commercial use stays `NOT_APPROVED`. The person who submitted the data cannot review it.

Several sources in the X3 list state one licence on the dataset page and a stricter one in the article. They will always need a review.

## For the locked X3 list

The plan names an exact photo list. If only one of its photos lands in quarantine, X3 cannot be trained with it. The project lead must then decide again. The pipeline does not leave photos out by itself.

## Known limits

- No program can say whether a disease label is right. Only an expert can.
- Look-alikes are found by a picture fingerprint. Two photos of the same leaf from different sides are not found.
- The three X3 lists passed a trial check on 28 December 2026: all 5,284 photos usable, two licence conflicts open. It ran in a throwaway storage and must be repeated in the real one. See [X3_TRAINING_GOVERNANCE.md](X3_TRAINING_GOVERNANCE.md).

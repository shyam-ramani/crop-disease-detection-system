# Advanced AI: test photos taken by the team

For: team members with a phone. Date: 27 December 2026.

**About 100 photos to see quickly if something goes badly wrong. They prove nothing: if 0 of 20 photos fail, up to about 14% could still fail in use. They
are never used for training. No photo has been taken yet.**

## 1. What we need

| Code | Photos | Please vary |
| --- | ---: | --- |
| `dog` | 20 | At least 5 dogs, near and far |
| `vehicle` | 20 | Cars, tractors, motorbikes. **No number plates** |
| `building` | 20 | Outside only. No house number, no people at windows |
| `soil` | 20 | Dry, wet, with stones, with a few dead leaves |
| `object` | 20 | Tools, bags, cups, shoes. No papers, no screens |
| `leaf` | 1 cotton or groundnut leaf, at least 5 days in 2 weeks | Mark the stem with a thread. Same leaf, same side, similar time of day |

No people, not even hands or reflections. No photos from the internet, of screens or made by AI.

## 2. How to take them

1. **Turn off location in the camera app.**
2. Take normal photos: no filter, no zoom, no editing.
3. Use at least two phones. Not more than 2 photos of the same thing.
4. Leaf: one whole leaf in the middle, sharp, in daylight. On each day 2 photos.
5. Send the original file by cable. Messenger apps change photos.

## 3. Permission

| Situation | Rule |
| --- | --- |
| Your own dog, car or object | Fine |
| Somebody else's | Ask first and note it |
| Leaf on a farm | Only with the written consent of the farmer ([form](../agricultural-intelligence/field-collection/FARMER_CONSENT_FORM.md)). A plant in your own garden is easier |
| Person, face, number plate or address in the photo | Delete it at once |

## 4. Names and list

`TEAM_<code>_<date>_<phone>_<number>.jpg`, for example `TEAM_dog_20270105_P1_003.jpg`. Leaf: `TEAM_leaf_L01_20270105_P1_001.jpg`.

One row for each photo in `team_photos.csv`:

| Column | Example |
| --- | --- |
| `file`, `sha256` | Name, checksum |
| `category` | `dog` |
| `taken_at` | `2027-01-05T09:30+05:30` |
| `phone` | `P1` (a code; the model of the phone in a separate list) |
| `taken_by` | `T1` (a code, no name) |
| `permission` | `own`, `asked` or a consent number |
| `real_or_synthetic` | Always `real` |
| `subject` | `dog_03`, so that photos of the same dog stay together |
| `crop`, `crop_checked_by`, `leaf_id`, `day` | Only for the leaf |
| `use` | Always `smoke_test_only` |

## 5. Storage and checks

| Step | Rule |
| --- | --- |
| Folder | Private and outside Git. The project is public |
| Camera data | Copy the time into the list. Then remove all camera data and calculate `sha256` |
| Copies | The same `sha256`: keep one. Very similar photos: keep both, with the same `subject` |
| Training | Never. Put the list of checksums on the block list of the training pipeline |
| Changed copies, for example darker | A separate folder, `real_or_synthetic` is `synthetic` |

## 6. What we do with the result

We write down how often V1 names a disease, and what the crop signal says. We report counts such as "3 of 20", never "accuracy". Limits are not changed because
of these photos.

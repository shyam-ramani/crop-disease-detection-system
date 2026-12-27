# Phase 8 — Registering and checking a dataset

For: the AI team and the person who keeps the data. Date: 26 December 2026.

**Key point: a new dataset needs one description file and no new code. The program can reject a dataset or ask for a person. It never
decides that an unknown licence is fine.**

## How to register a dataset

1. Copy an example from [`ml/pipeline/templates/datasets/`](../../../ml/pipeline/templates/datasets/cotton-research.json) and fill it in.
   `submitted_by` must be a person.
2. Run these commands from the project folder:

```text
ml/.venv/Scripts/python -m ml.pipeline register my-dataset.json
ml/.venv/Scripts/python -m ml.pipeline validate my-dataset 1
```

The photos stay where they are. The program saves a list with the checksum of every file. **Changed data needs a new version number.**

A source is a folder with one subfolder for each class, or a folder with a CSV list. The list needs the columns `path` and `label`. It may
also have `farm_id`, `field_id`, `plant_id`, `session_id`, `original_image_group`, `device` and `background`. **Fill in the farm, field and
plant codes whenever you can.** Without them, nobody can show how a model works on a new farm. Use codes, never names of people.

## What is saved

| Item | Content |
| --- | --- |
| Identity | Dataset ID, version, name, crop, person, time |
| Each source | Folder, title, authors, web page, place, collection facts, artificial or real |
| Licence | Every statement that was found, and one status |
| Files | Path, label, size, checksum, group codes |
| Fixed value | `commercial_use: NOT_APPROVED`. The program cannot change it |

Unknown facts are saved as `unknown`.

## Statuses

`REGISTERED` → `VALIDATING` → `VALIDATED`, `REQUIRES_REVIEW` or `REJECTED`.

| Result | When | What happens next |
| --- | --- | --- |
| `REJECTED` | A serious error, for example a link to another folder or a class of the other crop | The dataset cannot be used. No person can overrule this. Correct it and register a new version |
| `REQUIRES_REVIEW` | A point that only a person can judge | Training is blocked until a named data reviewer accepts each point by name and gives a reason |
| `VALIDATED` | No open point | Training for research is possible |

A review accepts **research training only**. The licence status stays as it was.

## Checks

| Group | Error | A person must decide | Warning |
| --- | --- | --- | --- |
| Files | Path outside the folder, link, changed file | Broken, empty, missing or too large file | Other file types, empty or nested folder, wrong extension |
| Classes | Class of the other crop | New class, missing class, no label | Other spelling, several names for one class, few photos |
| Copies | — | Same photo with two labels | Exact copy, near copy |
| Photo quality | — | — | Possible blur, very small, one colour, unusual shape, not RGB, turned by the camera |
| Origin | Artificial and real photos mixed without permission | Licence unknown, in conflict or restricted; origin unknown | Licence stated but not reviewed; unknown facts |

- **The class list comes from the live model list.** A new class is not added. A person must approve a change of the class mapping first.
- Broken photos and photos with two labels are not used. Of exact copies, one is used.
- **Quality points never remove a photo.** They are rules of thumb.
- Three things are not checked: photos without a leaf, correct disease names, and people in photos. No reliable automatic method exists here.

## Licence statuses

| Status | Meaning |
| --- | --- |
| `LICENSE_STATUS_UNKNOWN` | No statement, or an empty one |
| `LICENSE_CONFLICT` | Two statements differ |
| `LICENSE_RESTRICTED` | Research only, non-commercial or no changes allowed |
| `LICENSE_REQUIRES_REVIEW` | Any other licence |
| `LICENSE_STATED_NOT_REVIEWED` | CC0 1.0 or CC BY 4.0 is stated. No lawyer has checked it |
| `LICENSE_PROJECT_GENERATED` | Artificial pictures made by the project for tests |

This is a record, not legal advice.

## Untrusted files

Files are only read. Nothing is unpacked or run. Archives are listed as "other file type". Links are never followed. Pillow may use only its JPEG, PNG,
WebP, BMP and TIFF readers.

| Limit | Default | Kind of value |
| --- | --- | --- |
| Files in a dataset | 100,000 | Engineering default |
| Size of one file | 50 MB | Engineering default |
| Pixels in one photo | 60 million | Engineering default |
| Folder depth | 8 | Engineering default |
| Parallel processes | 4 | Engineering default |
| Near copy | 5 of 64 bits | Used in earlier project audits; not proven to be best |
| Blur | 35 | Used in earlier project audits; weak for small or bright photos |
| Few photos in a class | 20 | Engineering default |

These limits belong to training data. The 5 MB upload limit of the app is not affected.

## Test with the real research photos

We registered and checked the V1/V2 research photos in a temporary folder. We only read them.

| | Cotton | Groundnut |
| --- | --- | --- |
| Files | 3,510 | 4,778 |
| Readable | 3,510 | 4,778 |
| Usable | 3,251 | 4,753 |
| Exact copies left out | 199 | 25 |
| Files with two labels left out | 60 (30 photos) | 0 |
| Result | `REQUIRES_REVIEW` | `REQUIRES_REVIEW` |
| Open points | Licence conflict (Ripon); photos with two labels | Licence conflict (Sasmal) |
| Time | 25 seconds | 3 minutes |

The usable numbers match the V2 lists exactly. **Both datasets now wait for a person.** We did not accept the points ourselves.

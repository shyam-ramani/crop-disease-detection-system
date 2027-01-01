# 02. Real photos without plants: ready to test, but no photos

For the project lead and whoever collects the photos. 26 December 2026.

> **We cannot say how V1 answers a photo of soil, a tool, an animal or a person.** The project has no usable real photo of this kind. The test tool and the photo list are ready.

## What we have

| Source | Photos | Usable for this test? |
| --- | ---: | --- |
| [Old non-plant list](../../../ml/experiments/e5b2/data/non_plant_manifest.csv) | 651 listed, **0 on disk** | No. Also not found in the user folder or on drive D |
| Wooden post inside the groundnut dataset | 1 | No. V1 was trained on it |
| Software-made pictures | Many | No. They are not real photos |

### The old set would not be enough, even if restored

| Problem | Detail |
| --- | --- |
| Not purely non-plant | By file name, 35 of 121 "other objects" and 19 of 135 "environment" photos seem to show flowers, leaves, trees or farms. The [old plan](../../ai-audit/44_NON_PLANT_DATASET_COLLECTION_PLAN.md) allowed flowers and fruits |
| Few independent sources | All 180 photos from SoilClass come from one phone in 36 minutes. The other 471 are from Wikimedia (293 author groups) |
| Little soil for testing | 212 soil photos, but only 4 in the tuning part and 6 in the test part |
| Known to V2 | V2's crop check was trained and tuned on this set. V1 never saw it |
| Missing kinds | People and animals were never collected as their own groups |

Getting the files back means a download, which needs approval. The list holds a fingerprint of each file, so restored files can be checked. The licences are CC BY 4.0 (373) and CC0 (278).

### One real example

`IMG_4293.JPG` shows a wooden post. The publisher labelled it early leaf spot.

| Asked as | Answer | Confidence |
| --- | --- | ---: |
| Groundnut, V1 | Early leaf spot, **accepted** | 0.9998 |
| Cotton, V1 | Leaf reddening, **accepted** | 0.87 |
| Groundnut, V2 (off) | Seen as a groundnut leaf, early leaf spot, **accepted** | 0.91 |

The groundnut answer of V1 only repeats what it was taught. One photo proves nothing about how often this happens. It does show a wrong label in the training data.

## Photos to collect

**These numbers are a planning proposal, not a proven requirement.** They continue the [crop check plan](../generalizable-crop-check/05_ACCEPTANCE_LIMITS_AND_SAMPLE_SIZE.md).

| Category | Photos | Places | Examples |
| --- | ---: | ---: | --- |
| Soil or empty field | 100 | 10 | Dry, wet, black, sandy, ploughed |
| Equipment and tools | 100 | 10 | Sprayer, pump, sacks, bottles without a readable name |
| Buildings, vehicles, objects | 100 | 10 | Wall, tractor, post, floor, table |
| Animals | 100 | 10 | Cattle, goats, dogs, birds |
| People | 100 | 10 | Adult volunteers: hands, clothes, no faces |
| Dry plant parts | 100 | 10 | Straw, stalks, harvested pods |
| **Real photos** | **600** | **60** | |
| Screenshots, reported apart | 50 | – | App screens, chats |
| Drawings and prints, reported apart | 50 | – | Posters, book pages |

**Why this size?** Photos of one place look alike, so 100 photos from 10 places are worth less than 100 independent ones.

| | If photos of one place are a little alike (0.02) | If more alike (0.1) |
| --- | --- | --- |
| Worth, 600 photos | 508 independent photos | 316 |
| Range around a result of 50%, 600 photos | 46–54% | 44–56% |
| Range around a result of 50%, one category | 38–61% | 35–63% |
| No error in one category: true rate can still be | up to 4.2% | up to 6.7% |

One category can therefore show only a large problem. The likeness is a guess until the first photos are measured.

### Rules

| Topic | Rule |
| --- | --- |
| Sources | At least 60 places, 10 for each category. No place in two parts |
| Places | Fields, yards, roads, homes and markets in at least 3 districts |
| Devices | At least 10 phone models, new to the project |
| Light and background | Sun, cloud, shade, evening; near and far; plain and busy |
| Not allowed as "non-plant" | A living plant as the subject. A plant far behind is allowed if it is recorded |
| Labels | Two people confirm independently what the photo shows |
| Copies | Exact copies, near copies and photos known to V1 or V2 are refused |
| Parts | Development first. The locked part stays closed until a model is frozen |
| Permission | The photographer's written permission. Also from the owner of private animals, buildings or equipment |
| People | Adults only, with written consent. No faces, number plates, documents or house numbers |
| Position | Camera position off. Record a place code and the district only |
| Storage | Private encrypted folder outside Git, with an access list and a tested backup |
| Keeping | As the consent form says. The period needs a lawyer's answer. Delete a photo when its permission is withdrawn |

There is no consent form yet for volunteers or for owners. Both are listed under [approvals](../generalizable-crop-check/07_APPROVALS_AND_COLLECTION_DEPENDENCIES.md).

## How to run the test

`template` writes an empty table with all columns. Then:

```
ml\.venv\Scripts\python.exe         ml\evaluation\evaluate_photo_set.py template --manifest D:\photos\manifest.csv
ml\.venv\Scripts\python.exe         ml\evaluation\evaluate_photo_set.py check    --manifest D:\photos\manifest.csv
ai-service\venv\Scripts\python.exe  ml\evaluation\evaluate_photo_set.py score    --manifest D:\photos\manifest.csv
ml\.venv\Scripts\python.exe         ml\evaluation\evaluate_photo_set.py report   --manifest D:\photos\manifest.csv --run <run folder>
```

List each photo twice, once for each crop, because V1 gives different answers.

| Column | Meaning |
| --- | --- |
| `photo_id`, `path` | Code and file |
| `kind`, `category`, `asked_crop` | What it shows, and which crop the user would choose |
| `origin` | `real`, `software_made`, or `drawing_or_screenshot`. Always reported apart |
| `source_id`, `place_id`, `device`, `taken_by`, `taken_on` | Codes only, no names |
| `permission`, `part` | Allowed use; `development` or `locked` |
| `label_by_1`, `label_by_2`, `shows_a_plant` | Two different reviewers |
| `judged_quality`, `problem`, `true_label` | For the [poor photo test](03_POOR_QUALITY_PHOTO_VALIDATION.md) |

**The report shows** how often a disease or "healthy" was named, for each category, source and crop, with intervals that respect places. Below 10 places it says that no conclusion is allowed. It never says how often farmers send such photos.

**Was the tool tested?** Yes. On 48 real photos of other crops it gave the same 48 answers as our stored run. `check` refused all 48 because the project already knows them.

## Status

| | |
| --- | --- |
| Inspected | Old list, disk, existing test tools, privacy and approval documents |
| Missing | Every real non-plant photo |
| Why blocked | Downloading and collecting are not allowed without approval |
| Needed | Project lead: old set, new photos, or both. Institution: forms for volunteers and owners |
| **Next action** | Project lead decides. We advise new photos, and the old set only as an extra test after its plant photos are removed |

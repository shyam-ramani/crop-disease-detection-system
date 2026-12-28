# Advanced AI: model cards and data

For: Member 1, the project lead and reviewers. Date: 27 December 2026.

**No model was trained. The new module uses three existing models and one simple score. None of them is approved for farmers in this role.**

## 1. Cards

| | V1 | Second opinion | Crop signal |
| --- | --- | --- | --- |
| Network | EfficientNet-B0 | ResNet18 | MobileNetV3-Small |
| Role here | Names the class | Can hold V1 back | Can hold V1 back |
| Classes | 10 cotton, 8 groundnut | The same | Cotton, groundnut, other crop, no plant |
| Origin | Default model | V1's comparison model from the same training | V2's crop check |
| File check | Model registry | `image_analysis/models.json` | V2's configuration |
| Limit | 0.70, unchanged | 0.70, taken over from V1. Its confidence was never calibrated | Unchanged |
| Known weakness | New places, wrong photos | Often makes the same mistakes as V1 | Rejects most real photos from new places |
| Approved for farmers | V1 only as before, with its open blockers | **No** | **No** |

**The unknown-photo score** is the "energy" of V1's answer: low if no class fits well. Limits: 5.01 for cotton and 4.47 for groundnut. 95 of 100 of V1's
tuning photos stay above them. Status `NOT_APPROVED`.

**The heat map** (Grad-CAM) is a calculation with V1. It has no weights of its own.

## 2. Photos used for the measurements

| Photos | Source | Use | Limit |
| --- | --- | --- | --- |
| V1's tuning and training photos | SAR-CLD, Ripon, Mendeley 10361 and 1720 | Limits and comparison of scores | Licence questions are open |
| V1's test photos | The same | "Same sources" | Same phones and places as the training |
| Cotton from another source | 6hm6pc3y43 | "New source" | 123 photos, mostly one camera |
| Groundnut from Kenya | Zenodo 17053222 | "New source" | 616 photos of picked leaves on a plain background |
| Other crops | Chilli, tomato, wheat and others | "Other crops" | Used before |

- Nothing was downloaded, and no photo is copied into the project.
- **Every new source was already used in earlier reports.** So no result here is an independent proof.
- The labels are those of the publishers. No expert has checked them.
- Details of the sources: [source audit](../ai-reliability/generalizable-crop-check/01_EXISTING_DATA_AND_SOURCE_AUDIT.md).

## 3. Missing data

| Needed for | What is missing |
| --- | --- |
| Photo type | Real photos of soil, animals, vehicles, buildings, objects and people |
| Crop check | Both crops from many farms and phones. See the [plan](../ai-reliability/generalizable-crop-check/08_FINAL_GENERALISED_CROP_CHECK_PLAN.md) |
| Several diseases | Photos where an expert looked for every disease, with some leaves that have two |
| Place of a symptom | Boxes or outlines, drawn by an expert |
| Change over time | The same leaves on several days |
| Unknown disease | Expert-confirmed photos of diseases that V1 does not know, from India |
| Photo quality | Real poor photos, judged by people |

The present labels were checked by a test: no photo has two diseases, so several diseases can neither be learned nor measured.

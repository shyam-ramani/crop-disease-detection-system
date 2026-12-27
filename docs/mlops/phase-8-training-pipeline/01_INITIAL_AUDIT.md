# Phase 8 — Initial audit

For: the project team. Date: 26 December 2026. Written before any Phase 8 code.

**Key finding: the parts for a good training pipeline exist, but they are separate scripts that nobody can run as one safe process. The V1
training script writes straight over the V1 weights. V1 and V2 also cannot be compared on their test sets: 71 % of the V2 cotton test photos
were used to train V1.**

## 1. State at the start

| Item | Value |
| --- | --- |
| Branch and commit | `phase-2-field-validation`, `c7e66c8` |
| Working tree | 0 staged, 20 modified, 308 untracked files, 0 stashes. All of it is earlier work and stays |
| Safety record | Fingerprints of 878 files |
| Tests | AI service 842 passed, 2 skipped. ML 300 passed |

## 2. Datasets (points 1 to 7)

We opened all 8,034 original photos used for V1 and V2. All are readable, and all match their recorded checksum.

| | Cotton SAR-CLD-2024 | Cotton Ripon | Groundnut 22p2vcbxfk | Groundnut Sasmal |
| --- | --- | --- | --- | --- |
| Photos used (V1) | 2,132 | 1,149 | 3,058 | 1,695 |
| Photos used (V2) | 2,127 | 1,124 | 3,058 | 1,695 |
| Size in pixels | 800 × 800 | 700 × 700 | 1200 × 800 | 4624 × 3472 |
| File format | JPEG | JPEG, but named `.png` | JPEG | JPEG |
| Origin (source says) | Bangladesh | Bangladesh | Karnataka, India | West Bengal, India |
| Licence on the dataset page | CC BY 4.0 | CC BY 4.0 | CC BY 4.0 | CC BY 4.0 |
| Licence of the article | CC BY 4.0 | **CC BY-NC 4.0** | CC BY 4.0 | **CC BY-NC-ND 4.0** |
| Approved for commercial use | **No** | **No** | **No** | **No** |

Two more research datasets are on disk and were used only in experiment E7: groundnut photos from Kenya (630 files) and a cotton set
(`6hm6pc3y43`). The folders also hold chilli, tomato, wheat and PlantDoc photos for the crop check. **No dataset comes from Gujarat fields.**
Licences are explained in the [commercial dataset inventory](../../agricultural-intelligence/commercial-readiness/01_COMMERCIAL_DATASET_INVENTORY.md).

**Structure.** `ml/datasets/raw/` holds the originals, one folder for each class. `ml/datasets/processed/` holds the V1 copies (224 × 224).
Lists: `ml/datasets/processed/<crop>/metadata.csv` (V1) and `ml/experiments/e1/data/<crop>/metadata.csv` (V2).

**Class distribution, V2 list (training / tuning / test):**

| Cotton | Photos | Groundnut | Photos |
| --- | --- | --- | --- |
| Alternaria leaf spot | 111 / 24 / 23 | Alternaria leaf spot | 314 / 67 / 67 |
| Bacterial blight | 305 / 65 / 65 | Early leaf spot | 620 / 133 / 132 |
| Curl virus | 298 / 64 / 64 | Healthy | 1,070 / 229 / 230 |
| Fusarium wilt | 220 / 49 / 47 | Late leaf spot | 482 / 103 / 104 |
| Healthy | 298 / 64 / 64 | Leaf spot, early and late together | 302 / 65 / 65 |
| Herbicide damage | 196 / 42 / 42 | Nutrition deficiency | 230 / 49 / 50 |
| Leafhopper (jassids) | 158 / 34 / 33 | Rosette virus | **66 / 14 / 15** |
| Leaf reddening | 404 / 87 / 87 | Rust | 242 / 52 / 52 |
| Leaf variegation | **81 / 17 / 18** | | |
| Verticillium wilt | 204 / 44 / 43 | | |
| **Total** | **2,275 / 490 / 486** | **Total** | **3,326 / 712 / 715** |

Alternaria, Fusarium and Verticillium in cotton come only from the Ripon source. Five other cotton classes come only from SAR-CLD. A model can
learn the source instead of the disease. The same is true for some groundnut classes.

## 3. Data checks that exist (points 8 to 12)

| Check | Where | Finding |
| --- | --- | --- |
| Exact copies | `ml/datasets/audit/duplicates.py` | Works |
| Near copies | Same file: 64-bit picture fingerprint, distance 5 | Works, but skips very large groups |
| Broken files | `ml/datasets/audit/image_analyzer.py` | Works. Also blur, small size, wrong extension |
| Photos with two different labels | `ml/experiments/e1/prepare_e1.py` | V2 removed 60 such cotton files. **V1 kept some of them** |
| Split method | V1 and E1 scripts | About 70 / 15 / 15. Groups of near copies stay together. Seed 42 |
| Farm, field or plant | — | **No dataset records them** |

**Leakage risks:**

1. No group is divided between parts, in V1 or in V2.
2. The picture fingerprint misses new photos of the same leaf. An earlier check with image features found that **104 of 486** cotton and
   **91 of 715** groundnut test photos look very much like a training photo. In Verticillium wilt it is 24 of 43.
3. **V1 and V2 use different splits of the same photos.** Of the V2 test photos, V1 was trained on 347 of 486 (cotton) and 509 of 715
   (groundnut). A direct comparison would be unfair to V2.
4. Without farm records, no result shows how a model works on a new farm.

## 4. Training (points 13 to 15)

| Model | Script | Design | Weights (SHA-256, start) |
| --- | --- | --- | --- |
| V1 cotton | `ml/training/train_baseline.py` | EfficientNet-B0 | `f88e6e5e528f` |
| V1 groundnut | Same | EfficientNet-B0 | `2945f7618795` |
| V1 comparison models | Same | ResNet18 | Not served |
| V2 cotton (E3-A) | `ml/experiments/e3/train_e3.py` | EfficientNet-B0, label smoothing | In the V2 config |
| V2 groundnut (E4) | `ml/experiments/e4/train_e4.py` | EfficientNet-B0, focal loss | `9ab0cf2c62f4` |
| Web blotch (E7) | `ml/experiments/e7_missing_diseases/train_e7.py` | Experiment, blocked | Not served |

All use the same recipe: ImageNet starting weights, 4 epochs for the last layer, up to 12 for the upper layers, AdamW, early stopping, seed 42.

- **`train_baseline.py` saves to the V1 file names. Running it again would overwrite V1.** The pipeline must not use it like that.
- It also downloads starting weights if they are not on the computer.
- An interrupted run starts again from zero. Failures are not recorded.

**Two ways to prepare a photo exist.** V1 squeezes it to 224 × 224. V2 resizes the short side to 256 and cuts the centre. The service selects
the way from the model's configuration, so a new model must state it correctly.

## 5. Evaluation (points 16 to 18)

| | V1 on the V1 test set | V2 classifier on the V2 test set |
| --- | --- | --- |
| Cotton | 492 photos, macro F1 0.9791 | 486 photos, macro F1 0.9713 |
| Groundnut | 712 photos, macro F1 0.9402 | 715 photos, macro F1 0.9420 |

These numbers must not be compared: the test sets differ. An earlier report compared both models on the photos that neither had seen: only 82
cotton and 96 groundnut photos. That is too few for a decision.

- **Calibration:** temperature scaling, fitted on the tuning photos only. V1: 1.0989 (cotton) and 1.4766 (groundnut).
- **Error analysis:** exists for V1 (`ml/evaluation/error-analysis.md`). It is written by a script for V1 only.
- All numbers come from curated research photos. They do not show field quality.

## 6. Versions and use in the service (points 19 and 20)

| Item | Finding |
| --- | --- |
| Live model list | `ai-service/model_registry.json` fixes checksum, classes, temperature, limit and preparation for V1. A different file is refused at start |
| V2 | Own checksums in `ml/experiments/e5b2/inference_artifacts/`. Off by default |
| Experiments | `ml/experiments/e7_missing_diseases/experimental_registry.json`: one model, not approved |
| **Missing** | One list for all new models, with history, states and approvals |
| Service limit | The V1 loader accepts **EfficientNet-B0 only**. A ResNet18 model cannot be served without a code change |

## 7. What is missing (point 21)

| Missing | Consequence |
| --- | --- |
| Registration of a dataset with version and licence record | A new dataset needs changed code |
| One check of all data rules before training | Errors are found late |
| Protection of a test set across runs | A script could create a new split without notice |
| Run record: status, start, end, failure, retry | A half-finished run can look complete |
| Checks for a fair comparison | Unfair numbers can be placed side by side |
| Approval by a person before handoff | Exists only as a [design](../../agricultural-intelligence/commercial-readiness/06_COMMERCIAL_TRAINING_PIPELINE_DESIGN.md) |
| Agreed acceptance limits | **No quality limit was ever agreed.** The pipeline must show `NOT_CONFIGURED` |

## 8. Tools and limits (point 22)

| Item | Finding |
| --- | --- |
| MLflow and DVC | Named in the roadmap. **Not installed and not used** |
| Graphics card | GTX 1650, 4 GB. Enough for one training at a time |
| Free disk space | 14 GB. Photos must not be copied for each run |
| Memory | About 6 GB free. Photos must be read one by one |
| Cloud, queue, object storage | None in this project |
| Dockerfile for the AI service | None. It is an open item of the software roadmap |

**There is no separate "Member 1 roadmap" file.** We used the task text, `docs/FINAL_SOFTWARE_REMAINING_ROADMAP.md`,
`docs/TEAM_WORK_DASHBOARD.md` and `docs/ai-audit/12_FINAL_IMPLEMENTATION_ROADMAP.md`.

## 9. Decisions from this audit

1. Build `ml/pipeline/` next to the old scripts, and change none of them. Reuse their tested parts.
2. All results go to one separate folder. The program refuses to write anywhere else in the project.
3. Take the class list from the live model list. A new class is stopped for review.
4. Never download starting weights. Use the ones already on the computer, or random numbers.
5. Allow a comparison only on photos that the older model did not learn from.
6. Do not add MLflow or DVC. Records with checksums cover the need for now.
7. Do not train a new disease model in this phase. Test the process with small artificial pictures.

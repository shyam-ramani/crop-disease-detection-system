# 01. Baseline and model integrity

For the project lead and the AI team. 26 December 2026. Written before any test tool was added.

> **All model files match the backup, V1 is the default, and V2 is switched off. The trial could start.**

## Starting point

| Item | Value |
| --- | --- |
| Branch and commit | `phase-2-field-validation`, `c7e66c8` |
| Git status | Nothing staged, 20 files modified, 49 untracked entries (160 files). All are earlier work and were left alone |
| Default version | V1, 1.0.0. The routes `/predict/cotton` and `/predict/groundnut` always use the [V1 model list](../../../ai-service/model_registry.json) |
| How V2 is switched on | Only with `ENABLE_V2_RELIABILITY_PIPELINE=true`. The default is `false`, and there is no `.env` file. While it is off, `/v2` answers `404` |

There is no single "default model" setting. V1 and V2 have separate addresses, and the service never swaps one for the other.

## Models

| | V1 | V2 |
| --- | --- | --- |
| Cotton | `cotton_efficientnet_b0_best.pt`<br>`f88e6e5e528f` | `cotton_efficientnet_b0_e3a_best.pt`<br>`a9ce83b1f8b1` |
| Groundnut | `groundnut_efficientnet_b0_best.pt`<br>`2945f7618795` | `groundnut_efficientnet_b0_e4_best.pt`<br>`9ab0cf2c62f4` |
| Crop check | None | `mobilenet_v3_small_gate_weighted_best.pt`<br>`ef001df63fbb` |
| Unfamiliar-photo check | None | `cotton_e5_ood_params.npz` `9451dbd88ba0`<br>`groundnut_e5_ood_params.npz` `c1926c8088ba` |
| Photo preparation | Stretched to 224 × 224 | Short side to 256, then the middle 224 × 224 |
| Temperature, cotton / groundnut | 1.0989 / 1.4766 | 0.6496 / 0.8007 |
| Limit for "low confidence" | 0.70 | 0.70 |

The codes are the first 12 characters of each SHA-256 hash.

## Integrity before the trial

| Check | Result |
| --- | --- |
| Weights, settings, model list and evaluation lists hashed | 52 files |
| Compared by path with the backup `D:\SmartCropHealth_Model_Backup_20261226_143949` manifest, and with the backup files themselves | **34 of 34 identical** |
| Mismatches | **None** |
| Not in the backup | 16 evaluation lists and result files, and the 2 files of the web blotch experiment. For these we can only compare before and after the trial |

## Evaluation photos

| Set | Listed | On this computer | Source |
| --- | ---: | ---: | --- |
| V1 test split | 492 cotton, 712 groundnut | All | `ml/datasets/processed/*/metadata.csv` |
| V2 test split | 486 cotton, 715 groundnut | All | `ml/experiments/e1/data/*/metadata.csv` |
| Other crops, test split: chilli, tomato, wheat, PlantDoc | 1,801 | All | `gate_manifest.csv` |
| Real non-plants: soil, tools, objects, surroundings | 650 | **None** | `gate_manifest.csv` |
| Photos made blurry, dark or too bright | 480 | **None** | `poor_quality_manifest.csv` |
| Groundnut web blotch, Kenya | 116 usable | All | Zenodo 17053222 |
| Cotton Cercospora and grey mildew | 65 usable | All | Mendeley 6hm6pc3y43, through a copy |
| People and animals | No list exists | **None** | |

The cotton and groundnut photos come from four Mendeley datasets: `b3jy2p6k8w`, `t9hgvk2h9p`, `x6x5jkk873` and `22p2vcbxfk`. Some have [licence conflicts](../../agricultural-intelligence/commercial-readiness/01_COMMERCIAL_DATASET_INVENTORY.md), so all results here are for research only. Nothing was downloaded.

## The two test splits are different

This is the main limit of any comparison. The two versions divided the same photos in different ways.

| Of V2's test photos | Cotton | Groundnut |
| --- | ---: | ---: |
| V1 was **trained** on them | 347 | 509 |
| V1 used them to choose its settings | 57 | 110 |
| **Neither version saw them: test photos for both** | **82** | **96** |

A comparison on all of V2's test photos would favour V1. A fair one can use only the 82 and 96 photos. We found no near-copies of these photos in the other version's training set, using both lists of near-copies.

## After the trial

Added when the trial was finished.

| Check | Result |
| --- | --- |
| The same 52 files, hashed again | **52 of 52 identical** |
| Weights and settings against the backup | 32 of 32 identical |
| All 731 other project files that existed before | Identical, apart from the notes added to two earlier reliability pages |
| Default version | V1, 1.0.0, with the same hashes |
| V2 | Still off |
| Training or promotion | None. No training script was run |

# Phase 1 — Complete Dataset Re-Audit (X3 Accuracy Project)

**Generated (UTC):** 2026-12-28T07:30:07+00:00  
**Source manifests:** Read-only `ml/experiments/v3_shared_x3/data/` (SHA-256 verified) + `ml/v3_candidate/data/dataset_manifest.csv`  
**Raw datasets modified:** **None**  
**Labels changed:** **None** (all labels remain unverified publisher labels)

## 1. Pool & Integrity Summary

- **Total audited photos:** **12,927**
- **File readability:** {'ok': 12925, 'ok, header not readable': 2}
- **Expert-verified labels:** **0** (`PUBLISHER_LABEL_NOT_VERIFIED_BY_PROJECT_EXPERT` dominates)
- **Gujarat field photos:** **0** (real-world regional generalization remains untested)

### Role Distribution
| Role | Photos |
|---|---:|
| `decision_first` | 432 |
| `familiar_test` | 1,116 |
| `names_only_test` | 356 |
| `non_leaf_test` | 134 |
| `not_used` | 1,318 |
| `other_crop_test` | 2,400 |
| `review_first` | 68 |
| `train` | 4,320 |
| `two_condition_test` | 170 |
| `unknown_test` | 340 |
| `unseen_test` | 1,309 |
| `val` | 964 |

## 2. Duplicate, Near-Duplicate & Label-Conflict Findings

- **Exact SHA-256 duplicate groups:** **270**
  - Conflicting-label groups: **31** (62 photos)
  - Same-label duplicate groups: **239**
  - Cross-source exact duplicate groups: **1**
- **Mirrored / rotated copy pairs (`turned_copies.csv`):** **1007** (119 mirrored, 189 rotated, 333 exact likeness 1.0)

## 3. Correlated Collections (Bias & Independence Risks)

| Collection Pair | Shared Exact Files | Similar Pairs (≥ 0.85) | Implication |
|---|---:|---:|---|
| `cotton_agml_6hm6pc3y43` ↔ `cotton_zenodo_17011709` | 1 | 20 | Must be counted as ONE independent cotton source, not two. |
| `groundnut_mendeley_10361` ↔ `groundnut_mendeley_1720` | 0 | 710 | High cross-collection similarity; D1/D2 groundnut transfer scores are optimistic. |
| `mendeley_sar_cld_2024` ↔ `mendeley_cotton_ripon` | 0 | 29 | Moderate similarity across the two primary cotton training collections. |
| `mendeley_sar_cld_2024` ↔ `cotton_zenodo_17011709` | 0 | 6 | Minor cross-collection likeness between SAR-CLD and Zenodo test healthy leaves. |

## 4. Class Imbalance & Single-Source Confounding (16 X3 Classes)

- **Training class size range:** **74** (`cotton/leaf_hopper_jassids`) to **754** (`groundnut/healthy`) — ratio **10.19:1**
- **Single-source training classes (12/16):** `cotton/alternaria_leaf_spot`, `cotton/curl_virus`, `cotton/fusarium_wilt`, `cotton/herbicide_growth_damage`, `cotton/leaf_hopper_jassids`, `cotton/leaf_reddening`, `cotton/leaf_variegation`, `cotton/verticillium_wilt`, `groundnut/alternaria_leaf_spot`, `groundnut/early_leaf_spot`, `groundnut/late_leaf_spot`, `groundnut/nutrition_deficiency`
- **Classes with 0 validation photos (4/16):** `cotton/herbicide_growth_damage`, `cotton/leaf_variegation`, `groundnut/alternaria_leaf_spot`, `groundnut/rust`
- **Classes with 0 unseen test photos (8/16):** `cotton/fusarium_wilt`, `cotton/herbicide_growth_damage`, `cotton/leaf_hopper_jassids`, `cotton/leaf_reddening`, `cotton/leaf_variegation`, `cotton/verticillium_wilt`, `groundnut/alternaria_leaf_spot`, `groundnut/nutrition_deficiency`

Full matrix: [phase1_class_source_matrix.csv](../data/phase1_class_source_matrix.csv).  
Per-source quality & resolution metrics: [phase1_per_source_stats.csv](../data/phase1_per_source_stats.csv).

## 5. Quality Diagnostics Per Source

| Source | Total | Format(s) | W min/med/max | H min/med/max | Min side <224 | Blur p10/med/p90 | Blur <50 |
|---|---:|---|---|---|---|---|---:|
| `chilli_mendeley_resized_raw` | 700 | `JPEG:700` | 256/256/256 | 256/256/256 | 0 | 328.1/723.5/1938.7 | 0 |
| `cotton_agml_6hm6pc3y43` | 132 | `JPEG:4;MPO:124;PNG:4` | 691/6000/6000 | 691/4000/6000 | 0 | 171.8/282.7/411.6 | 0 |
| `cotton_cosev` | 485 | `PNG:485` | 432/496/4000 | 419/506/3105 | 0 | 447.5/640.1/873.4 | 0 |
| `cotton_zenodo_17011709` | 858 | `JPEG:858` | 691/694/4080 | 691/694/4080 | 0 | 175.4/482.3/1078.6 | 0 |
| `groundnut_mendeley_10361` | 3058 | `JPEG:3058` | 1200/1200/1200 | 800/800/800 | 0 | 163.7/274.15/724.9 | 1 |
| `groundnut_mendeley_1720` | 1720 | `JPEG:1720` | 4624/4624/4624 | 3472/3472/3472 | 0 | 258.2/356.9/542.3 | 0 |
| `groundnut_zenodo_17053222` | 630 | `JPEG:629;PNG:1` | 351/959/960 | 609/1280/1600 | 0 | 174.1/484.7/1150.4 | 0 |
| `mendeley_cotton_ripon` | 1373 | `JPEG:1373` | 700/700/700 | 700/700/700 | 0 | 189.9/244.3/404.6 | 0 |
| `mendeley_sar_cld_2024` | 2137 | `JPEG:2137` | 800/800/800 | 800/800/800 | 0 | 152.1/296.2/553.3 | 1 |
| `plantdoc` | 700 | `JPEG:698;PNG:2` | 115/800/5456 | 85/682/6000 | 30 | 311.5/671.15/1503.9 | 0 |
| `tomato_mendeley_khan` | 63 | `JPEG:63` | 3024/3120/4608 | 3024/4032/4608 | 0 | 176.6/361.9/628.4 | 0 |
| `tomato_mendeley_real_world` | 637 | `JPEG:637` | 3096/3472/4640 | 3096/4640/4640 | 0 | 233.2/458.0/899.1 | 0 |
| `wheat_mendeley_leaf` | 17 | `JPEG:17` | 1640/3533/6000 | 3118/4000/6000 | 0 | 97.2/150.9/981.7 | 0 |
| `wheat_mendeley_nitrogen_leaf_rust` | 283 | `JPEG:283` | 3024/3024/3024 | 2016/2016/4032 | 0 | 319.3/331.7/356.3 | 0 |
| `wikimedia_commons` | 134 | `JPEG:105;MPO:4;PNG:21;WEBP:4` | 768/1280/1280 | 487/853/3173 | 0 | 122.4/592.1/1337.5 | 2 |

## 6. Key Data-Quality Risks Driving Experiment Design

1. **Source confounding (12/16 classes trained from a single collection):** A model can shortcut on camera/background/JPEG artifacts instead of leaf pathology.
2. **Low-blur & resolution variance across sources:** Strongly justifies testing natural brightness/contrast/blur/crop augmentation (**X3-C**) and class/source balancing (**X3-B**).
3. **No validation photos for 4 classes** (`herbicide_growth_damage`, `leaf_variegation`, `groundnut/alternaria_leaf_spot`, `groundnut/rust`) — fixed schedule or fold-aware selection is safer than greedy per-epoch val checkpointing.
4. **Unverified labels + no Gujarat photos:** Benchmark gains on existing sets do not prove farm-level accuracy in Gujarat.

# Stage 1B — Read-Only Error Analysis (All 6 Baseline Runs)

**Generated:** 2026-12-28  
**Scope:** Read-only analysis of `metrics.json`, `epochs.jsonl`, `per_class_*.csv`, and `confusion_*.csv` for the six completed Stage 1 baseline runs under `D:\SmartCropHealth_X3_Runs\stage1\`.  
**Locked test sets accessed:** **NO**  
**Models / checkpoints / datasets modified:** **NO**  
**New training started:** **NO**

---

## 1. Train vs Validation vs `dev_test` (Strict Class-Coverage Separation)

Metrics are **never** averaged across splits with different class counts:

| Run | Split | Photos | Classes Present | Loss | Accuracy | Macro F1 | Mean Recall |
|---|---|---:|---:|---:|---:|---:|---:|
| `X3-A_D1_seed42` | `train` (Ep 12) | 2,345 | 10/16 | 0.0306 | 0.9923 | — | — |
| `X3-A_D1_seed42` | `val` | 488 | **9/16** | 1.3044 | 0.7090 | 0.6633 | 0.7098 |
| `X3-A_D1_seed42` | `dev_test` *(unseen coll.)* | 882 | **4/16** | 4.4947 | 0.1814 | 0.3128 | 0.2369 |
| `X3-R18_D1_seed42` | `train` (Ep 12) | 2,345 | 10/16 | 0.0159 | 0.9974 | — | — |
| `X3-R18_D1_seed42` | `val` | 488 | **9/16** | 1.5139 | 0.6926 | 0.6656 | 0.6606 |
| `X3-R18_D1_seed42` | `dev_test` *(unseen coll.)* | 882 | **4/16** | 4.2103 | 0.1995 | 0.3209 | 0.2239 |
| `X3-A_D2_seed42` | `train` (Ep 12) | 1,969 | 10/16 | 0.0153 | 0.9970 | — | — |
| `X3-A_D2_seed42` | `val` | 476 | **4/16** *(0 groundnut)* | 2.5756 | 0.3151 | 0.3626 | 0.2558 |
| `X3-A_D2_seed42` | `dev_test` *(unseen coll.)* | 944 | **4/16** | 1.9486 | 0.4936 | 0.4912 | 0.4238 |
| `X3-R18_D2_seed42` | `train` (Ep 12) | 1,969 | 10/16 | 0.0114 | 0.9975 | — | — |
| `X3-R18_D2_seed42` | `val` | 476 | **4/16** *(0 groundnut)* | 4.3749 | 0.1197 | 0.1956 | — |
| `X3-R18_D2_seed42` | `dev_test` *(unseen coll.)* | 944 | **4/16** | 3.1501 | 0.3485 | 0.4508 | 0.3528 |
| `X3-A_full_seed42` | `train` (Ep 12) | 4,320 | 16/16 | 0.0249 | 0.9931 | — | — |
| `X3-A_full_seed42` | `val` | 964 | **12/16** | 2.5605 | 0.4378 | **0.4508** | — |
| `X3-R18_full_seed42` | `train` (Ep 12) | 4,320 | 16/16 | 0.0133 | 0.9972 | — | — |
| `X3-R18_full_seed42` | `val` | 964 | **12/16** | 3.6361 | 0.3838 | **0.4405** | — |

---

## 2. Most Frequently Confused Disease Classes

### A. Cross-collection `dev_test` (`D1` and `D2`)
- **`groundnut/healthy` → `groundnut/early_leaf_spot`** (`D1`, 1720 tested): **`295/332 (88.9%)`** (`X3-A`), **`280/332 (84.3%)`** (`X3-R18`).
- **`groundnut/healthy` → `groundnut/alternaria_leaf_spot`** (`D2`, 10361 tested; `alternaria` is a **1720-only** training class!): **`143/573 (25.0%)`** (`X3-A`), **`326/573 (56.9%)`** (`X3-R18`).
- **`groundnut/rust` → `groundnut/early_leaf_spot`** (`D1`): **`37/120 (30.8%)`** (`X3-A`), **`65/120 (54.2%)`** (`X3-R18`).
- **`groundnut/rust` → `groundnut/alternaria_leaf_spot`** (`D2`): **`36/226 (15.9%)`** (`X3-A`), **`67/226 (29.6%)`** (`X3-R18`).
- **`cotton/healthy` → groundnut classes** (`D1`, cross-crop!): **`127/229 (55.5%)`** combined to `groundnut/healthy` + `early_leaf_spot` (`X3-A`); **`130/229 (56.8%)`** (`X3-R18`).

### B. `full` `val` (Camera-day / shooting-run holdouts, 12 classes)
- **`cotton/leaf_hopper_jassids` → `cotton/leaf_variegation`**: **`97/148 (65.5%)`** (`X3-A`), **`120/148 (81.1%)`** (`X3-R18`).
- **`cotton/healthy` → `cotton/leaf_variegation`**: **`37/127 (29.1%)`** (`X3-A`), **`48/127 (37.8%)`** (`X3-R18`).
- **`cotton/leaf_reddening` → `cotton/leaf_variegation`**: **`33/184 (17.9%)`** (`X3-A`), **`74/184 (40.2%)`** (`X3-R18`).
- **`groundnut/early_leaf_spot` → `groundnut/healthy`**: **`69/117 (59.0%)`** (`X3-A`), **`78/117 (66.7%)`** (`X3-R18`).
- **`groundnut/nutrition_deficiency` → `groundnut/healthy`**: **`15/28 (53.6%)`** (`X3-R18`).
- **`cotton/fusarium_wilt` → `cotton/alternaria_leaf_spot`**: **`14/37 (37.8%)`** (`X3-R18`).

### C. Raw 16-Way Cross-Crop Error Totals (Without Crop Slicing)
| Run | Split | Cross-Crop Errors |
|---|---|---:|
| `X3-A_D1_seed42` | `dev_test` | **208 / 882 (23.6%)** |
| `X3-R18_D1_seed42` | `dev_test` | **209 / 882 (23.7%)** |
| `X3-A_D2_seed42` | `dev_test` | **62 / 944 (6.6%)** |
| `X3-R18_D2_seed42` | `dev_test` | **55 / 944 (5.8%)** |
| `X3-A_full_seed42` | `val` | **172 / 964 (17.8%)** |
| `X3-R18_full_seed42` | `val` | **178 / 964 (18.5%)** |

> [!IMPORTANT]
> In evaluation/serving, crop-aware logit slicing removes cross-crop predictions when the crop is known — **but** these numbers prove that raw 16-way argmax is **not** a reliable crop detector by itself.

---

## 3. Deep Dive: `cotton/bacterial_blight` Collapse Across `D1` and `D2`

Both architectures **completely fail** to generalize `cotton/bacterial_blight` across collections in **both directions**:

| Run (Train → Test) | n | True Class Recalled | Top Mispredictions |
|---|---:|---:|---|
| **`X3-A_D1`** *(Ripon → SAR-CLD)* | 201 | **0 (0.0%)** | **`cotton/fusarium_wilt`: 117 (58.2%)**, `groundnut/late_leaf_spot`: 54 (26.9%), `groundnut/early_leaf_spot`: 13 (6.5%), `groundnut/rust`: 8 (4.0%) |
| **`X3-R18_D1`** *(Ripon → SAR-CLD)* | 201 | **1 (0.5%)** | **`cotton/fusarium_wilt`: 111 (55.2%)**, `groundnut/early_leaf_spot`: 47 (23.4%), `groundnut/late_leaf_spot`: 23 (11.4%), `cotton/healthy`: 12 (6.0%) |
| **`X3-A_D2`** *(SAR-CLD → Ripon)* | 125 | **0 (0.0%)** | **`cotton/curl_virus`: 46 (36.8%)**, `cotton/leaf_reddening`: 28 (22.4%), `cotton/herbicide_growth_damage`: 28 (22.4%), `cotton/leaf_hopper_jassids`: 15 (12.0%) |
| **`X3-R18_D2`** *(SAR-CLD → Ripon)* | 125 | **1 (0.8%)** | **`cotton/curl_virus`: 57 (45.6%)**, `cotton/leaf_reddening`: 30 (24.0%), `cotton/herbicide_growth_damage`: 21 (16.8%), `cotton/leaf_hopper_jassids`: 14 (11.2%) |

**Diagnosis:** In `D1`, the model sends Ripon-unseen `bacterial_blight` primarily to **`fusarium_wilt`** (a Ripon-only class) and groundnut classes. In `D2`, it sends `93.6%–97.6%` of Ripon `bacterial_blight` to **SAR-CLD-only cotton classes** (`curl_virus`, `leaf_reddening`, `herbicide_growth_damage`, `leaf_hopper_jassids`). This is direct, unambiguous evidence of **source/background shortcut learning** rather than disease-symptom learning.

---

## 4. Source-Specific, Camera-Day & Background Failure Patterns

Supported directly by the split metadata (`phase1_class_source_matrix.csv` and `split_summary.json`):

1. **`cotton/leaf_variegation` acts as a camera-day shortcut magnet (SAR-CLD):** Trained on 97 photos from **1 shooting unit/camera day** with 0 `val` photos. On `full` `val`, it swallows **65.5%–81.1%** of `leaf_hopper_jassids`, **29.1%–37.8%** of `cotton/healthy`, and **17.9%–40.2%** of `leaf_reddening`.
2. **Single-source confounding (12/16 classes):** Every disease class except `cotton/bacterial_blight`, `cotton/healthy`, `groundnut/healthy`, and `groundnut/rust` is trained from a **single collection**. When evaluated on a different shooting day (`SAR-CLD`) or different collection (`D1`/`D2`), the model latches onto camera/lighting/background cues.
3. **`groundnut_mendeley_10361` shooting-run bias:** `early_leaf_spot` (530 train, 117 val, 1 source) almost follows shooting runs and is heavily confused with `groundnut/healthy` (**59.0%–66.7%** missed on `val`).
4. **High-resolution scaling & background dominance:** `1720` (`4624×3472`) vs `Ripon` (`700×700`) vs `SAR-CLD` (`800×800`) create strong lighting/sharpness/aspect-ratio signatures that light augmentation (flip + ±15°) fails to break.

---

## 5. Classes With Insufficient Coverage

- **Missing `val` in `full` (4/16):** `cotton/herbicide_growth_damage`, `cotton/leaf_variegation`, `groundnut/alternaria_leaf_spot`, `groundnut/rust`.
- **Missing unseen test (8/16):** `cotton/fusarium_wilt`, `cotton/herbicide_growth_damage`, `cotton/leaf_hopper_jassids`, `cotton/leaf_reddening`, `cotton/leaf_variegation`, `cotton/verticillium_wilt`, `groundnut/alternaria_leaf_spot`, `groundnut/nutrition_deficiency`.
- **Missing `val` + `familiar` + `unseen` (2/16):** `cotton/herbicide_growth_damage` (280 train only), `groundnut/alternaria_leaf_spot` (436 train only).
- **No groundnut `val` in `D2`:** All 476 `val` photos in `D2` are cotton-only.

---

## 6. EfficientNet-B0 (`X3-A`) vs ResNet18 (`X3-R18`)

| Comparable Metric | `X3-A` (EfficientNet-B0) | `X3-R18` (ResNet18) | Winner |
|---|---:|---:|---|
| `full` `val` macro F1 *(same 964 photos, 12 cls)* | **0.4508** | 0.4405 | **X3-A** |
| `full` `val` loss *(calibration proxy)* | **2.5605** | 3.6361 | **X3-A** *(much better)* |
| `D1` `dev_test` macro F1 / mean recall *(882, 4 cls)* | 0.3128 / **0.2369** | **0.3209** / 0.2239 | Tie *(both fail blight)* |
| `D2` `dev_test` macro F1 / mean recall *(944, 4 cls)* | **0.4912** / **0.4238** | 0.4508 / 0.3528 | **X3-A** |
| `D2` `dev_test` loss | **1.9486** | 3.1501 | **X3-A** *(much better)* |
| Checkpoint size | **15.63 MB** | 42.74 MB | **X3-A** *(2.7× smaller)* |
| Total runtime (3 runs) | 98.84 min | **89.41 min** | X3-R18 *(~10% faster)* |
| Peak VRAM | 1,496.4 MB | **711–713 MB** | X3-R18 *(~2.1× lower)* |

*(Note: `X3-A` is decisively better on loss/calibration, `full` `val` macro F1, `D2` cross-collection F1, and checkpoint size. Both architectures suffer the exact same shortcut-learning collapse under baseline settings.)*

---

## 7. Epoch & Checkpoint Selection Analysis (Final Ep 12 vs Earlier Epochs)

| Run | Best `val_loss` Epoch | Best `val_loss` | Ep 12 `val_loss` | Degradation vs Best | Best `val_acc` Epoch | Best `val_acc` | Ep 12 `val_acc` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `X3-A_D1_seed42` | **Ep 03** *(head)* | **0.9353** | 1.3044 | **+39.5%** | Ep 12 *(ft)* | 0.7090 | 0.7090 |
| `X3-R18_D1_seed42` | **Ep 02** *(head)* | **0.8267** | 1.5139 | **+83.1%** | Ep 05 *(ft)* | 0.7008 | 0.6926 |
| `X3-A_D2_seed42` | **Ep 03** *(head)* | **2.0187** | 2.5756 | **+27.6%** | Ep 07 *(ft)* | 0.3424 | 0.3151 |
| `X3-R18_D2_seed42` | **Ep 03** *(head)* | **2.9851** | 4.3749 | **+46.6%** | Ep 07 *(ft)* | 0.2017 | 0.1197 |
| `X3-A_full_seed42` | **Ep 02** *(head)* | **2.0501** | 2.5605 | **+24.9%** | Ep 12 *(ft)* | 0.4378 | 0.4378 |
| `X3-R18_full_seed42` | **Ep 02** *(head)* | **2.1288** | 3.6361 | **+70.8%** | Ep 05 *(ft)* | 0.3952 | 0.3838 |

**Key finding:** On **6 out of 6 runs**, `val_loss` was **lowest during the frozen-backbone head phase (Ep 2–3)** and degraded by **+25% to +83%** once full fine-tuning began at `lr=2e-4`. Full fine-tuning at `2e-4` with light augmentation is destroying pretrained ImageNet representations and memorizing source shortcuts.

**Checkpoint policy recommendation (for future stages only — do NOT modify existing checkpoints):**
- Save **both** `best_val_loss.pt` and `last.pt` in future runs so calibration and early-stopping gains can be measured explicitly without relying solely on Ep 12.
- Because 4 classes have 0 `val` photos (and `D2` `val` has 0 groundnut), continue selecting architecture/recipe improvements using `D1`/`D2` `dev_test` + `full` `val` **together**.

---

## 8. Evidence-Backed Recommendations for Stage 2 & Stage 3

1. **Stage 2 — Seed variance check (on `efficientnet_b0` only, to save compute):**
   - Run **2 extra seeds (`43`, `44`)** of `X3-A` on `D1` and `D2` (4 runs total, ~1.7 hrs) before `full`, so we know the exact cross-collection noise floor before accepting any ablation.
2. **Stage 3 — High-leverage ablations targeting the exact Stage 1B failure modes (test one change at a time on `D1`/`D2` first):**
   - **Priority 1 — `X3-C` Strong natural domain augmentation:** Random resized crop (50–100%), flips, ±30° rotation, brightness/contrast ±30%, saturation ±25%, hue ±3%, light blur (20%) to break camera/lighting/background shortcuts (`leaf_variegation` magnet & `bacterial_blight` collapse).
   - **Priority 2 — `X3-D` Lower fine-tune LR / partial unfreeze:** Test `fine_tune_lr=5e-5` (and/or freeze early blocks, unfreeze last 3 blocks only) because Ep 2–3 head-only had dramatically better `val_loss` than Ep 4–12 full fine-tune.
   - **Priority 3 — `X3-B` Class + source balancing & label smoothing:** Test source+class balanced sampling (`1/√n_c · 1/√n_{c,s}`) and/or mild label smoothing (`0.05`–`0.1`) to prevent overconfident source memorization.
   - **Diagnostic addition (no relabelling):** Report **crop-sliced** metrics alongside raw 16-way metrics in Stage 2/3 evaluation so cross-crop confusion (`17.8%–23.7%`) is tracked separately from within-crop disease classification.

---

*STRICT STOP: Read-only Stage 1B analysis complete. No training started, no checkpoints/datasets/manifests modified, no locked test data accessed. Waiting for explicit approval before Stage 2 or Stage 3.*

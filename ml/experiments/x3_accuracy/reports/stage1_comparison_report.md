# Stage 1 Baseline Comparison Report — X3-A (EfficientNet-B0) vs X3-R18 (ResNet18)

**Completed (UTC):** 2026-12-28T10:51:07+00:00  
**Runs completed:** **6 / 6** (`FINISHED`, exit code 0, zero failures)  
**Settings:** Seed `42`, FP32 only (`mixed_precision=False`), `batch_size=16`, `num_workers=0`, `cache_gb=0`, `x3_pre_1` preprocessing, ImageNet pretrained weights, `head_epochs=3` (`lr=1e-3`) + `fine_tune_epochs=9` (`lr=2e-4`), `AdamW` (`wd=1e-4`), cosine schedule, last epoch kept.  
**Artifacts location:** `D:\SmartCropHealth_X3_Runs\stage1\<run_name>\`  
**Locked test sets touched:** **NO** (`locked_test_touched: false` for all 6 runs)  
**Existing V1/V2/X0/X1/X2 models modified:** **NO**

---

## 1. Overall Run & Resource Summary

| Run | Arch | Fold | Runtime | Avg Ep | Peak VRAM | Min RAM Free | Max Temp | Ckpt Size | Train Acc / Loss (Ep 12) | Val Loss / Acc / Macro F1 *(n, classes)* | Dev-Test Loss / Acc / Macro F1 / Mean Recall *(n, classes)* |
|---|---|---|---:|---:|---:|---:|---:|---:|---|---|---|
| `X3-A_D1_seed42` | `efficientnet_b0` | `D1` | 13.79 min | 53.9 s | 1,496.4 MB | 0.64 GB | 54 °C | 15.63 MB | 0.9923 / 0.0306 | 1.3044 / 0.7090 / **0.6633** *(488, 9 cls)* | 4.4947 / 0.1814 / **0.3128** / 0.2369 *(882, 4 cls)* |
| `X3-A_D2_seed42` | `efficientnet_b0` | `D2` | 36.95 min | 174.7 s | 1,496.4 MB | 0.36 GB | 64 °C | 15.63 MB | 0.9970 / 0.0153 | 2.5756 / 0.3151 / **0.3626** *(476, 4 cls)* | 1.9486 / 0.4936 / **0.4912** / 0.4238 *(944, 4 cls)* |
| `X3-A_full_seed42` | `efficientnet_b0` | `full` | 48.10 min | 223.1 s | 1,496.4 MB | 0.46 GB | 59 °C | 15.63 MB | 0.9931 / 0.0249 | 2.5605 / 0.4378 / **0.4508** *(964, 12 cls)* | *(none — full train split)* |
| `X3-R18_D1_seed42` | `resnet18` | `D1` | 13.40 min | 51.8 s | 711.3 MB | 0.41 GB | 58 °C | 42.74 MB | 0.9974 / 0.0159 | 1.5139 / 0.6926 / **0.6656** *(488, 9 cls)* | 4.2103 / 0.1995 / **0.3209** / 0.2239 *(882, 4 cls)* |
| `X3-R18_D2_seed42` | `resnet18` | `D2` | 31.44 min | 149.1 s | 712.6 MB | 0.54 GB | 61 °C | 42.74 MB | 0.9975 / 0.0114 | 4.3749 / 0.1197 / **0.1956** *(476, 4 cls)* | 3.1501 / 0.3485 / **0.4508** / 0.3528 *(944, 4 cls)* |
| `X3-R18_full_seed42` | `resnet18` | `full` | 44.57 min | 206.1 s | 711.3 MB | 0.37 GB | 64 °C | 42.74 MB | 0.9972 / 0.0133 | 3.6361 / 0.3838 / **0.4405** *(964, 12 cls)* | *(none — full train split)* |

---

## 2. Per-Class Cross-Collection `dev_test` Results (`D1` and `D2` — 4 Classes Present)

| Class | Support (`D1` / `D2`) | `X3-A` D1 (P / R / F1) | `X3-R18` D1 (P / R / F1) | `X3-A` D2 (P / R / F1) | `X3-R18` D2 (P / R / F1) |
|---|---:|---|---|---|---|
| `cotton/bacterial_blight` | 201 / 125 | 0.0000 / **0.0000** / 0.0000 | 1.0000 / **0.0050** / 0.0099 | 0.0000 / **0.0000** / 0.0000 | 0.1250 / **0.0080** / 0.0150 |
| `cotton/healthy` | 229 / 20 | 0.9242 / 0.2664 / 0.4136 | 0.8636 / 0.3319 / 0.4795 | 1.0000 / 0.4500 / 0.6207 | 0.9000 / 0.4500 / 0.6000 |
| `groundnut/healthy` | 332 / 573 | 0.2389 / 0.0813 / 0.1213 | 0.5263 / 0.1506 / 0.2342 | 0.9699 / 0.5061 / 0.6651 | 0.9942 / 0.2984 / 0.4591 |
| `groundnut/rust` | 120 / 226 | 0.8889 / 0.6000 / 0.7164 | 0.8909 / 0.4083 / 0.5600 | 0.6278 / 0.7389 / 0.6789 | 0.8222 / 0.6549 / 0.7291 |

*(12 of 16 classes have 0 `dev_test` photos in each fold because folds leave out whole collections.)*

---

## 3. Per-Class Validation Results (`full` — 12 Classes Present, 4 Missing)

| Class | Support (`val`) | `X3-A_full` (P / R / F1) | `X3-R18_full` (P / R / F1) | Coverage Note |
|---|---:|---|---|---|
| `cotton/alternaria_leaf_spot` | 12 | 0.2927 / 1.0000 / 0.4528 | 0.4000 / 1.0000 / 0.5714 | Small n=12 |
| `cotton/bacterial_blight` | 17 | 0.6818 / 0.8824 / 0.7692 | 0.6316 / 0.7059 / 0.6667 | Small n=17 |
| `cotton/curl_virus` | 26 | 0.0000 / **0.0000** / 0.0000 | 0.1429 / **0.0385** / 0.0606 | Severe camera-day collapse |
| `cotton/fusarium_wilt` | 37 | 1.0000 / 0.4595 / 0.6296 | 1.0000 / 0.3514 / 0.5200 | **No unseen test** |
| `cotton/healthy` | 127 | 0.8627 / 0.3465 / 0.4944 | 0.9630 / 0.2047 / 0.3377 | — |
| `cotton/herbicide_growth_damage` | **0** | — | — | **MISSING VAL & UNSEEN** |
| `cotton/leaf_hopper_jassids` | 148 | 0.7333 / **0.1486** / 0.2472 | 0.5000 / **0.0541** / 0.0976 | Severe camera-day drop; **no unseen** |
| `cotton/leaf_reddening` | 184 | 0.9500 / **0.1033** / 0.1863 | 0.8000 / **0.0435** / 0.0825 | Severe camera-day drop; **no unseen** |
| `cotton/leaf_variegation` | **0** | — | — | **MISSING VAL & UNSEEN** |
| `cotton/verticillium_wilt` | 20 | 0.4167 / 1.0000 / 0.5882 | 0.7917 / 0.9500 / 0.8636 | **No unseen test** |
| `groundnut/alternaria_leaf_spot` | **0** | — | — | **MISSING VAL & UNSEEN** |
| `groundnut/early_leaf_spot` | 117 | 0.3333 / 0.3932 / 0.3608 | 0.3491 / 0.3162 / 0.3318 | — |
| `groundnut/healthy` | 151 | 0.5096 / 0.8808 / 0.6456 | 0.4613 / 0.9073 / 0.6116 | — |
| `groundnut/late_leaf_spot` | 97 | 0.8679 / 0.9485 / 0.9064 | 0.8611 / 0.9588 / 0.9073 | — |
| `groundnut/nutrition_deficiency` | 28 | 0.6667 / **0.0714** / 0.1290 | 0.6667 / **0.1429** / 0.2353 | **No unseen test** |
| `groundnut/rust` | **0** | — | — | **MISSING VAL** |

Full per-class CSVs and 16×16 confusion matrices are saved in each run directory under `D:\SmartCropHealth_X3_Runs\stage1\`.

---

## 4. Technical Diagnosis & Architecture Recommendation

1. **Severe overfitting on both architectures:** Training accuracy reaches **99.2%–99.8%** on every run while validation loss deteriorates sharply after Epoch 2–3 (`X3-A_full`: `2.05` → `2.56`; `X3-R18_full`: `2.13` → `3.64`; `X3-R18_D2`: `2.99` → `4.37`).
2. **Massive source/camera-day domain shift:**
   - `cotton/bacterial_blight` collapses to **0.0%–0.8% recall** across collections in BOTH directions (`Ripon ↔ SAR-CLD`).
   - SAR-CLD camera-day `val` severely exposes shortcut learning on `curl_virus` (**0.0% / 3.9%**), `leaf_reddening` (**10.3% / 4.4%**), and `leaf_hopper_jassids` (**14.9% / 5.4%**).
3. **Architecture choice for Stage 2/3:** **`efficientnet_b0` (X3-A)** is the stronger baseline:
   - Higher `full` val macro F1 (**`0.4508`** vs `0.4405`), much lower val loss (**`2.5605`** vs `3.6361`), higher `D2` dev-test macro F1 (**`0.4912`** vs `0.4508`), higher mean recall on both `D1` and `D2`, and **2.7× smaller checkpoints** (`15.63 MB` vs `42.74 MB`).
   - `resnet18` (`X3-R18`) was only slightly faster (`89.4 min` vs `98.8 min` total) and used ~half the VRAM (`712 MB` vs `1,496 MB`), but overfit harder (`val_loss` up to `4.37`).
4. **Honest limits:** All metrics above are on development splits (`val` / `dev_test`) with **unverified publisher labels**, **0 Gujarat field photos**, and **4 classes missing `val`**. Do not interpret these as farm-ready accuracy.

---

*STOP CONDITION REACHED: Stage 1 complete. Waiting for explicit approval before any additional seeds, Stage 2, ablations, calibration, locked-test evaluation, or deployment.*

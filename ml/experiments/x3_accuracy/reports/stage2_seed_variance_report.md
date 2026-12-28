# Stage 2 — EfficientNet-B0 (`X3-A`) Seed Variance Report (Seeds 42, 43, 44)

**Generated:** 2026-12-28  
**Runs covered:**
- **Seed 42** (Stage 1 baseline, preserved read-only): `D:\SmartCropHealth_X3_Runs\stage1\X3-A_{D1,D2}_seed42\`
- **Seeds 43 & 44** (Stage 2 runs): `D:\SmartCropHealth_X3_Runs\stage2\X3-A_{D1,D2}_seed{43,44}\`

**Configuration:** Identical across all 6 runs — `efficientnet_b0`, ImageNet pretrained weights, `x3_pre_1`, `head_epochs=3` (`lr=1e-3`) + `fine_tune_epochs=9` (`lr=2e-4`), `AdamW` (`wd=1e-4`), cosine schedule, FP32 only (`mixed_precision=False`), `batch_size=16`, `num_workers=0`, `cache_gb=0`. Only the random seed changed.  
**Locked test sets accessed:** **NO**  
**Stage 1 / existing V1/V2/X0/X1/X2 artifacts modified:** **NO**

---

## 1. Combined X3 Plan Selection Score (Noise Floor)

*New-collection score = mean recall over the 4 `dev_test` classes, averaged across `D1` and `D2`:*

| Seed | `D1` Mean Recall | `D2` Mean Recall | Combined `(D1 + D2) / 2` |
|---:|---:|---:|---:|
| **42** *(Stage 1)* | 0.2369 | 0.4238 | **0.3304** |
| **43** *(Stage 2)* | 0.2993 | 0.3645 | **0.3319** |
| **44** *(Stage 2)* | 0.2746 | 0.4416 | **0.3581** |
| **Mean ± SD (n=3)** | **0.2703 ± 0.0314** | **0.4100 ± 0.0404** | **0.3401 ± 0.0156** |

> **Implication for Stage 3 ablations:** The baseline combined seed standard deviation is **`±0.0156`** (range `0.3304`–`0.3581`, spread `0.0277`). Following the X3 plan rule, any future ablation should beat **`0.3401`** by **more than `0.0277` AND at least `0.03`** (i.e., **≥ `0.3701`**) to count as a real improvement beyond seed noise.

---

## 2. Fold-Level Summary (Mean ± SD, Seeds 42 / 43 / 44)

### Fold `D1` (`train=2,345`, `val=488` [9 cls], `dev_test=882` [4 cls])

| Metric | Seed 42 | Seed 43 | Seed 44 | Mean ± SD | Range |
|---|---:|---:|---:|---:|---|
| `val` loss | 1.3044 | 1.3904 | 1.4425 | **1.3791 ± 0.0697** | 1.3044 – 1.4425 |
| `val` accuracy | 0.7090 | 0.6885 | 0.6824 | **0.6933 ± 0.0139** | 0.6824 – 0.7090 |
| `val` macro F1 | 0.6633 | 0.6676 | 0.6308 | **0.6539 ± 0.0201** | 0.6308 – 0.6676 |
| `dev_test` loss | 4.4947 | 3.4106 | 3.7572 | **3.8875 ± 0.5537** | 3.4106 – 4.4947 |
| `dev_test` raw accuracy | 0.1814 | 0.2472 | 0.2313 | **0.2200 ± 0.0343** | 0.1814 – 0.2472 |
| `dev_test` raw macro F1 | 0.3128 | 0.3636 | 0.3551 | **0.3438 ± 0.0272** | 0.3128 – 0.3636 |
| `dev_test` raw mean recall | 0.2369 | 0.2993 | 0.2746 | **0.2703 ± 0.0314** | 0.2369 – 0.2993 |
| `dev_test` cross-crop rate | 23.6% | 27.6% | 24.8% | **25.3% ± 2.0%** | 23.6% – 27.6% |
| `dev_test` **crop-sliced** macro F1 *(43,44)* | — | 0.4374 | 0.4140 | **0.4257 ± 0.0165** | 0.4140 – 0.4374 |
| `dev_test` **crop-sliced** accuracy *(43,44)* | — | 0.2812 | 0.2608 | **0.2710 ± 0.0144** | 0.2608 – 0.2812 |

### Fold `D2` (`train=1,969`, `val=476` [4 cls, 0 groundnut], `dev_test=944` [4 cls])

| Metric | Seed 42 | Seed 43 | Seed 44 | Mean ± SD | Range |
|---|---:|---:|---:|---:|---|
| `val` loss | 2.5756 | 3.0416 | 2.9334 | **2.8502 ± 0.2439** | 2.5756 – 3.0416 |
| `val` accuracy | 0.3151 | 0.1870 | 0.2647 | **0.2556 ± 0.0645** | 0.1870 – 0.3151 |
| `val` macro F1 | 0.3626 | 0.2707 | 0.3589 | **0.3307 ± 0.0520** | 0.2707 – 0.3626 |
| `dev_test` loss | 1.9486 | 2.5624 | 2.2459 | **2.2523 ± 0.3070** | 1.9486 – 2.5624 |
| `dev_test` raw accuracy | 0.4936 | 0.4587 | 0.4947 | **0.4823 ± 0.0205** | 0.4587 – 0.4947 |
| `dev_test` raw macro F1 | 0.4912 | 0.4368 | 0.5177 | **0.4819 ± 0.0412** | 0.4368 – 0.5177 |
| `dev_test` raw mean recall | 0.4238 | 0.3645 | 0.4416 | **0.4100 ± 0.0404** | 0.3645 – 0.4416 |
| `dev_test` cross-crop rate | 6.6% | 17.7% | 7.5% | **10.6% ± 6.2%** | 6.6% – 17.7% |
| `dev_test` **crop-sliced** macro F1 *(43,44)* | — | 0.4478 | 0.5296 | **0.4887 ± 0.0578** | 0.4478 – 0.5296 |
| `dev_test` **crop-sliced** accuracy *(43,44)* | — | 0.5159 | 0.5254 | **0.5207 ± 0.0067** | 0.5159 – 0.5254 |

---

## 3. Per-Class Raw `dev_test` Variability (Seeds 42, 43, 44)

| Fold | Class (`dev_test`) | Support | Recall Mean ± SD (min–max) | F1 Mean ± SD (min–max) |
|---|---|---:|---|---|
| **D1** | `cotton/bacterial_blight` | 201 | **0.0066 ± 0.0076** *(0.0000–0.0149)* | **0.0130 ± 0.0148** *(0.0000–0.0291)* |
| **D1** | `cotton/healthy` | 229 | **0.2547 ± 0.0406** *(0.2096–0.2882)* | **0.3909 ± 0.0555** *(0.3276–0.4314)* |
| **D1** | `groundnut/healthy` | 332 | **0.1697 ± 0.0812** *(0.0813–0.2410)* | **0.2486 ± 0.1176** *(0.1213–0.3532)* |
| **D1** | `groundnut/rust` | 120 | **0.6500 ± 0.0795** *(0.6000–0.7417)* | **0.7230 ± 0.0380** *(0.6887–0.7639)* |
| **D2** | `cotton/bacterial_blight` | 125 | **0.0000 ± 0.0000** *(0.0000–0.0000)* | **0.0000 ± 0.0000** *(0.0000–0.0000)* |
| **D2** | `cotton/healthy` | 20 | **0.4333 ± 0.1258** *(0.3000–0.5500)* | **0.5973 ± 0.1257** *(0.4615–0.7097)* |
| **D2** | `groundnut/healthy` | 573 | **0.5014 ± 0.0231** *(0.4764–0.5218)* | **0.6593 ± 0.0171** *(0.6401–0.6727)* |
| **D2** | `groundnut/rust` | 226 | **0.7050 ± 0.0301** *(0.6814–0.7389)* | **0.6711 ± 0.0225** *(0.6457–0.6886)* |

> **Critical systematic failure (not seed luck):** Across all 6 runs (3 seeds × 2 folds), `cotton/bacterial_blight` cross-collection recall is essentially **zero**: **`0.66% ± 0.76%`** on `D1` and **`0.00% ± 0.00%`** on `D2`.

---

## 4. Source-Aware Breakdown (`dev_test`, Seeds 43 & 44)

| Fold | Source (`dev_test`) | Photos | Seed 43 (Raw / Crop-Sliced Macro F1) | Seed 44 (Raw / Crop-Sliced Macro F1) |
|---|---|---:|---|---|
| **D1** | `groundnut_mendeley_1720` | 452 | 0.6186 / 0.6186 | 0.5325 / 0.5325 |
| **D1** | `mendeley_sar_cld_2024` | 430 | **0.1687 / 0.2562** | **0.2302 / 0.2956** |
| **D2** | `groundnut_mendeley_10361` | 799 | 0.6429 / 0.6648 | 0.6806 / 0.7043 |
| **D2** | `mendeley_cotton_ripon` | 145 | **0.2308 / 0.2308** | **0.3548 / 0.3548** |

**Pattern:** Cross-collection cotton transfer (`SAR-CLD ↔ Ripon`) is far worse (`0.17–0.35` F1) than groundnut transfer (`10361 ↔ 1720`, `0.53–0.70` F1). This aligns with the Phase 1 audit finding that `10361` and `1720` share **710 visually similar pairs** (optimistic groundnut transfer), whereas `SAR-CLD` and `Ripon` share only **29**.

---

## 5. Runtime & Resource Usage

| Run | Runtime | Peak VRAM | Min RAM Free | Max GPU Temp | Ckpt Size | Status |
|---|---:|---:|---:|---:|---:|---|
| `X3-A_D1_seed42` | 13.79 min | 1,496.4 MB | 0.64 GB | 54 °C | 15.63 MB | `FINISHED` |
| `X3-A_D1_seed43` | 16.70 min | 1,496.4 MB | 0.33 GB | 58 °C | 15.63 MB | `FINISHED` |
| `X3-A_D1_seed44` | 13.85 min | 1,496.4 MB | 0.87 GB | 62 °C | 15.63 MB | `FINISHED` *(2nd attempt after RAM abort)* |
| `X3-A_D2_seed42` | 36.95 min | 1,496.4 MB | 0.36 GB | 64 °C | 15.63 MB | `FINISHED` |
| `X3-A_D2_seed43` | ~38 min active *(134.98 min wall incl. sleep)* | 1,496.4 MB | 0.41 GB | 56 °C | 15.63 MB | `FINISHED` |
| `X3-A_D2_seed44` | 31.65 min | 1,496.4 MB | 0.39 GB | 60 °C | 15.63 MB | `FINISHED` |

*Note on Ep 1–12 trajectory across all 3 seeds:* Both `D1` and `D2` hit their lowest `val_loss` in **Ep 2–4** (head-only or 1st fine-tune epoch) and overfit to **99.2%–99.8% train accuracy** by Ep 12 on every single seed.

---

## 6. Key Limitations

- Development folds (`D1`/`D2`) evaluate only **4 of 16 classes** on `dev_test`.
- All labels remain **unverified publisher labels**.
- **0 Gujarat field photos** exist in any split.
- `10361 ↔ 1720` groundnut transfer is optimistic due to 710 visually similar pairs.

---

*STRICT STOP: Stage 2 complete (all 6 baseline seed runs finished: seeds 42, 43, 44 × D1, D2). No Stage 3 ablations, locked-test access, or deployment started. Waiting for separate approval.*

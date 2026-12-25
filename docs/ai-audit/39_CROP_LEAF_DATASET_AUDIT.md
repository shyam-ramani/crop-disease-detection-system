# E5-B2 Dataset Audit: Crop / Leaf Identification Gate

**Date:** 2026-12-21  
**Scope:** Audit of all datasets on disk for Layer 2 (`cotton_leaf`, `groundnut_leaf`, `other_crop_leaf`, `non_plant`, `uncertain`)  
**Status:** Audit Only — No datasets, manifests, or checkpoints modified.

---

## 1. Available Datasets on Disk (Verified Counts & Sources)

| Target Layer 2 Class | Dataset ID | Source / License | Total on Disk | Clean / Usable Pool | Top Resolutions | Field vs. Lab |
| :--- | :--- | :--- | ---: | ---: | :--- | :--- |
| `cotton_leaf` | `cotton_mendeley_sar_cld_2024` | Mendeley v2 (`CC BY 4.0`) | 9,137 | 3,251 (E1 deduplicated originals across both Cotton sources) | `800x800` | Mixed field/controlled |
| `cotton_leaf` | `cotton_mendeley_ripon` | Mendeley v1 (`CC BY 4.0`) | 6,336 | *(included in 3,251 E1 pool)* | `256x256`, `700x700` | Controlled/field |
| `groundnut_leaf` | `groundnut_mendeley_1720` | Mendeley v1 (`CC BY 4.0`) | 1,720 | 4,753 (E1 deduplicated originals across both Groundnut sources) | `4624x3472` | Real field (West Bengal) |
| `groundnut_leaf` | `groundnut_mendeley_10361` | Mendeley v3 (`CC BY 4.0`) | 13,418 | *(3,058 raw in E1 pool; 10,360 augmented excluded)* | `1200x800` (raw), `256x256` (aug) | Field/cropped |
| `other_crop_leaf` | `chilli_mendeley` | Mendeley v2 (`CC BY 4.0`) | 13,983 | ~4,661 (`resized_raw_images`; `cropped` + `cropped_resized` are derivatives) | `256x256`, `2438x1378` | Field + cropped derivatives |
| `other_crop_leaf` | `chilli_kaggle` | Kaggle v1 (`CC0` stated, no LICENSE file) | 6,755 | Exclude by default (unbundled license) | `1000x1000`, `259x194` | Mixed web/field |
| `other_crop_leaf` | `chilli_preexisting_loose` | Local duplicate of `chilli_mendeley` | 13,983 | **0** (100% redundant copy — exclude) | `256x256` | Duplicate |
| `other_crop_leaf` | `wheat_mendeley_leaf` | Mendeley v1 (`CC BY 4.0`) | 407 | 407 | `6000x4000` | Real field (Ethiopia) |
| `other_crop_leaf` | `wheat_mendeley_nitrogen_leaf_rust` | Mendeley v1 (`CC BY 4.0`) | 1,459 | 1,459 | `3024x2016`, `3024x4032` | Real field (IARI India) |
| `other_crop_leaf` | `tomato_mendeley_real_world` | Mendeley v1 (`CC BY 4.0`) | 1,030 | 1,030 | `4640x3472`, `4128x3096` | Real field |
| `other_crop_leaf` | `tomato_mendeley_khan` | Mendeley v1 (`CC BY 4.0`) | 106 | 106 | `3024x4032`, `4608x3456` | Real field |
| `other_crop_leaf` | `plantdoc` | GitHub (`CC BY 4.0`, `LICENSE.txt` verified) | 2,485 | ~2,200–2,350 (after excluding `Bell_pepper` if needed & deduplicating) | `1600x1200`, `1024x768`, varied | Web-scraped field/cluttered |
| `non_plant` | *(none on disk)* | — | **0** | **0** | — | Missing |

---

## 2. PlantDoc Directory & Label Verification

Inspection of `ml/datasets/raw/plantdoc/{train,test}` confirms:
- **Actual folders on disk:** `28` class folders in `train/` and `27` class folders in `test/` (`Tomato two spotted spider mites leaf` has `2` images in `train/` and `0` in `test/`).
- **Windows extraction gaps:** `2,485` images extracted on Windows vs `2,578` in `git HEAD` and `2,598` claimed in README (`87` `?`-named files + `6` case-colliding files skipped by NTFS).
- **Crop diversity & noise:** Covers 13+ plant species (Apple, Bell Pepper, Blueberry, Cherry, Corn, Grape, Peach, Potato, Raspberry, Soybean, Squash, Strawberry, Tomato). Many PlantDoc images are web-scraped with multi-leaf clusters, hands, text overlays, or noisy backgrounds. **Do not** assume every PlantDoc image is a clean single-leaf crop; manual spot-checking or excluding `Bell_pepper` (which visually overlaps with Chilli) is required when forming `other_crop_leaf`.

---

## 3. Duplicate, Overlap & Balance Assessment

1. **Intra-Dataset Derivatives:**
   - `chilli_mendeley` contains three archives (`cropped/`, `cropped_resized/`, `resized_raw_images/`) derived from the same underlying photographs, plus `chilli_preexisting_loose` (a 100% duplicate). **Only `resized_raw_images/`** (further grouped by SHA-256 and `dHash <= 5`) should enter `other_crop_leaf`.
   - `groundnut_mendeley_10361` contains 10,360 augmented/cropped copies of 3,058 raw images; E1 already isolated the clean raw pool (`4,753` total Groundnut originals across both Groundnut datasets).
2. **Cotton & Groundnut E1 Split Preservation:**
   - Cotton (`train=2,275`, `val=490`, `test=486`) and Groundnut (`train=3,326`, `val=712`, `test=715`) already have `dup_group_id`-isolated splits. Layer 2 **must inherit E1's exact `train`/`val`/`test` membership** for Cotton and Groundnut so no Cotton/Groundnut `test/` image ever enters Layer 2 training or validation.
3. **Class Imbalance & Source Diversity:**
   - Without subsampling/weighting, `chilli_mendeley` and `other_crop_leaf` (~8,000+ images across 7+ sources) would outnumber Cotton (`3,251`, 2 sources) and Groundnut (`4,753`, 2 sources). Balanced sampling by `(crop, source_dataset)` is mandatory.
   - **Limitation:** Cotton and Groundnut each only have **2 source datasets** on disk, meaning source diversity for the two target crops is narrower than for `other_crop_leaf` (7 sources).

---

## 4. Non-Plant Dataset Requirements (`>= 200` Minimum, Assessment of Sufficiency)

- **Current state:** `0` non-plant images on disk.
- **Minimum requirement:** At least **200** licensed (`CC0` / `CC BY 4.0`) non-plant images, with recorded `source_url`, `license`, `category`, `sha256`, `dhash_hex`, and source-isolated `train`/`val`/`test` splits.
- **Sufficiency Assessment:** **200 images is NOT sufficient as an automatic pass.** With 200 total images split across `train`/`val`/`test` (e.g., ~100 train, 50 val, 50 test), a 50-image test set has a ±10–14% 95% confidence interval on false acceptance rate and cannot cover real-world failure diversity (soil, hands, tools, sky, indoor backgrounds, insects, bark, paper).
  - **Recommended Target:** **>= 600 non-plant images** (`>= 300` train, `>= 150` val, `>= 150` test across >= 4 distinct domain categories and independent sources), treating `200` only as an initial smoke-test floor if sourcing is constrained.

---

## 5. Dataset Readiness Verdict: **CONDITIONAL GO**

- **Ready (`cotton_leaf`, `groundnut_leaf`, `other_crop_leaf`):** Yes — sufficient `CC BY 4.0` images exist on disk (`3,251` Cotton, `4,753` Groundnut, `~7,500+` clean `other_crop_leaf` across Chilli, Wheat, Tomato, and PlantDoc).
- **Blocked (`non_plant`):** `0` images on disk. Layer 2 training/evaluation for the 4-way gate (`cotton_leaf`, `groundnut_leaf`, `other_crop_leaf`, `non_plant`) is **blocked on curating licensed `non_plant` images** (minimum `200`, recommended `600+`).

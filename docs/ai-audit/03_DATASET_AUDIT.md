# 03 — Dataset Audit (Cotton & Groundnut + Local Raw Inventory)

> **Status:** Verified directly from `ml/datasets/reports/*.md` and `ml/datasets/reports/*.csv`. Missing facts are marked `UNKNOWN`.

## 1. Datasets Used to Train the Current Production Models

### A. Cotton (`cotton_efficientnet_b0`)
Combined from **two public Mendeley Data CC BY 4.0 datasets** (originals only; upstream pre-augmented folders excluded from val/test):

| Property | `mendeley_sar_cld_2024` | `mendeley_cotton_ripon` |
| --- | --- | --- |
| Full Name | SAR-CLD-2024: A Comprehensive Dataset for Cotton Leaf Disease Detection | Cotton Leaf Image Dataset for Disease Classification |
| Source / DOI | Mendeley `10.17632/b3jy2p6k8w.2` | Mendeley `10.17632/t9hgvk2h9p.1` |
| URL | https://data.mendeley.com/datasets/b3jy2p6k8w/2 | https://data.mendeley.com/datasets/t9hgvk2h9p/1 |
| Authors | Bishshash, Nirob, Shikder, Sarower (2024) | Ripon, Gani, Niha, Rahat, Toufiq, Maisha, Ahmed (2025) |
| License | **CC BY 4.0** (attribution required) | **CC BY 4.0** (attribution required) |
| Collection Site | National Cotton Research Institute, Gazipur, Bangladesh | **UNKNOWN** (not documented on disk) |
| Original Images Used | `2,137` (`800×800` JPG) | `1,373` (`700×700` PNG) |
| Pre-Augmented Excluded | `7,000` | `4,963` (`256×256`) |
| Corrupted Images | `0` | `0` |

**Combined Cotton Preprocessing & Split (`ml/datasets/reports/split-summary.md`, `preprocessing-report.md`):**
- Raw originals inspected: `3,510`
- Exact SHA-256 duplicates excluded: **`229`** (including cross-class duplicates — see leakage notes below!)
- Deduplicated originals: **`3,281`**
- Split: **70% / 15% / 15% group-stratified** (near-duplicates grouped via `dup_group_id`)
  - **Train:** `2,296` originals + `2,296` offline 1× augmented = **`4,592`**
  - **Validation:** **`493`** originals (`0` augmented)
  - **Test:** **`492`** originals (`0` augmented)

#### Cotton Per-Class Counts (`preprocessing-class-distribution.csv`)
| Unified Class | Train (Orig) | Train (Aug) | Train Total | Val | Test | Total Orig |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `alternaria_leaf_spot` | 121 | 121 | 242 | 26 | 26 | 173 |
| `bacterial_blight` | 311 | 311 | 622 | 67 | 67 | 445 |
| `curl_virus` | 302 | 302 | 604 | 65 | 64 | 431 |
| `fusarium_wilt` | 222 | 222 | 444 | 46 | 48 | 316 |
| `healthy` | 297 | 297 | 594 | 65 | 64 | 426 |
| `herbicide_growth_damage` | 196 | 196 | 392 | 42 | 42 | 280 |
| `leaf_hopper_jassids` | 158 | 158 | 316 | 34 | 33 | 225 |
| `leaf_reddening` | 404 | 404 | 808 | 87 | 87 | 578 |
| `leaf_variegation` | 81 | 81 | 162 | 17 | 18 | 116 |
| `verticillium_wilt` | 204 | 204 | 408 | 44 | 43 | 291 |
| **Total** | **2,296** | **2,296** | **4,592** | **493** | **492** | **3,281** |

---

### B. Groundnut (`groundnut_efficientnet_b0`)
Combined from **two public Mendeley Data CC BY 4.0 datasets** (originals only):

| Property | `groundnut_mendeley_10361` (`Raw_Data/`) | `groundnut_mendeley_1720` |
| --- | --- | --- |
| Full Name | Dataset of Groundnut Plant Leaf Images for Classification and Detection | A Novel Groundnut Leaf Dataset for Detection and Classification of Groundnut Leaf Diseases |
| Source / DOI | Mendeley `10.17632/22p2vcbxfk.3` | Mendeley `10.17632/x6x5jkk873.1` |
| URL | https://data.mendeley.com/datasets/22p2vcbxfk/3 | https://data.mendeley.com/datasets/x6x5jkk873/1 |
| Authors | Manvikar, Reddy | Sasmal, Das, Dhal, Saheb, Abu Khurma |
| License | **CC BY 4.0** | **CC BY 4.0** |
| Collection Site | **UNKNOWN** (`Metadata.xlsx` not audited) | West Bengal, India *(as reported by authors; unverified on disk)* |
| Original Images Used | `3,058` (`1200×800` JPG) | `1,720` (`4624×3472` JPG) |
| Pre-Augmented Excluded | `10,360` (`Groundnut_Leaf_dataset/`, ~90.1% `dr_*` Keras augmented) | `0` |
| Corrupted Images | `0` | `0` |

**Combined Groundnut Preprocessing & Split:**
- Raw originals inspected: `4,778`
- Exact SHA-256 duplicates excluded: **`25`**
- Deduplicated originals: **`4,753`**
- Split: **70% / 15% / 15% group-stratified**
  - **Train:** `3,328` originals + `3,328` offline 1× augmented = **`6,656`**
  - **Validation:** **`713`** originals (`0` augmented)
  - **Test:** **`712`** originals (`0` augmented)

#### Groundnut Per-Class Counts (`preprocessing-class-distribution.csv`)
| Unified Class | Train (Orig) | Train (Aug) | Train Total | Val | Test | Total Orig |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `alternaria_leaf_spot` | 315 | 315 | 630 | 67 | 66 | 448 |
| `early_leaf_spot` | 620 | 620 | 1,240 | 133 | 132 | 885 |
| `healthy` | 1,071 | 1,071 | 2,142 | 229 | 229 | 1,529 |
| `late_leaf_spot` | 482 | 482 | 964 | 103 | 104 | 689 |
| `leaf_spot_combined` | 302 | 302 | 604 | 65 | 65 | 432 |
| `nutrition_deficiency` | 230 | 230 | 460 | 49 | 50 | 329 |
| `rosette_virus` | 66 | 66 | 132 | 14 | 15 | 95 |
| `rust` | 242 | 242 | 484 | 53 | 51 | 346 |
| **Total** | **3,328** | **3,328** | **6,656** | **713** | **712** | **4,753** |

## 2. Duplicate & Data Leakage Findings

Per `ml/datasets/reports/leakage-verification.md`:
- **Processed Cotton & Groundnut Splits:**
  - Exact SHA-256 crossing splits: **`0`**
  - Near-duplicate groups (`dup_group_id`) crossing splits: **`0`**
  - Augmented images in `val/` or `test/`: **`0`**
  - Unreadable processed images: **`0`**
- **CRITICAL Upstream Label Noise Discovered (`254` excluded duplicates):**
  - `mendeley_sar_cld_2024`: Several identical images were labeled **both** `Healthy Leaf` and `Curl Virus` (e.g., `HL00085.jpg` == `CV00018.jpg`).
  - `mendeley_cotton_ripon`: Several identical images were labeled **both** `Fusarium Wilt` and `Bacterial Blight` (e.g., `fusarium_(261).png` == `bacterial_(130).png`).
  - *Implication:* Upstream Mendeley datasets contain mislabeled originals. Excluding duplicates removed exact conflicts, but **non-duplicate mislabeled images may still exist**.

## 3. Environment & Realism Assessment

- **Field vs. Controlled:** Both Cotton and Groundnut datasets contain field/semi-field photographs collected via cameras/smartphones in South Asia (Bangladesh and India). However, **no independent external field test set exists** outside these Mendeley collections.
- **Geographic / Variety Coverage:** Narrow — limited to South Asian cultivars and imaging setups. Global generalization (Africa, Americas, Europe, East Asia) is **unverified**.
- **License Compliance:** All four training datasets are **CC BY 4.0**, permitting commercial and research use **with proper author attribution**.

## 4. Other Local Raw Datasets on Disk (Not Used in Current Models)

Per `ml/datasets/reports/ALL_CROPS_DATASET_STATUS.md` (56,836 unique images total on disk, excluding 13,983 redundant copy `chilli_preexisting_loose`):
- **Chilli:** `chilli_mendeley` (`2,464` originals, CC BY 4.0) + `chilli_kaggle` (`6,755` mixed, **264 exact train/test leaks**, no bundled license file).
- **Wheat:** `wheat_mendeley_nitrogen_leaf_rust` (`1,459`, IARI India, CC BY 4.0, 1 exact val/test leak) + `wheat_mendeley_leaf` (`407`, Ethiopia, CC BY 4.0).
- **Tomato:** `mendeley_tomato_real_world` (`1,030` YOLO detection JPGs, CC BY 4.0) + `mendeley_tomato_khan` (`106` field JPGs, CC BY 4.0).
- **Multi-crop:** `plantdoc` (`2,485` extracted on Windows, CC BY 4.0, `87` `?`-named + `6` case-colliding skipped, contains cross-split leaks).

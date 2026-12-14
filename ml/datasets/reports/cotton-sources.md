# Cotton Leaf Disease Dataset Sources & Verification Report

This document records the candidate evaluation, provenance, licensing, citation, archive metadata, and verified disk inventory for the Cotton datasets stored under `ml/datasets/raw/cotton/`.

---

## Candidate Datasets Investigated (4)

| Candidate | Source / DOI | License | Archive Size | Evaluation & Selection |
| --- | --- | --- | ---: | --- |
| **SAR-CLD-2024: A Comprehensive Dataset for Cotton Leaf Disease Detection** | Mendeley `10.17632/b3jy2p6k8w.2` | CC BY 4.0 | ~1.46 GiB | **SELECTED** (`2,137` original field images cleanly separated from `7,000` augmented) |
| **Cotton Leaf Image Dataset for Disease Classification (Ripon et al.)** | Mendeley `10.17632/t9hgvk2h9p.1` | CC BY 4.0 | ~401 MiB | **SELECTED** (`1,373` original `700×700` images cleanly separated from `4,963` augmented) |
| Cotton Leaf Dataset (Bhagya Patil) | Mendeley `10.17632/6hm6pc3y43.2` | CC BY 4.0 | ~1.18 GiB | Rejected (only `132` images total) |
| A Dataset of Cotton Leaf Images for Disease Detection and Classification (Azeem Ayaz) | Mendeley `10.17632/6b2wxbs9cv.2` | CC BY 4.0 | ~1.10 GiB | Rejected (heavily pre-augmented `*_aug*.jpg` mixed without original split) |

---

## Dataset 1 — `mendeley_sar_cld_2024`

### Published Information
- **Dataset Name:** SAR-CLD-2024: A Comprehensive Dataset for Cotton Leaf Disease Detection
- **Official Mendeley URL:** https://data.mendeley.com/datasets/b3jy2p6k8w/2
- **Download API URL:** https://data.mendeley.com/public-api/zip/b3jy2p6k8w/download/2
- **DOI:** `10.17632/b3jy2p6k8w.2`
- **Version:** 2
- **Authors:** Prayma Bishshash, Md Asraful Sharker Nirob, Md. Habibur Shikder, Afjal Sarower
- **License:** CC BY 4.0 (Creative Commons Attribution 4.0 International — verified via Mendeley API)
- **Published Counts:** `2,137` original `.jpg` images + `7,000` augmented images across `7` classes (collected at National Cotton Research Institute, Gazipur, Bangladesh)

### Verified Disk Information
- **Download Status:** Downloaded & extracted (`0` errors)
- **Archive Path:** `ml/datasets/raw/cotton/mendeley_sar_cld_2024/archives/b3jy2p6k8w_v2.zip` (unpacks `Original Dataset.zip`: `270,591,498` bytes and `Augmented Dataset.zip`: `1,298,312,327` bytes)
- **Extracted Path:** `ml/datasets/raw/cotton/mendeley_sar_cld_2024/extracted/` (`Original_Dataset/` and `Augmented_Dataset/`)
- **Archive Size:** `1,568,238,230` bytes (~1.46 GiB)
- **Extracted Size:** `1,599,769,476` bytes (~1.49 GiB)
- **Actual Image Count:** **`9,137`** `.jpg` images (`RGB`, `0` corrupted, `0` empty folders) — exact match (`2,137` original + `7,000` augmented)
- **Original Splits:** None (must split `Original_Dataset/` cleanly before training)
- **Image Dimensions:** All `9,137` images are **`800 × 800`**
- **Discrepancies:** None (`2,137` original + `7,000` augmented match published figures). Note folder spelling `Leaf Redding` in upstream dataset.

### Class-Wise Image Counts (Verified on Disk)
| Class Folder | Original Images | Augmented Images | Total |
| --- | ---: | ---: | ---: |
| `Bacterial Blight` | 250 | 1,000 | 1,250 |
| `Curl Virus` | 431 | 1,000 | 1,431 |
| `Healthy Leaf` | 257 | 1,000 | 1,257 |
| `Herbicide Growth Damage` *(abiotic stress)* | 280 | 1,000 | 1,280 |
| `Leaf Hopper Jassids` *(pest)* | 225 | 1,000 | 1,225 |
| `Leaf Redding` | 578 | 1,000 | 1,578 |
| `Leaf Variegation` | 116 | 1,000 | 1,116 |
| **Total** | **2,137** | **7,000** | **9,137** |

### Attribution & Citation
> Bishshash, Prayma; Nirob, Md Asraful Sharker; Shikder, Md. Habibur; Sarower, Afjal (2024), "SAR-CLD-2024: A Comprehensive Dataset for Cotton Leaf Disease Detection", Mendeley Data, V2, doi: `10.17632/b3jy2p6k8w.2` (CC BY 4.0).

---

## Dataset 2 — `mendeley_cotton_ripon`

### Published Information
- **Dataset Name:** Cotton Leaf Image Dataset for Disease Classification
- **Official Mendeley URL:** https://data.mendeley.com/datasets/t9hgvk2h9p/1
- **Download API URL:** https://data.mendeley.com/public-api/zip/t9hgvk2h9p/download/1
- **DOI:** `10.17632/t9hgvk2h9p.1`
- **Version:** 1
- **Authors:** Shamim Ripon, Raiyan Gani, Nazratan Mazumder Niha, Wasimul Bari Rahat, Shafaeat Hasan Toufiq, Mushfida Ferdous Maisha, Jubaer Ahmed
- **License:** CC BY 4.0 (Creative Commons Attribution 4.0 International — verified via Mendeley API)

### Verified Disk Information
- **Download Status:** Downloaded & extracted (`0` errors)
- **Archive Path:** `ml/datasets/raw/cotton/mendeley_cotton_ripon/archives/t9hgvk2h9p_v1.zip` (unpacks `Cotton_Original_Dataset.zip` and `Cotton_Augmented_Dataset.zip`)
- **Extracted Path:** `ml/datasets/raw/cotton/mendeley_cotton_ripon/extracted/` (`Cotton_Original_Dataset/` and `Cotton_Augmented_Dataset/`)
- **Archive Size:** `420,747,331` bytes (~401.26 MiB)
- **Extracted Size:** `420,245,710` bytes (~400.78 MiB)
- **Actual Image Count:** **`6,336`** `.png` images (`RGB`, `0` corrupted, `0` empty folders) — `1,373` original + `4,963` augmented
- **Original Splits:** None
- **Image Dimensions:**
  - `Cotton_Original_Dataset`: all `1,373` images are **`700 × 700`**
  - `Cotton_Augmented_Dataset`: all `4,963` images are **`256 × 256`**

### Class-Wise Image Counts (Verified on Disk)
| Class | Original (`700×700`) | Augmented (`256×256`) | Total |
| --- | ---: | ---: | ---: |
| `Alternaria Leaf Spot` | 173 | 987 | 1,160 |
| `Bacterial Blight` | 218 | 1,027 | 1,245 |
| `Fusarium Wilt` | 337 | 957 | 1,294 |
| `Healthy Leaf` | 333 | 1,015 | 1,348 |
| `Verticillium Wilt` | 312 | 977 | 1,289 |
| **Total** | **1,373** | **4,963** | **6,336** |

### Attribution & Citation
> Ripon, Shamim; Gani, Raiyan; Niha, Nazratan Mazumder; Rahat, Wasimul Bari; Toufiq, Shafaeat Hasan; Maisha, Mushfida Ferdous; Ahmed, Jubaer (2025), "Cotton Leaf Image Dataset for Disease Classification", Mendeley Data, V1, doi: `10.17632/t9hgvk2h9p.1` (CC BY 4.0).

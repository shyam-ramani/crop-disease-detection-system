# Wheat Disease Dataset Sources & Verification Report

This document records the provenance, licensing, citation, archive metadata, and verified disk inventory for the two Wheat disease datasets stored under `ml/datasets/raw/wheat/`.

---

## Dataset 1 — Wheat Leaf Dataset (`mendeley_wheat_leaf`)

### Published Information
- **Dataset Name:** Wheat Leaf Dataset
- **Official Mendeley URL:** https://data.mendeley.com/datasets/wgd66f8n6h/1
- **Download API URL:** https://data.mendeley.com/public-api/zip/wgd66f8n6h/download/1
- **DOI:** `10.17632/wgd66f8n6h.1`
- **Author:** Hawi Getachew
- **Version:** 1
- **License:** CC BY 4.0 (Creative Commons Attribution 4.0 International)
- **Collection Location:** Holeta wheat farm, Ethiopia *(reported by author; field metadata unverified on disk)*
- **Published Counts:** `407` images total (`Stripe Rust`: `208`, `Healthy`: `102`, `Septoria`: `97`) in `wheat_leaf.rar` (~1.41 GB)

### Verified Disk Information
- **Download Status:** Downloaded & extracted (`0` errors)
- **Archive Paths:**
  - `ml/datasets/raw/wheat/mendeley_wheat_leaf/archives/wheat_leaf_dataset.zip`
  - `ml/datasets/raw/wheat/mendeley_wheat_leaf/archives/wheat_leaf.rar`
- **Extracted Path:** `ml/datasets/raw/wheat/mendeley_wheat_leaf/extracted/wheat_leaf/`
- **Archive Sizes:**
  - `wheat_leaf_dataset.zip`: `1,512,298,719` bytes (~1.41 GiB)
  - `wheat_leaf.rar`: `1,511,923,897` bytes (~1.41 GiB)
- **Extracted Size:** `1,520,083,674` bytes (~1.42 GiB)
- **Actual Total Image Count:** **`407`** `.jpg` images (exact match to published count)
- **Original Splits:** None (single folder per class)
- **Empty Folders:** **`0`**
- **Corrupted / Unreadable Images:** **`0`** (verified via Pillow `Image.verify()`)
- **Image Dimensions:** `190` unique resolutions; most common is **`6000 × 4000`** (`216` images), with remaining `191` images at varied DSLR/cropped resolutions (e.g., `3999 × 5999`, `3357 × 4725`, `3059 × 4589`)
- **Discrepancies:** None (`407` images and all `3` classes match published figures).

### Class-Wise Image Counts (Verified on Disk)
| Class Folder | Images |
| --- | ---: |
| `wheat_leaf/Healthy` | 102 |
| `wheat_leaf/septoria` | 97 |
| `wheat_leaf/stripe_rust` | 208 |
| **Total** | **407** |

### Attribution & Citation
- **Attribution:** Hawi Getachew, *Wheat Leaf Dataset*, Mendeley Data, V1, DOI: `10.17632/wgd66f8n6h.1` (CC BY 4.0).
- **Suggested Citation:**
  > Getachew, Hawi, "Wheat Leaf Dataset", Mendeley Data, V1, doi: 10.17632/wgd66f8n6h.1. Available at: https://data.mendeley.com/datasets/wgd66f8n6h/1.

---

## Dataset 2 — Wheat Nitrogen Deficiency and Leaf Rust (`mendeley_nitrogen_leaf_rust`)

### Published Information
- **Dataset Name:** Wheat Nitrogen Deficiency and Leaf Rust
- **Official Mendeley URL:** https://data.mendeley.com/datasets/th422bg4yd/1
- **Download API URL:** https://data.mendeley.com/public-api/zip/th422bg4yd/download/1
- **DOI:** `10.17632/th422bg4yd.1`
- **Authors:** Sunny Arya, Biswabiplab Singh
- **Version:** 1
- **License:** CC BY 4.0 (Creative Commons Attribution 4.0 International)
- **Institution / Collection Details:** Indian Agricultural Research Institute (IARI), India; collected during the Rabi season 2019–20 at the IARI field *(reported by authors; field metadata unverified on disk)*
- **Published Counts:** `1,159` images total (`300` control and nitrogen-deficient + `368` leaf rust affected + `491` leaf rust control), pre-split into `train`, `test`, and `val` folders across two sub-datasets (`WheatLeafRust` and `Ndeficient`).

### Verified Disk Information
- **Download Status:** Downloaded & extracted (`0` errors)
- **Archive Paths:**
  - `ml/datasets/raw/wheat/mendeley_nitrogen_leaf_rust/archives/wheat_nitrogen_leaf_rust.zip`
  - `ml/datasets/raw/wheat/mendeley_nitrogen_leaf_rust/archives/WheatLeafRust.zip`
  - `ml/datasets/raw/wheat/mendeley_nitrogen_leaf_rust/archives/Ndeficient.zip`
- **Extracted Paths:**
  - `ml/datasets/raw/wheat/mendeley_nitrogen_leaf_rust/extracted/WheatLeafRust/WheatLeafRust/`
  - `ml/datasets/raw/wheat/mendeley_nitrogen_leaf_rust/extracted/Ndeficient/Ndeficient/`
- **Archive Sizes:**
  - `wheat_nitrogen_leaf_rust.zip`: `535,483,742` bytes (~510.68 MiB)
  - `WheatLeafRust.zip`: `253,660,637` bytes (~241.91 MiB)
  - `Ndeficient.zip`: `281,808,189` bytes (~268.75 MiB)
- **Extracted Size (Total):** `700,550,551` bytes (~668.10 MiB)
- **Actual Total Image Count:** **`1,459`** `.jpg` images (`859` in `WheatLeafRust` + `600` in `Ndeficient`), plus `labels.txt` in each sub-dataset
- **Original Splits Preserved:** Yes (`train/`, `val/`, `test/` in both sub-datasets)
- **Empty Folders:** **`0`**
- **Corrupted / Unreadable Images:** **`0`** (verified via Pillow `Image.verify()` across all `1,459` images)
- **Image Dimensions:**
  - `WheatLeafRust`: all `859` images are **`3024 × 2016`**
  - `Ndeficient`: all `600` images are **`3024 × 4032`**
- **Discrepancies vs. Published Counts:**
  - `WheatLeafRust` matches the published `859` images (`491` `control` + `368` `diseased`).
  - `Ndeficient` contains **`600`** images on disk (`300` `control` + `300` `deficiency`), rather than `300` images total, making the verified combined total **`1,459`** images instead of **`1,159`**.

### Sub-Dataset & Split-Wise Counts (Verified on Disk)

#### `WheatLeafRust` (`859` images)
| Split | `control` | `diseased` | Split Total |
| --- | ---: | ---: | ---: |
| `train` | 343 | 258 | 601 |
| `val` | 74 | 55 | 129 |
| `test` | 74 | 55 | 129 |
| **Total** | **491** | **368** | **859** |

#### `Ndeficient` (`600` images)
| Split | `control` | `deficiency` | Split Total |
| --- | ---: | ---: | ---: |
| `train` | 210 | 210 | 420 |
| `val` | 45 | 45 | 90 |
| `test` | 45 | 45 | 90 |
| **Total** | **300** | **300** | **600** |

### Attribution & Citation
- **Attribution:** Sunny Arya and Biswabiplab Singh, *Wheat Nitrogen Deficiency and Leaf Rust*, Mendeley Data, V1, DOI: `10.17632/th422bg4yd.1` (CC BY 4.0).
- **Suggested Citation:**
  > Arya, Sunny; Singh, Biswabiplab, "Wheat Nitrogen Deficiency and Leaf Rust", Mendeley Data, V1, doi: 10.17632/th422bg4yd.1. Available at: https://data.mendeley.com/datasets/th422bg4yd/1.

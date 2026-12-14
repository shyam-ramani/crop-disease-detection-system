# Tomato Leaf Disease Dataset Sources & Verification Report

This document records the candidate evaluation, provenance, licensing, citation, archive metadata, and verified disk inventory for the Tomato datasets stored under `ml/datasets/raw/tomato/`.

---

## Candidate Datasets Investigated (4)

| Candidate | Source / DOI | License | Archive Size | Evaluation & Selection |
| --- | --- | --- | ---: | --- |
| **Tomato Leaf Image Dataset for Disease Analysis in Real-World Environment** | Mendeley `10.17632/rnbsw72zb5.1` | CC BY 4.0 | ~1.01 GiB | **SELECTED** (high-res real-world field images + YOLO annotations) |
| **Tomato Leaf Dataset (Khan et al.)** | Mendeley `10.17632/rv3kxfv47y.1` | CC BY 4.0 | ~488 MiB | **SELECTED** (original Indian farm field images) |
| Tomato Leaf Disease Classification Dataset (Rachin & Likhon) | Mendeley `10.17632/jttrv2w27r.2` | CC BY 4.0 | ~273 MiB | Rejected (`/zip/` endpoint returned 1,102-byte placeholder; filename typos) |
| Tomato Leaf Dataset (Imtiaz et al.) | Mendeley `10.17632/bpfd9cns5g.2` | CC BY 4.0 | ~46.7 MiB | Rejected (Roboflow-augmented export with duplicate `.rf.*` hashes) |

---

## Dataset 1 — `mendeley_tomato_real_world`

### Published Information
- **Dataset Name:** Tomato Leaf Image Dataset for Disease Analysis in Real-World Environment
- **Official Mendeley URL:** https://data.mendeley.com/datasets/rnbsw72zb5/1
- **Download API URL:** https://data.mendeley.com/public-api/zip/rnbsw72zb5/download/1
- **DOI:** `10.17632/rnbsw72zb5.1`
- **Version:** 1
- **Authors:** Mangsura Kabir Oni, Tabia Tanzin Prama
- **License:** CC BY 4.0 (Creative Commons Attribution 4.0 International — verified via Mendeley API)

### Verified Disk Information
- **Download Status:** Downloaded & extracted (`0` errors)
- **Archive Path:** `ml/datasets/raw/tomato/mendeley_tomato_real_world/archives/rnbsw72zb5_v1.zip` (unpacks `Tomato_Leaves.zip`)
- **Extracted Path:** `ml/datasets/raw/tomato/mendeley_tomato_real_world/extracted/Tomato_Leaves/`
- **Archive Size:** `1,084,548,853` bytes (~1.01 GiB)
- **Extracted Size:** `1,087,609,246` bytes (~1.01 GiB)
- **Actual Image Count:** **`1,030`** `.jpg` images (`RGB`, `0` corrupted, `0` empty folders)
- **Annotation Files:** `1,028` YOLO `.txt` label files under `labels/train/` and `labels/val/` (2 `.jpg` images have no corresponding `.txt` or vice versa — note for cleaning)
- **Original Splits Preserved:**
  - `Images/train`: **`870`** images
  - `Images/val`: **`160`** images
- **Image Dimensions:** `4640 × 3472` (`716` images) and `4128 × 3096` (`314` images)
- **Original vs. Augmented:** Original high-resolution real-world field images (YOLO detection format, binary Healthy vs. Diseased leaf labels).
- **Discrepancies / Notes:** Organized by detection splits (`Images/train`, `Images/val`) rather than classification class folders; needs YOLO-label parsing if used for classification.

### Attribution & Citation
> Oni, Mangsura Kabir; Prama, Tabia Tanzin (2024), "Tomato Leaf Image Dataset for Disease Analysis in Real-World Environment", Mendeley Data, V1, doi: `10.17632/rnbsw72zb5.1` (CC BY 4.0).

---

## Dataset 2 — `mendeley_tomato_khan`

### Published Information
- **Dataset Name:** Tomato Leaf Dataset
- **Official Mendeley URL:** https://data.mendeley.com/datasets/rv3kxfv47y/1
- **Download API URL:** https://data.mendeley.com/public-api/zip/rv3kxfv47y/download/1
- **DOI:** `10.17632/rv3kxfv47y.1`
- **Version:** 1
- **Authors:** Saiqa Khan, Praneet Bomma, Bhumit Adivarekar, Muteullah Mohammed, Meera Narvekar, Makarand Joshi
- **License:** CC BY 4.0 (Creative Commons Attribution 4.0 International — verified via Mendeley API)

### Verified Disk Information
- **Download Status:** Downloaded & extracted via `7z.exe` (`0` errors)
- **Archive Path:** `ml/datasets/raw/tomato/mendeley_tomato_khan/archives/rv3kxfv47y_v1.zip` (contains `Real world data.7z`: `511,675,277` bytes)
- **Extracted Path:** `ml/datasets/raw/tomato/mendeley_tomato_khan/extracted/Real world data/`
- **Archive Size:** `511,733,679` bytes (~488.03 MiB)
- **Extracted Size:** `519,211,629` bytes (~495.16 MiB)
- **Actual Image Count:** **`106`** `.jpg` images (`RGB`, `0` corrupted, `0` empty folders)
- **Original Splits:** None
- **Image Dimensions:** `6` high-resolution mobile/camera dimensions (`3024 × 4032`: 30, `4608 × 3456`: 20, `3456 × 4608`: 19, `3120 × 4160`: 17, `4160 × 3120`: 13, plus 7 others)
- **Original vs. Augmented:** Original real-world farm photographs.
- **Discrepancies / Notes:** Very small (`106` images) with severe class imbalance (`Physiological disorder`: 1, `Insect attack`: 3). Best used as a supplemental test/validation or merged-with-audit source rather than standalone training.

### Class-Wise Image Counts (Verified on Disk)
| Class Folder | Images |
| --- | ---: |
| `Alternaria` | 20 |
| `Alternaria+Leafminer` | 17 |
| `Insect attack` | 3 |
| `Leaf miner` | 65 |
| `Physiological disorder` | 1 |
| **Total** | **106** |

### Attribution & Citation
> Khan, Saiqa; Bomma, Praneet; Adivarekar, Bhumit; Mohammed, Muteullah; Narvekar, Meera; Joshi, Makarand (2020), "Tomato Leaf Dataset", Mendeley Data, V1, doi: `10.17632/rv3kxfv47y.1` (CC BY 4.0).

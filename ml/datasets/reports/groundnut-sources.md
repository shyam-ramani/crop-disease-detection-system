# Groundnut Leaf Disease Dataset Sources & Verification Report

This document records the provenance, licensing, citation, archive metadata, and verified disk inventory for the two Groundnut leaf disease datasets stored under `ml/datasets/raw/groundnut/`.

---

## Dataset 1 — Mendeley 10,361 (`mendeley_10361`)

- **Dataset Name:** Dataset of Groundnut Plant Leaf Images for Classification and Detection
- **Official Mendeley URL:** https://data.mendeley.com/datasets/22p2vcbxfk/3
- **Download API URL:** https://data.mendeley.com/public-api/zip/22p2vcbxfk/download/3
- **DOI:** `10.17632/22p2vcbxfk.3`
- **Version:** 3
- **Authors:** Aishwarya Manvikar, Padmanabha Reddy
- **License:** CC BY 4.0 (Creative Commons Attribution 4.0 International)
- **Download Status:** Downloaded & extracted (`0` errors)
- **Archive Location:** `ml/datasets/raw/groundnut/mendeley_10361/archives/Dataset_of_groundnut_plant_leaf_images_for_classification_and_detection.zip`
- **Extracted Location:** `ml/datasets/raw/groundnut/mendeley_10361/extracted/Dataset of groundnut plant leaf images for classification and detection/`
- **Archive Size:** `925,920,853` bytes (~883.03 MiB) *(nested `Groundnut_Leaf_dataset.zip`: `117,033,315` bytes)*
- **Extracted Size (Total):** `1,043,671,342` bytes (~995.32 MiB, including `Raw_Data/`, `Metadata.xlsx`, nested `Groundnut_Leaf_dataset.zip`, and extracted `Groundnut_Leaf_dataset/`)
- **Published Image Count:** `10,361` (derived from `3,059` raw images via cropping and augmentation)
- **Actual Downloaded Image Count:**
  - **`Groundnut_Leaf_dataset/` (cropped & augmented):** **`10,360`** `.jpg` images (`7,909` train / `2,451` test)
  - **`Raw_Data/` (raw images):** **`3,058`** `.jpg` images
  - **Combined images on disk:** **`13,418`** `.jpg` images
- **Image Dimensions:**
  - `Groundnut_Leaf_dataset/`: all `10,360` images are **`256 × 256`**
  - `Raw_Data/`: all `3,058` images are **`1200 × 800`**
- **Corrupted / Unreadable Images:** **`0`** (verified with Pillow `Image.verify()` across all `13,418` images)
- **Empty Folders:** **`0`**

### Augmentation & Cropping Investigation
- **Confirmed:** `Groundnut_Leaf_dataset/` contains cropped and augmented derivatives rather than independent original photographs:
  - All `10,360` images are uniformly resized/cropped to `256 × 256`.
  - `9,336` of `10,360` filenames (~90.1%) carry `dr_*` prefixes (e.g., `dr_0_1138.jpg`), characteristic of Keras `ImageDataGenerator` augmentation output, alongside `616` `IMG_*` and numeric filenames.

### Discrepancies vs. Published Counts
- `Groundnut_Leaf_dataset/` contains **`10,360`** images on disk vs. **`10,361`** published (1 fewer image).
- `Raw_Data/` contains **`3,058`** images on disk vs. **`3,059`** reported in the paper (1 fewer image), and `Raw_Data/` has `5` class folders (`early_rust` is present only in `Groundnut_Leaf_dataset/`).
- `Metadata.xlsx` is present in the extracted root; its internal tabular contents have not yet been audited *(unverified)*.

### Class-Wise Image Counts (Verified on Disk)

#### `Groundnut_Leaf_dataset/` (`10,360` images)
| Class Folder | Train | Test | Total |
| --- | ---: | ---: | ---: |
| `early_leaf_spot_1` | 1,322 | 409 | 1,731 |
| `early_rust_1` | 1,064 | 409 | 1,473 |
| `healthy_leaf_1` | 1,462 | 409 | 1,871 |
| `late_leaf_spot_1` | 1,491 | 405 | 1,896 |
| `nutrition_deficiency_1` | 1,255 | 410 | 1,665 |
| `rust_1` | 1,315 | 409 | 1,724 |
| **Total** | **7,909** | **2,451** | **10,360** |

#### `Raw_Data/` (`3,058` images)
| Class Folder | Images |
| --- | ---: |
| `early_leaf_spot` | 885 |
| `healthy leaf` | 929 |
| `late leaf spot` | 689 |
| `nutrition deficiency` | 329 |
| `rust` | 226 |
| **Total** | **3,058** |

### Attribution & Citation
- **Attribution:** Aishwarya Manvikar and Padmanabha Reddy, *Dataset of Groundnut Plant Leaf Images for Classification and Detection*, Mendeley Data, V3, DOI: `10.17632/22p2vcbxfk.3` (CC BY 4.0).
- **Suggested Citation:**
  > Manvikar, Aishwarya; Reddy, Padmanabha, "Dataset of Groundnut Plant Leaf Images for Classification and Detection", Mendeley Data, V3, doi: 10.17632/22p2vcbxfk.3. Available at: https://data.mendeley.com/datasets/22p2vcbxfk/3.

---

## Dataset 2 — Mendeley 1,720 (`mendeley_1720`)

- **Dataset Name:** A Novel Groundnut Leaf Dataset for Detection and Classification of Groundnut Leaf Diseases
- **Official Mendeley URL:** https://data.mendeley.com/datasets/x6x5jkk873/1
- **Download API URL:** https://data.mendeley.com/public-api/zip/x6x5jkk873/download/1
- **DOI:** `10.17632/x6x5jkk873.1`
- **Version:** 1
- **Authors:** Buddhadev Sasmal, Arunita Das, Krishnagopal Dhal, Belal Saheb, Ruba Abu Khurma
- **License:** CC BY 4.0 (Creative Commons Attribution 4.0 International)
- **Origin Note:** Collected from agricultural fields in West Bengal, India *(as reported by authors; field metadata unverified on disk)*.
- **Download Status:** Downloaded & extracted (`0` errors)
- **Archive Location:** `ml/datasets/raw/groundnut/mendeley_1720/archives/A_novel_groundnut_leaf_dataset_for_detection_and_classification_of_groundnut_leaf_diseases.zip`
- **Extracted Location:** `ml/datasets/raw/groundnut/mendeley_1720/extracted/A novel groundnut leaf dataset for detection and classification of groundnut leaf diseases/`
- **Archive Size:** `232,183,267` bytes (~221.43 MiB)
- **Extracted Size:** `520,947,995` bytes (~496.81 MiB)
- **Published Image Count:** `1,720` JPG images
- **Actual Downloaded Image Count:** **`1,720`** `.jpg` images (exact match)
- **Image Dimensions:** All `1,720` images are **`4624 × 3472`**
- **Corrupted / Unreadable Images:** **`0`** (verified with Pillow `Image.verify()` across all `1,720` images)
- **Empty Folders:** **`0`**
- **Discrepancies:** None (`1,720` images across all `5` published classes).

### Class-Wise Image Counts (Verified on Disk)
| Class Folder | Images |
| --- | ---: |
| `ALTERNARIA LEAF SPOT` | 450 |
| `HEALTHY` | 600 |
| `LEAF SPOT (EARLY AND LATE)` | 450 |
| `ROSETTE` | 100 |
| `RUST` | 120 |
| **Total** | **1,720** |

### Attribution & Citation
- **Attribution:** Buddhadev Sasmal, Arunita Das, Krishnagopal Dhal, Belal Saheb, and Ruba Abu Khurma, *A Novel Groundnut Leaf Dataset for Detection and Classification of Groundnut Leaf Diseases*, Mendeley Data, V1, DOI: `10.17632/x6x5jkk873.1` (CC BY 4.0).
- **Suggested Citation:**
  > Sasmal, Buddhadev; Das, Arunita; Dhal, Krishnagopal; Saheb, Belal; Abu Khurma, Ruba, "A Novel Groundnut Leaf Dataset for Detection and Classification of Groundnut Leaf Diseases", Mendeley Data, V1, doi: 10.17632/x6x5jkk873.1. Available at: https://data.mendeley.com/datasets/x6x5jkk873/1.

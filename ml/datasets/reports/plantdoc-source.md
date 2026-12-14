# PlantDoc Dataset Source & Verification Report

This document records the provenance, licensing, citation, and verified disk inventory for the **PlantDoc** dataset stored under `ml/datasets/raw/plantdoc/`.

---

## 1. Dataset Metadata

- **Dataset Name:** PlantDoc
- **GitHub Repository URL:** https://github.com/pratikkayal/PlantDoc-Dataset
- **Authors:** Davinder Singh, Naman Jain, Pranjali Jain, Pratik Kayal, Sudhakar Kumawat, Nipun Batra
- **Original Paper:** *PlantDoc: A Dataset for Visual Plant Disease Detection*
- **Publication:** CoDS-COMAD 2020
- **DOI:** `10.1145/3371158.3371196`
- **License:** CC BY 4.0 (Attribution 4.0 International — verified in `ml/datasets/raw/plantdoc/LICENSE.txt`)
- **Dataset's Claimed Size (README):** 2,598 images across 13 plant species and up to 17 classes of diseases
- **Local Destination:** `ml/datasets/raw/plantdoc/`

### Attribution & Citation
- **Attribution:** Davinder Singh, Naman Jain, Pranjali Jain, Pratik Kayal, Sudhakar Kumawat, and Nipun Batra, *PlantDoc: A Dataset for Visual Plant Disease Detection*, CoDS-COMAD 2020 (CC BY 4.0).
- **Suggested Citation:**
  > Singh, D., Jain, N., Jain, P., Kayal, P., Kumawat, S., & Batra, N. (2020). PlantDoc: A Dataset for Visual Plant Disease Detection. In *Proceedings of the 7th ACM IKDD CoDS and 25th COMAD* (CoDS-COMAD 2020), pp. 249–253. doi: `10.1145/3371158.3371196`.

---

## 2. Verified Download & Disk Summary

- **Total Dataset Images Verified on Disk (`train/` + `test/`):** **2,485**
  - **`train/`:** **2,254** images across **28** class folders
  - **`test/`:** **231** images across **27** class folders
- **Root Repository Files Present:** `LICENSE.txt`, `README.md`, `PlantDoc_Examples.png`
- **Empty Folders:** None (`0`)

### Download / Extraction Issues (Windows NTFS Compatibility)
- `git clone --depth 1 https://github.com/pratikkayal/PlantDoc-Dataset.git ml/datasets/raw/plantdoc` downloaded the complete Git object database (`2,581` entries in `HEAD`, including `2,578` files under `train/` and `test/` and `3` root files), but `git checkout` failed on Windows because **87** upstream filenames contain `?` (e.g., `test/Bell_pepper leaf/IMG_1629.JPG?1507122477.jpg`), which is illegal on Windows NTFS.
- All **2,494** Windows-valid paths were extracted directly from the cloned `.git` object store via `git cat-file --batch` with `0` write errors.
- **Accounted differences vs. upstream `HEAD` (`2,578` dataset entries):**
  - **87** files skipped because their filenames contain `?` (`82` in `train/`, `5` in `test/`). All `87` objects remain intact inside `ml/datasets/raw/plantdoc/.git` if sanitized extraction or Linux/WSL checkout is needed later.
  - **6** files collided on Windows case-insensitive NTFS (differing only by filename case in the same directory).
  - Neither upstream `HEAD` (`2,578` dataset entries) nor the extracted Windows working tree (`2,485` images) matches the README's claimed `2,598` images.

---

## 3. Class-Wise Image Counts (Verified on Disk)

| Class Folder | Train Images | Test Images | Total on Disk |
| --- | ---: | ---: | ---: |
| `Apple Scab Leaf` | 78 | 10 | 88 |
| `Apple leaf` | 78 | 9 | 87 |
| `Apple rust leaf` | 76 | 10 | 86 |
| `Bell_pepper leaf` | 49 | 7 | 56 |
| `Bell_pepper leaf spot` | 54 | 9 | 63 |
| `Blueberry leaf` | 98 | 11 | 109 |
| `Cherry leaf` | 46 | 10 | 56 |
| `Corn Gray leaf spot` | 61 | 3 | 64 |
| `Corn leaf blight` | 174 | 12 | 186 |
| `Corn rust leaf` | 102 | 10 | 112 |
| `Peach leaf` | 101 | 9 | 110 |
| `Potato leaf early blight` | 106 | 8 | 114 |
| `Potato leaf late blight` | 97 | 7 | 104 |
| `Raspberry leaf` | 111 | 7 | 118 |
| `Soyabean leaf` | 54 | 8 | 62 |
| `Squash Powdery mildew leaf` | 122 | 6 | 128 |
| `Strawberry leaf` | 84 | 8 | 92 |
| `Tomato Early blight leaf` | 75 | 9 | 84 |
| `Tomato Septoria leaf spot` | 138 | 11 | 149 |
| `Tomato leaf` | 54 | 8 | 62 |
| `Tomato leaf bacterial spot` | 96 | 9 | 105 |
| `Tomato leaf late blight` | 100 | 10 | 110 |
| `Tomato leaf mosaic virus` | 44 | 10 | 54 |
| `Tomato leaf yellow virus` | 69 | 6 | 75 |
| `Tomato mold leaf` | 79 | 6 | 85 |
| `Tomato two spotted spider mites leaf` | 2 | 0 *(no folder in test)* | 2 |
| `grape leaf` | 54 | 10 | 64 |
| `grape leaf black rot` | 52 | 8 | 60 |
| **Total** | **2,254** | **231** | **2,485** |

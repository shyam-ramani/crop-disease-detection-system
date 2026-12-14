# Smart Crop Health — All-Crops Dataset Status & Readiness Review

Consolidated status across all 5 target crops (**Chilli, Groundnut, Wheat, Tomato, Cotton**) plus **PlantDoc** (multi-crop).

---

## 1. Consolidated Dataset Inventory (Unique vs. Redundant)

- **Total Discovered Image Files on Disk:** **70,819** (`54,210` prior audit + `1,136` Tomato + `15,473` Cotton)
- **Known Redundant Copy (Excluded from Unique Totals):** `chilli_preexisting_loose` (`13,983` images directly under `ml/datasets/raw/chilli/`, 100% duplicate of `chilli_mendeley`)
- **Unique Dataset Image Files on Disk:** **56,836**

| Crop | Dataset ID | Original / Raw Images | Augmented / Derived Images | Total on Disk | Corrupted | License | Download Status |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| **Chilli** | `chilli_kaggle` | ~1K (mixed) | ~5.7K+ (mixed in `train/`) | 6,755 | 0 | CC0 (no bundled LICENSE) | Complete |
| **Chilli** | `chilli_mendeley` | 2,464 (`cropped` 532 + `resized_raw_images` 1,932) | 11,519 (`cropped_resized`) | 13,983 | 0 | CC BY 4.0 | Complete |
| **Chilli** *(redundant)* | `chilli_preexisting_loose` | *(duplicate of `chilli_mendeley`)* | *(duplicate)* | *(13,983)* | 0 | CC BY 4.0 | Pre-existing duplicate |
| **Groundnut** | `groundnut_mendeley_10361` | 3,058 (`Raw_Data`) | 10,360 (`Groundnut_Leaf_dataset`) | 13,418 | 0 | CC BY 4.0 | Complete |
| **Groundnut** | `groundnut_mendeley_1720` | 1,720 (field JPGs) | 0 | 1,720 | 0 | CC BY 4.0 | Complete |
| **Wheat** | `wheat_mendeley_leaf` | 407 (field JPGs) | 0 | 407 | 0 | CC BY 4.0 | Complete |
| **Wheat** | `wheat_mendeley_nitrogen_leaf_rust` | 1,459 (`859` rust + `600` N-deficiency) | 0 | 1,459 | 0 | CC BY 4.0 | Complete |
| **Tomato** | `mendeley_tomato_real_world` | 1,030 (YOLO field JPGs) | 0 | 1,030 | 0 | CC BY 4.0 | Complete |
| **Tomato** | `mendeley_tomato_khan` | 106 (field JPGs) | 0 | 106 | 0 | CC BY 4.0 | Complete |
| **Cotton** | `mendeley_sar_cld_2024` | 2,137 (`Original_Dataset`) | 7,000 (`Augmented_Dataset`) | 9,137 | 0 | CC BY 4.0 | Complete |
| **Cotton** | `mendeley_cotton_ripon` | 1,373 (`Cotton_Original_Dataset`) | 4,963 (`Cotton_Augmented_Dataset`) | 6,336 | 0 | CC BY 4.0 | Complete |
| **Multi-Crop** | `plantdoc` | 2,485 (field/web JPG/PNG) | 0 | 2,485 | 0 | CC BY 4.0 | Complete (87 `?`-named + 6 case-colliding skipped on Windows) |

---

## 2. Phase 10: Crop-Level Readiness Review

| Crop | Rating | Reasoning |
| --- | --- | --- |
| **1. Chilli** | **SUITABLE WITH CLEANING** | `chilli_mendeley` provides `1,932` `resized_raw_images` + `532` `cropped` images (CC BY 4.0) across 5 classes, but `cropped_resized/augment` (`10,987`) and `chilli_preexisting_loose` (`13,983`) must be excluded to prevent leakage. `chilli_kaggle` has `264` exact train/test leaks and no bundled license file. |
| **2. Groundnut** | **SUITABLE** | Strongest crop coverage: `groundnut_mendeley_1720` (`1,720` clean `4624×3472` West Bengal field JPGs, 5 classes) + `groundnut_mendeley_10361/Raw_Data` (`3,058` original `1200×800` JPGs, 5 classes including abiotic `nutrition deficiency`), both CC BY 4.0 with 0 corruption. Exclude `Groundnut_Leaf_dataset` (`10,360` augmented) from test/val splits. |
| **3. Wheat** | **SUITABLE** | `wheat_mendeley_nitrogen_leaf_rust` (`1,459` IARI India field JPGs covering leaf rust + abiotic nitrogen deficiency) and `wheat_mendeley_leaf` (`407` Ethiopia DSLR field JPGs covering Healthy/Septoria/Stripe Rust), both CC BY 4.0 with 0 corruption. Remove the 1 exact `test`/`val` leak in `WheatLeafRust` and re-split `wheat_mendeley_leaf`. |
| **4. Tomato** | **NEEDS MANUAL REVIEW** | `mendeley_tomato_real_world` (`1,030` field JPGs, CC BY 4.0) uses YOLO detection labels (Healthy vs. Diseased) rather than multi-class disease folders; `mendeley_tomato_khan` (`106` field JPGs, CC BY 4.0) is too small/imbalanced (`1`–`65`/class). `plantdoc` adds 8 Tomato disease classes (`~680` images), but has cross-split leaks and severe imbalance (`Spider mites` = `2` in train, `0` in test). Needs label extraction/combination or a clean multi-class Tomato field dataset before multi-class Tomato training. |
| **5. Cotton** | **SUITABLE** | Excellent coverage: `mendeley_sar_cld_2024` (`2,137` original `800×800` field JPGs across 7 classes including abiotic `Herbicide Growth Damage` and pest `Leaf Hopper Jassids`) + `mendeley_cotton_ripon` (`1,373` original `700×700` PNGs across 5 classes including `Fusarium Wilt` and `Verticillium Wilt`), both CC BY 4.0 with 0 corruption and original splits cleanly separated from augmented sets. |

---

## 3. Outstanding Issues & Next Steps
- **No cleaning or preprocessing performed yet** (per task restrictions).
- Before training:
  1. Exclude redundant `chilli_preexisting_loose/` and all pre-augmented folders (`cropped_resized/augment`, `Groundnut_Leaf_dataset`, `SAR-CLD-2024/Augmented_Dataset`, `Cotton_Augmented_Dataset`) from validation/test pools.
  2. Deduplicate cross-split leaks in `plantdoc`, `wheat_mendeley_nitrogen_leaf_rust`, and (if used) `chilli_kaggle`.
  3. Decide on Tomato strategy (convert `mendeley_tomato_real_world` YOLO crops + `plantdoc` Tomato classes, or source an additional CC BY 4.0 multi-class Tomato field dataset).

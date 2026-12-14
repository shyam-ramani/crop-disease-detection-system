# License & Source Verification Audit

| Dataset ID | Name | License | Authors | Published Count | Actual Images | Status |
| --- | --- | --- | --- | --- | ---: | --- |
| `chilli_kaggle` | Chilli Plant Diseases Dataset | CC0 (stated on Kaggle; no LICENSE file inside archive) | Ravindu Bandara | ~1K RGB raw / 6,755 in Data Explorer | 6755 | NEEDS_VERIFICATION (no LICENSE file bundled in download) |
| `chilli_mendeley` | chilli dataset (Mendeley) | CC BY 4.0 | Aishwarya M P, Padmanabha Reddy | 3 archives (cropped, cropped_resized, resized_raw images) | 13983 | VERIFIED (Mendeley metadata) |
| `chilli_preexisting_loose` | Pre-existing Chilli Mendeley folders (loose under raw/chilli/) | CC BY 4.0 (same source as chilli_mendeley) | Aishwarya M P, Padmanabha Reddy | N/A (pre-existing local extraction) | 13983 | DUPLICATE_OF_CHILLI_MENDELEY |
| `groundnut_mendeley_10361` | Dataset of Groundnut Plant Leaf Images for Classification and Detection | CC BY 4.0 | Aishwarya Manvikar, Padmanabha Reddy | 10,361 augmented/cropped (from 3,059 raw) | 13418 | VERIFIED (Mendeley metadata; 1-image count discrepancy) |
| `groundnut_mendeley_1720` | A Novel Groundnut Leaf Dataset for Detection and Classification of Groundnut Leaf Diseases | CC BY 4.0 | Buddhadev Sasmal, Arunita Das, Krishnagopal Dhal, Belal Saheb, Ruba Abu Khurma | 1,720 | 1720 | VERIFIED (exact match) |
| `wheat_mendeley_leaf` | Wheat Leaf Dataset | CC BY 4.0 | Hawi Getachew | 407 | 407 | VERIFIED (exact match) |
| `wheat_mendeley_nitrogen_leaf_rust` | Wheat Nitrogen Deficiency and Leaf Rust | CC BY 4.0 | Sunny Arya, Biswabiplab Singh | 1,159 reported (859 WheatLeafRust + 300 Ndeficient) | 1459 | VERIFIED (1,459 actual: Ndeficient has 600, not 300) |
| `plantdoc` | PlantDoc | CC BY 4.0 (verified in LICENSE.txt) | Davinder Singh, Naman Jain, Pranjali Jain, Pratik Kayal, Sudhakar Kumawat, Nipun Batra | 2,598 claimed in README (2,578 in git HEAD) | 2485 | VERIFIED_WITH_WINDOWS_SKIPPED_FILES (87 ?-named + 6 case-colliding skipped) |

## Notes & Flags

- **`chilli_kaggle`:** Kaggle page states `CC0`, but no `LICENSE` file is bundled inside the downloaded KaggleHub directory. Confirm terms on Kaggle before commercial redistribution.
- **`plantdoc`:** `LICENSE.txt` verified on disk as **CC BY 4.0**. README claims `2,598` images; `git HEAD` has `2,578` dataset entries; `2,485` extracted on Windows (`87` `?`-named files + `6` case-colliding files skipped).
- **All Mendeley datasets (`chilli_mendeley`, `groundnut_mendeley_10361`, `groundnut_mendeley_1720`, `wheat_mendeley_leaf`, `wheat_mendeley_nitrogen_leaf_rust`):** Licensed under **CC BY 4.0** with attribution required.

# Dataset Leakage Investigation Report

## 1. Cross-Split Leakage (Within-Dataset `train` / `val` / `test`)

| Dataset ID | Exact SHA-256 Split Leaks | Near-Duplicate Split Leaks (dHash <= 5) |
| --- | ---: | ---: |
| `chilli_kaggle` | 264 | 25 |
| `chilli_mendeley` | 0 | 2 |
| `chilli_preexisting_loose` | 0 | 2 |
| `groundnut_mendeley_10361` | 0 | 0 |
| `groundnut_mendeley_1720` | 0 | 0 |
| `wheat_mendeley_leaf` | 0 | 0 |
| `wheat_mendeley_nitrogen_leaf_rust` | 1 | 4 |
| `plantdoc` | 10 | 4 |

### Sample Cross-Split Leakage Findings

#### `chilli_kaggle`
- Exact SHA-256 across ['test', 'train']: Chilli Plant Diseases Dataset(Augmented)\Chilli Plant Diseases Dataset\test\Chilli __Whitefly\download (19).jpg <-> Chilli Plant Diseases Dataset(Augmented)\Chilli Plant Diseases Dataset\train\Chilli __Whitefly\download (19).jpg
- Exact SHA-256 across ['test', 'train']: Chilli Plant Diseases Dataset(Augmented)\Chilli Plant Diseases Dataset\test\Chilli __Whitefly\download (6).jpg <-> Chilli Plant Diseases Dataset(Augmented)\Chilli Plant Diseases Dataset\train\Chilli __Whitefly\download (6).jpg
- Exact SHA-256 across ['test', 'train']: Chilli Plant Diseases Dataset(Augmented)\Chilli Plant Diseases Dataset\test\Chilli __Whitefly\whiteflya11.jpg <-> Chilli Plant Diseases Dataset(Augmented)\Chilli Plant Diseases Dataset\train\Chilli __Whitefly\whiteflya11.jpg
- Exact SHA-256 across ['test', 'train']: Chilli Plant Diseases Dataset(Augmented)\Chilli Plant Diseases Dataset\test\Chilli __Whitefly\whiteflya12.jpg <-> Chilli Plant Diseases Dataset(Augmented)\Chilli Plant Diseases Dataset\train\Chilli __Whitefly\whiteflya12.jpg
- Exact SHA-256 across ['test', 'train']: Chilli Plant Diseases Dataset(Augmented)\Chilli Plant Diseases Dataset\test\Chilli __Whitefly\whiteflya13.jpg <-> Chilli Plant Diseases Dataset(Augmented)\Chilli Plant Diseases Dataset\train\Chilli __Whitefly\whiteflya13.jpg
- Near-dup (dist<=0) across ['test', 'train']: Chilli Plant Diseases Dataset(Augmented)\Chilli Plant Diseases Dataset\test\Chilli __Whitefly\whiteflya18.jpg <-> Chilli Plant Diseases Dataset(Augmented)\Chilli Plant Diseases Dataset\train\Chilli __Whitefly\download (16).jpg
- Near-dup (dist<=0) across ['test', 'train']: Chilli Plant Diseases Dataset(Augmented)\Chilli Plant Diseases Dataset\test\Chilli __Yellowish\yellowish01.jpg <-> Chilli Plant Diseases Dataset(Augmented)\Chilli Plant Diseases Dataset\train\Chilli __Yellowish\yellowish01.jpg
- Near-dup (dist<=1) across ['test', 'train']: Chilli Plant Diseases Dataset(Augmented)\Chilli Plant Diseases Dataset\test\Chilli__Anthracnos\5541175.jpeg <-> Chilli Plant Diseases Dataset(Augmented)\Chilli Plant Diseases Dataset\train\Chilli__Anthracnos\5541175.jpeg
- Near-dup (dist<=2) across ['test', 'train']: Chilli Plant Diseases Dataset(Augmented)\Chilli Plant Diseases Dataset\test\Chilli__Anthracnos\download (1).jpeg <-> Chilli Plant Diseases Dataset(Augmented)\Chilli Plant Diseases Dataset\train\Chilli__Anthracnos\download (1).jpeg
- Near-dup (dist<=3) across ['test', 'train']: Chilli Plant Diseases Dataset(Augmented)\Chilli Plant Diseases Dataset\test\Chilli__Anthracnos\download (3).jpeg <-> Chilli Plant Diseases Dataset(Augmented)\Chilli Plant Diseases Dataset\test\Chilli__Anthracnos\KakaoTalk_20220925_190534669_06_jpg.rf.b1bfcbe2258bec97655fdce9b5f463a6.jpg

#### `chilli_mendeley`
- Near-dup (dist<=4) across ['test', 'train']: cropped_resized\cropped_resized\augment\test\powdery mildew\powdery mildew_18_8122.jpg <-> cropped_resized\cropped_resized\augment\train\healthy\healthy_6_5634.jpg
- Near-dup (dist<=55) across ['test', 'train']: cropped_resized\cropped_resized\augment\test\powdery mildew\powdery mildew_29_279.jpg <-> cropped_resized\cropped_resized\augment\train\healthy\healthy_24_8905.jpg

#### `chilli_preexisting_loose`
- Near-dup (dist<=4) across ['test', 'train']: cropped_resized\augment\test\powdery mildew\powdery mildew_18_8122.jpg <-> cropped_resized\augment\train\healthy\healthy_6_5634.jpg
- Near-dup (dist<=55) across ['test', 'train']: cropped_resized\augment\test\powdery mildew\powdery mildew_29_279.jpg <-> cropped_resized\augment\train\healthy\healthy_24_8905.jpg

#### `wheat_mendeley_nitrogen_leaf_rust`
- Exact SHA-256 across ['test', 'val']: extracted\WheatLeafRust\WheatLeafRust\test\control\73.jpg <-> extracted\WheatLeafRust\WheatLeafRust\val\control\38.jpg
- Near-dup (dist<=55) across ['test', 'train', 'val']: extracted\Ndeficient\Ndeficient\test\control\1.jpg <-> extracted\Ndeficient\Ndeficient\test\control\10.jpg
- Near-dup (dist<=5) across ['test', 'train']: extracted\Ndeficient\Ndeficient\test\control\0.jpg <-> extracted\WheatLeafRust\WheatLeafRust\train\diseased\48.jpg
- Near-dup (dist<=16) across ['train', 'val']: extracted\Ndeficient\Ndeficient\train\deficiency\101.jpg <-> extracted\Ndeficient\Ndeficient\train\deficiency\102.jpg
- Near-dup (dist<=4) across ['train', 'val']: extracted\Ndeficient\Ndeficient\train\deficiency\209.jpg <-> extracted\Ndeficient\Ndeficient\val\deficiency\41.jpg

#### `plantdoc`
- Exact SHA-256 across ['test', 'train']: train\Blueberry leaf\blueberry-leaves-normal-above-and-iron-deficient-below-bgahf8.jpg <-> test\Blueberry leaf\blueberry-leaves-normal-above-and-iron-deficient-below-bgahf8.jpg
- Exact SHA-256 across ['test', 'train']: train\Corn Gray leaf spot\2015070295153021.jpg <-> test\Corn leaf blight\2015070295153021.jpg
- Exact SHA-256 across ['test', 'train']: train\Corn Gray leaf spot\corn-gray-leaf-spot-f4.jpg <-> test\Corn leaf blight\corn-gray-leaf-spot-f4.jpg
- Exact SHA-256 across ['test', 'train']: train\Corn leaf blight\IMG_42231.jpg <-> test\Corn Gray leaf spot\IMG_42231.jpg
- Exact SHA-256 across ['test', 'train']: train\Potato leaf early blight\5816740026_d42ef24413_Phytophthora-Infestans.jpg <-> test\Potato leaf late blight\5816740026_d42ef24413_Phytophthora-Infestans.jpg
- Near-dup (dist<=0) across ['test', 'train']: train\Potato leaf early blight\5816740026_d42ef24413_Phytophthora-Infestans.jpg <-> train\Tomato leaf late blight\tomato-late-blight-foliar-lesions_Scot-Nelson_CC-BY-SA-2.0.jpg
- Near-dup (dist<=0) across ['test', 'train']: train\Tomato Early blight leaf\earlyblightpotato.jpg <-> test\Potato leaf early blight\earlyblightpotato.jpg
- Near-dup (dist<=0) across ['test', 'train']: train\Tomato leaf bacterial spot\bacterial-canker3x2400-2ia1kgd.jpg <-> test\Tomato leaf bacterial spot\07.17.18-Common_Tomato_Diseases_Canker-258x300.jpg
- Near-dup (dist<=0) across ['test', 'train']: train\Tomato leaf late blight\late_blight1.jpg <-> test\Tomato leaf late blight\18c.jpg

## 2. Augmented / Cropped / Resized Derivative Leakage

- **`chilli_kaggle`:** Contains `Chilli Plant Diseases Dataset(Augmented)` (`6,755` images; `train/` has up to 2,000 augmented images per class while `test/` and `valid/` have 10–54). Augmented images may share source photographs.
- **`chilli_mendeley`:** Contains three representations of the same source collection (`cropped/` = 532, `cropped_resized/` = 11,519 including `augment/` and `resized_cropped_chilly/`, `resized_raw_images/` = 1,932). **CRITICAL:** `cropped_resized/augment/` and `cropped_resized/resized_cropped_chilly/` must NEVER be combined into train/test splits without source-image grouping.
- **`chilli_preexisting_loose`:** Exact duplicate of `chilli_mendeley` extracted directly under `ml/datasets/raw/chilli/`.
- **`groundnut_mendeley_10361`:** Contains both `Raw_Data/` (`3,058` images, `1200x800`) and `Groundnut_Leaf_dataset/` (`10,360` images, `256x256`, `9,336` `dr_*` augmented images). **CRITICAL:** `Groundnut_Leaf_dataset/train` and `test` were generated from the same `Raw_Data` pool; use `Raw_Data/` with fresh grouped splits for unbiased evaluation.
- **`groundnut_mendeley_1720`:** Original `4624x3472` field images (no pre-generated augmentation folders).
- **`wheat_mendeley_leaf`:** `407` original/cropped field images (no train/test split).
- **`wheat_mendeley_nitrogen_leaf_rust`:** Pre-split `train`/`val`/`test` in `WheatLeafRust` (`859`) and `Ndeficient` (`600`); check table above for any exact/near duplicates across splits.
- **`plantdoc`:** Pre-split `train`/`test` across 28/27 classes; check table above for any exact/near duplicates across splits.

## 3. Cross-Dataset Duplicate Summary

- **Exact SHA-256 cross-dataset groups:** 13981
- **Near-duplicate (dHash <= 5) cross-dataset clusters:** 882
- See `cross-dataset-duplicates.csv` for full file-level mappings.

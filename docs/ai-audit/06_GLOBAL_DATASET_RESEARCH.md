# 06 — Global Crop Disease Dataset Research (15 Crops)

> **Important Note:** Downloading a public dataset does **not** make it production-ready. Lab-captured datasets (e.g., PlantVillage) routinely drop 30–60% in accuracy on cluttered field photos. All dataset licenses and cross-split leakage must be verified prior to training.

## 1. Key Reference Benchmarks & Institutions

- **PlantVillage** (Hughes & Salathé, 2015) — ~54,000+ controlled-lab leaf images across 14 crops / 38 classes. URL: https://github.com/spMohanty/PlantVillage-Dataset (also Hugging Face `mohanty/PlantVillage`). **Warning:** Uniform gray/plain lab backgrounds; poor standalone field generalization.
- **PlantDoc** (Singh et al., 2020) — ~2,598 web/field images across 13 species / 27–28 classes. URL: https://github.com/pratikkayal/PlantDoc-Dataset. License: **CC BY 4.0**. Real-world backgrounds, but severe class imbalance and known cross-split leaks (verified locally).
- **Embrapa Digipathos (PDDB/XDB)** — Tropical/subtropical field photos curated by Brazilian Agricultural Research Corporation. URL: https://www.digipathos-rep.cnptia.embrapa.br/
- **Mendeley Data** — Primary source for peer-reviewed, **CC BY 4.0** regional field datasets (ICAR, BARI, Bangladeshi & Indian universities).
- **Paddy Doctor** — Real-field rice dataset (India). Project page: https://paddydoc.github.io/ | Kaggle: https://www.kaggle.com/c/paddy-disease-classification/

## 2. Crop-by-Crop Global Research Matrix (All 15 Crops)

| # | Crop | Priority Diseases | Key Public Datasets & URLs | License | Env (Lab / Field) | Production Suitability |
| ---: | --- | --- | --- | --- | --- | --- |
| 1 | **Cotton** *(active)* | Bacterial blight, Curl virus, Alternaria, Fusarium/Verticillium wilt, Jassids | [SAR-CLD-2024](https://data.mendeley.com/datasets/b3jy2p6k8w/2) (2,137 orig); [Ripon et al.](https://data.mendeley.com/datasets/t9hgvk2h9p/1) (1,373 orig) | CC BY 4.0 | Field/semi-field (Bangladesh) | **Good baseline**; needs external field validation from India/Africa/US. |
| 2 | **Groundnut** *(active)* | Early/late leaf spot, Rust, Alternaria, Rosette virus, Nutrition deficiency | [Manvikar & Reddy](https://data.mendeley.com/datasets/22p2vcbxfk/3) (3,058 orig); [Sasmal et al.](https://data.mendeley.com/datasets/x6x5jkk873/1) (1,720 field) | CC BY 4.0 | Field (India) | **Good baseline**; needs more `rosette_virus` & external test set. |
| 3 | **Tomato** | Early/late blight, Bacterial spot, Leaf mold, Septoria, TYLCV, Mosaic virus | [PlantVillage](https://github.com/spMohanty/PlantVillage-Dataset) (lab); [PlantDoc](https://github.com/pratikkayal/PlantDoc-Dataset) (~680 field); local `mendeley_tomato_real_world` (1,030 YOLO) | CC BY 4.0 (PlantDoc/Mendeley) | Mixed | **Needs work**: convert YOLO crops + add clean field multi-class dataset. |
| 4 | **Rice** | Blast, Bacterial leaf blight, Brown spot, Tungro, Sheath blight, Hispa | [Paddy Doctor](https://paddydoc.github.io/); [Mendeley Rice Leaf](https://data.mendeley.com/datasets/hx6f852hw4/2); [Kaggle mirror](https://www.kaggle.com/datasets/dedeikhsandwisaputra/rice-leafs-disease-dataset) | CC BY 4.0 / Apache-2.0 (verify per mirror) | Real field (India/SE Asia) | **Strong** — best next crop to add after Chilli/Wheat. |
| 5 | **Wheat** | Leaf rust, Stripe (yellow) rust, Stem rust, Septoria, Powdery mildew, N-deficiency | Local `wheat_mendeley_nitrogen_leaf_rust` (1,459, IARI India) + `wheat_mendeley_leaf` (407, Ethiopia) | CC BY 4.0 | Real field (India/Ethiopia) | **Ready after minor leak cleanup** (`1` exact val/test leak). |
| 6 | **Potato** | Early blight, Late blight, Black scurf, Viral leaf roll, Soft rot | PlantVillage (lab); PlantDoc (field); [Mendeley / BARI real-world](https://data.mendeley.com/) | CC BY 4.0 (field sets) | Mixed | **Moderate** — PlantVillage alone insufficient; combine with field data. |
| 7 | **Maize (Corn)** | Northern leaf blight, Gray leaf spot, Common rust, Fall armyworm | PlantVillage (lab); PlantDoc (field — has known label leaks locally); [Kaggle Corn/Maize](https://www.kaggle.com/datasets/) | Verify per Kaggle source | Mixed | **Moderate** — deduplicate PlantDoc leaks before use. |
| 8 | **Soybean** | Rust, Bacterial blight, Frogeye leaf spot, Sudden death syndrome | [Mendeley Soybean](https://dx.doi.org/10.17632/6fhphxg297.2); [Embrapa Digipathos](https://www.digipathos-rep.cnptia.embrapa.br/) | CC BY 4.0 (Mendeley) / Embrapa terms | Real field | **Moderate-Good** — combine Embrapa + Mendeley field images. |
| 9 | **Sugarcane** | Red rot, Rust, Mosaic, Yellow leaf disease, Smut | [Mendeley/Kaggle Sugarcane](https://www.kaggle.com/) (Daphal & Koli smartphone dataset, India) | Apache 2.0 / CC BY 4.0 | Real field (India) | **Good** — verify original Mendeley version to exclude pre-augmented dupes. |
| 10 | **Chilli** | Leaf curl, Anthracnose, Powdery mildew, Whitefly, Bacterial spot | Local `chilli_mendeley` (`2,464` orig, CC BY 4.0); `chilli_kaggle` (264 leaks, no bundled LICENSE) | CC BY 4.0 (`mendeley`) | Field (India) | **Ready with cleaning** (`mendeley` originals only; skip `chilli_kaggle`). |
| 11 | **Onion** | Purple blotch, Stemphylium blight, Downy mildew, Basal rot | [Mendeley Onion (COLD study)](https://doi.org/10.17632/7nxxn4gj5s.3) (Aishwarya M P & Reddy, India) | CC BY 4.0 (verify version page) | Field (India) | **Promising** — audit originals vs augmented before use. |
| 12 | **Banana** | Black/Yellow Sigatoka, Cordana, Pestalotiopsis, Panama wilt | [BananaLSD (Mendeley)](https://data.mendeley.com/datasets/9tb7k297ff) (`10.17632/9tb7k297ff.1`) | CC BY 4.0 | Field | **Good** — separate raw vs augmented splits. |
| 13 | **Grapes** | Black rot, Esca (Black measles), Leaf blight (Isariopsis), Powdery/Downy mildew | PlantVillage (lab); PlantDoc (field); Embrapa Digipathos | Mixed (verify) | Mostly lab | **Needs field data** before production. |
| 14 | **Apple** | Scab, Black rot, Cedar apple rust, Fire blight, Alternaria | [ICAR-CITH Apple (Mendeley)](https://data.mendeley.com/) (`10.17632/gm6mfz8fz6.1`); PlantVillage; PlantDoc | CC BY 4.0 (ICAR-CITH) | Field (ICAR Srinagar, India) + lab | **Good** when anchored on ICAR-CITH field images. |
| 15 | **Mango** | Anthracnose, Bacterial canker, Powdery mildew, Sooty mould, Dieback | [MangoLeafBD (Mendeley)](https://data.mendeley.com/) (`10.17632/hxsnvwty3r.1`, 4,000 images, Bangladesh) | CC BY 4.0 | Field/semi-field (Bangladesh) | **Good** — audit duplicates & verify external field photos. |

## 3. Recommended Expansion Order (Data Readiness × Farmer Impact)

1. **Tier 1 (Data already on disk, CC BY 4.0):** **Wheat** (`1,866` field images) and **Chilli** (`2,464` originals).
2. **Tier 2 (High-quality public field data):** **Rice** (Paddy Doctor), **Mango** (MangoLeafBD), **Banana** (BananaLSD), **Sugarcane**.
3. **Tier 3 (Require field curation / label extraction):** **Tomato**, **Onion**, **Apple** (ICAR-CITH), **Soybean** (Mendeley/Digipathos), **Potato**, **Maize**.
4. **Tier 4 (Currently lab-dominated):** **Grapes**.

# Cross-Crop Dataset Comparison

| Crop | Best Dataset(s) | Usable Original Images | Disease / Stress Diversity | Class Balance | Field Relevance | License | Rating |
| --- | --- | ---: | --- | --- | --- | --- | --- |
| **Groundnut** | `groundnut_mendeley_1720` + `groundnut_mendeley_10361/Raw_Data` | 4,778 | High (5–6 classes incl. abiotic nutrition deficiency, rosette virus, rust, leaf spots) | Good | High (West Bengal & India field photos) | CC BY 4.0 | **Excellent** |
| **Cotton** | `mendeley_sar_cld_2024/Original_Dataset` + `mendeley_cotton_ripon/Cotton_Original_Dataset` | 3,510 | Very High (Bacterial Blight, Curl Virus, Alternaria, Fusarium/Verticillium Wilt, Herbicide Damage, Jassids, Healthy) | Good | High (Bangladesh & field photos) | CC BY 4.0 | **Excellent** |
| **Wheat** | `wheat_mendeley_nitrogen_leaf_rust` + `wheat_mendeley_leaf` | 1,866 | Moderate-High (Stripe Rust, Leaf Rust, Septoria, Nitrogen Deficiency, Healthy) | Good | High (IARI India & Ethiopia farm photos) | CC BY 4.0 | **Good** |
| **Chilli** | `chilli_mendeley` (`cropped` + `resized_raw_images`) | 2,464 | Moderate (Cercospora, Powdery Mildew, Murda complex, Nutritional, Healthy) | Moderate (899 vs 162) | Moderate-High | CC BY 4.0 | **Moderate** |
| **Tomato** | `mendeley_tomato_real_world` + `mendeley_tomato_khan` (+ PlantDoc Tomato) | 1,136 (+~680 PlantDoc) | Fragmented (YOLO binary in 1,030; 5 classes in 106; 8 classes in PlantDoc) | Poor | High in `real_world` | CC BY 4.0 | **Moderate / Needs Review** |
| **Multi-Crop (PlantDoc)** | `plantdoc` | 2,485 | 13 species, 28 classes | Poor (`2` to `174`/class) | Mixed web/field | CC BY 4.0 | **Moderate** |

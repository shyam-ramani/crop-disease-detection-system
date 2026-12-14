# Error Analysis — EfficientNet-B0 Baselines

## Cotton (`efficientnet_b0`, `n=492` test images)

- **Total Test Errors:** `10` / `492` (`97.97%` accuracy)

### Most Confused Class Pairs (`True -> Predicted`)
- `alternaria_leaf_spot` → `verticillium_wilt`: **2**
- `verticillium_wilt` → `bacterial_blight`: **1**
- `leaf_reddening` → `verticillium_wilt`: **1**
- `leaf_reddening` → `leaf_hopper_jassids`: **1**
- `leaf_hopper_jassids` → `leaf_reddening`: **1**
- `fusarium_wilt` → `verticillium_wilt`: **1**
- `bacterial_blight` → `verticillium_wilt`: **1**
- `bacterial_blight` → `leaf_reddening`: **1**
- `bacterial_blight` → `healthy`: **1**

### False Positives & False Negatives by Class
| Class | Support | False Negatives | False Positives |
| --- | ---: | ---: | ---: |
| `alternaria_leaf_spot` | 26 | 2 | 0 |
| `bacterial_blight` | 67 | 3 | 1 |
| `curl_virus` | 64 | 0 | 0 |
| `fusarium_wilt` | 48 | 1 | 0 |
| `healthy` | 64 | 0 | 1 |
| `herbicide_growth_damage` | 42 | 0 | 0 |
| `leaf_hopper_jassids` | 33 | 1 | 1 |
| `leaf_reddening` | 87 | 2 | 2 |
| `leaf_variegation` | 18 | 0 | 0 |
| `verticillium_wilt` | 43 | 1 | 5 |

## Groundnut (`efficientnet_b0`, `n=712` test images)

- **Total Test Errors:** `51` / `712` (`92.84%` accuracy)

### Most Confused Class Pairs (`True -> Predicted`)
- `early_leaf_spot` → `healthy`: **17**
- `healthy` → `early_leaf_spot`: **12**
- `early_leaf_spot` → `nutrition_deficiency`: **4**
- `rust` → `early_leaf_spot`: **3**
- `leaf_spot_combined` → `healthy`: **3**
- `rust` → `nutrition_deficiency`: **2**
- `rust` → `late_leaf_spot`: **2**
- `alternaria_leaf_spot` → `leaf_spot_combined`: **2**
- `nutrition_deficiency` → `rust`: **1**
- `nutrition_deficiency` → `early_leaf_spot`: **1**
- `leaf_spot_combined` → `alternaria_leaf_spot`: **1**
- `late_leaf_spot` → `early_leaf_spot`: **1**
- `early_leaf_spot` → `late_leaf_spot`: **1**
- `alternaria_leaf_spot` → `healthy`: **1**

### False Positives & False Negatives by Class
| Class | Support | False Negatives | False Positives |
| --- | ---: | ---: | ---: |
| `alternaria_leaf_spot` | 66 | 3 | 1 |
| `early_leaf_spot` | 132 | 22 | 17 |
| `healthy` | 229 | 12 | 21 |
| `late_leaf_spot` | 104 | 1 | 3 |
| `leaf_spot_combined` | 65 | 4 | 2 |
| `nutrition_deficiency` | 50 | 2 | 6 |
| `rosette_virus` | 15 | 0 | 0 |
| `rust` | 51 | 7 | 1 |

## Unseen Field-Image Evaluation Limitation
- No independent Cotton or Groundnut field photographs exist outside the Mendeley datasets in `ml/datasets/raw/` (PlantDoc covers 13 other species). Real-world field validation on independent farm photos remains a required next step before production deployment.

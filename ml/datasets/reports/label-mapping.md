# Proposed Unified Label Mapping — Cotton & Groundnut

## Cotton

| Source Dataset | Original Class | Unified Class | Biological / Stress Category | Original Count | Deduplicated Count |
| --- | --- | --- | --- | ---: | ---: |
| `mendeley_cotton_ripon` | `Alternaria Leaf Spot` | `alternaria_leaf_spot` | `fungal_disease` | 173 | 173 |
| `mendeley_cotton_ripon` | `Bacterial Blight` | `bacterial_blight` | `bacterial_disease` | 218 | 195 |
| `mendeley_cotton_ripon` | `Fusarium Wilt` | `fusarium_wilt` | `fungal_disease` | 337 | 316 |
| `mendeley_cotton_ripon` | `Healthy Leaf` | `healthy` | `healthy` | 333 | 174 |
| `mendeley_cotton_ripon` | `Verticillium Wilt` | `verticillium_wilt` | `fungal_disease` | 312 | 291 |
| `mendeley_sar_cld_2024` | `Bacterial Blight` | `bacterial_blight` | `bacterial_disease` | 250 | 250 |
| `mendeley_sar_cld_2024` | `Curl Virus` | `curl_virus` | `viral_disease` | 431 | 431 |
| `mendeley_sar_cld_2024` | `Healthy Leaf` | `healthy` | `healthy` | 257 | 252 |
| `mendeley_sar_cld_2024` | `Herbicide Growth Damage` | `herbicide_growth_damage` | `abiotic_stress` | 280 | 280 |
| `mendeley_sar_cld_2024` | `Leaf Hopper Jassids` | `leaf_hopper_jassids` | `pest_or_mite` | 225 | 225 |
| `mendeley_sar_cld_2024` | `Leaf Redding` | `leaf_reddening` | `mixed_or_uncertain` | 578 | 578 |
| `mendeley_sar_cld_2024` | `Leaf Variegation` | `leaf_variegation` | `mixed_or_uncertain` | 116 | 116 |

## Groundnut

| Source Dataset | Original Class | Unified Class | Biological / Stress Category | Original Count | Deduplicated Count |
| --- | --- | --- | --- | ---: | ---: |
| `groundnut_mendeley_10361` | `early_leaf_spot` | `early_leaf_spot` | `fungal_disease` | 885 | 885 |
| `groundnut_mendeley_10361` | `healthy leaf` | `healthy` | `healthy` | 929 | 929 |
| `groundnut_mendeley_10361` | `late leaf spot` | `late_leaf_spot` | `fungal_disease` | 689 | 689 |
| `groundnut_mendeley_10361` | `nutrition deficiency` | `nutrition_deficiency` | `abiotic_stress` | 329 | 329 |
| `groundnut_mendeley_10361` | `rust` | `rust` | `fungal_disease` | 226 | 226 |
| `groundnut_mendeley_1720` | `ALTERNARIA LEAF SPOT` | `alternaria_leaf_spot` | `fungal_disease` | 450 | 448 |
| `groundnut_mendeley_1720` | `HEALTHY` | `healthy` | `healthy` | 600 | 600 |
| `groundnut_mendeley_1720` | `LEAF SPOT (EARLY AND LATE)` | `leaf_spot_combined` | `fungal_disease` | 450 | 432 |
| `groundnut_mendeley_1720` | `ROSETTE` | `rosette_virus` | `viral_disease` | 100 | 95 |
| `groundnut_mendeley_1720` | `RUST` | `rust` | `fungal_disease` | 120 | 120 |

## Notes for Manual Review
- **Cotton:** `Leaf Redding` (`leaf_reddening`) and `Leaf Variegation` (`leaf_variegation`) are kept separate from fungal/bacterial diseases. `Herbicide Growth Damage` is `abiotic_stress`; `Leaf Hopper Jassids` is `pest_or_mite`.
- **Groundnut:** `early_leaf_spot`, `late_leaf_spot`, and `leaf_spot_combined` (`LEAF SPOT (EARLY AND LATE)`) are kept separate to avoid guessing sub-labels. `nutrition_deficiency` is `abiotic_stress`.

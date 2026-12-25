# E6.7 — Background, Soil, Lighting & Environmental Robustness

**Date:** 2026-12-25  
**Scope:** Subgroup evaluation of the frozen V2 pipeline across public `test` splits (`gate_manifest.csv` `test`, `n = 3,164`) and synthetic quality stress splits (`e5/data/poor_quality/{cotton,groundnut}/ood_test`, `n = 240`).

---

## 1. Non-Plant & Background Subgroup Performance (`test` split, `n = 162`)

| Subgroup (`source_dataset`) | `n` | Quality Reject | `REJECTED_NON_PLANT` | `REJECTED_UNSUPPORTED_CROP` | `REJECTED_LOW_GATE_MARGIN` | `REJECTED_OOD` | `ACCEPTED` | Target Crop Leak | Evidence Flag |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `wikimedia_commons:environment` | 48 | 6 | 42 | 0 | 0 | 0 | 0 | `0` (`0.0%`) | Sufficient (`n >= 30`) |
| `wikimedia_commons:hands_tools` | 69 | 16 | 46 | 6 | 0 | 1 | 0 | `1` (`1.45%`) | Sufficient (`n >= 30`) |
| `wikimedia_commons:other_objects` | 39 | 4 | 18 | 9 | 8 | 0 | 0 | `0` (`0.0%`) | Sufficient (`n >= 30`) |
| `wikimedia_commons:soil_ground` | **6** | 1 | 4 | 1 | 0 | 0 | 0 | `0` (`0.0%`) | **INSUFFICIENT EVIDENCE (`n < 30`)** |
| **Total `non_plant` (`test`)** | **162** | **27** | **110** | **16** | **8** | **1** | **0** | **`1` (`0.62%`)** | Soil subgroup severely underrepresented |

**Critical Gap:** `wikimedia_commons:soil_ground` has only `n = 6` in `test` (`4` in `val`), because all `180` `mendeley_soilclass` smartphone soil photos were isolated in `train` to avoid session leakage. Real-world robustness across dark, red, sandy, wet, and dry soils remains **statistically unverified**.

---

## 2. Source-Wise Crop & Lighting Diversity (`test` split)

- `mendeley_cotton_ripon` (`n = 167`): `166` `ACCEPTED`, `1` `REJECTED_OOD`, `0` quality rejections.
- `mendeley_sar_cld_2024` (`n = 319`): `298` `ACCEPTED`, `13` `REJECTED_OOD`, `7` `REJECTED_QUALITY`, `1` `REJECTED_LOW_GATE_MARGIN`.
- `groundnut_mendeley_1720` (`n = 255`): `245` `ACCEPTED`, `8` `REJECTED_OOD`, `1` `REJECTED_LOW_GATE_MARGIN`, `1` `REJECTED_UNSUPPORTED_CROP`.
- `groundnut_mendeley_10361` (`n = 460`): `407` `ACCEPTED`, `18` `REJECTED_QUALITY`, `25` `REJECTED_OOD`, `6` `REJECTED_LOW_GATE_MARGIN`, `3` `REJECTED_UNSUPPORTED_CROP`, `1` `REJECTED_NON_PLANT`.
- `tomato_mendeley_khan` (`n = 16`): `16` `REJECTED_UNSUPPORTED_CROP` (**INSUFFICIENT EVIDENCE `n < 30`**).
- `tomato_mendeley_real_world` (`n = 154`): `153` `REJECTED_UNSUPPORTED_CROP`, `1` `REJECTED_QUALITY`.
- `chilli_mendeley_resized_raw` (`n = 290`): `290` `REJECTED_UNSUPPORTED_CROP`.
- `wheat_mendeley_leaf` (`n = 61`): `38` `REJECTED_UNSUPPORTED_CROP`, `23` `REJECTED_QUALITY`.
- `wheat_mendeley_nitrogen_leaf_rust` (`n = 927`): `926` `REJECTED_QUALITY`, `1` `REJECTED_UNSUPPORTED_CROP`.
- `plantdoc` (`n = 353`): `328` `REJECTED_UNSUPPORTED_CROP`, `7` `REJECTED_QUALITY`, `12` `REJECTED_LOW_GATE_MARGIN`, `4` `REJECTED_OOD`, `1` `REJECTED_NON_PLANT`, `1` `ACCEPTED` (`target_crop_leak_rate = 1.70%`).

---

## 3. Synthetic Image Quality Stress Test (`e5/data/poor_quality/{cotton,groundnut}/ood_test`)

- **Cotton (`n = 120`):** `120 / 120` (`100.0%`) rejected (`118` `REJECTED_QUALITY`, `1` `REJECTED_UNSUPPORTED_CROP`, `1` `REJECTED_LOW_GATE_MARGIN`); `0` accepted.
- **Groundnut (`n = 120`):** `104 / 120` (`86.67%`) rejected (`REJECTED_QUALITY`); `16 / 120` (`13.33%`) accepted (subtle blur/lighting perturbations passing `blur_min = 57.95`).

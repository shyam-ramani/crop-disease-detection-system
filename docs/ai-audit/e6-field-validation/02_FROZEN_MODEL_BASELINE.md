# E6.2 — Frozen Model & Pipeline Baseline

**Date:** 2026-12-25  
**Artifact Root:** `ml/experiments/e5b2/inference_artifacts/`  
**Status:** **FROZEN & SHA-256 VERIFIED**

---

## 1. Frozen Checkpoints, Configs & OOD Artifacts (SHA-256 Verified)

Every file below was hashed directly from disk on 2026-12-25 and matches `manifest.json` and `crop_gate_e5b2_calibrated_v2_config.json`:

| Artifact | Path (relative to `inference_artifacts/`) | Size (Bytes) | Verified SHA-256 |
| :--- | :--- | :---: | :--- |
| Manifest | `manifest.json` | 3,123 | `ab1d44708e447ed7c311e8f00bb8eacabf9ccd9cc3f05ac73817b2b1f9abe82e` |
| Cotton E3-A Checkpoint | `checkpoints/cotton_efficientnet_b0_e3a_best.pt` | 16,390,914 | `a9ce83b1f8b1a8fb10178ddc77c2e7ed21c2380fa8c69de618a5198455f22a6f` |
| Groundnut E4 Checkpoint | `checkpoints/groundnut_efficientnet_b0_e4_best.pt` | 16,381,274 | `9ab0cf2c62f4c76d2099ad2f0a461c96f1ac38446d323ca770d00b20570ce5ce` |
| Crop Gate V2 Checkpoint | `checkpoints/mobilenet_v3_small_gate_weighted_best.pt` | 6,229,018 | `ef001df63fbb7cb9ae854cdfcb0ed854532442db32822199ec31cceedf051474` |
| Cotton E3-A Config | `configs/cotton_e3a_config.json` | 954 | `7db6c387aa104569eae7b96f55129d5ea123c332129bf4a3590ee40dc16f45a` |
| Groundnut E4 Config | `configs/groundnut_e4_config.json` | 894 | `7f228934bb1f90714bf6dd5d533fa69693fd2bbe42cb9c74059320a2cad978ce` |
| Crop Gate Calibrated V2 Config | `configs/crop_gate_e5b2_calibrated_v2_config.json` | 2,063 | `9016992a9685fb29d498ba619b496e3237045e3470c62778da7077a1f4f22bce` |
| Quality Gate Config | `configs/quality_gate_e5b1_config.json` | 646 | `1db3cee93dfcfb9004f15fd8d262766855e3ae4e8533ad70057cc18e6b577daa` |
| Cotton OOD Config | `ood/cotton_e5_ood_config.json` | 514 | `dc79b438a4cdf4fbbdc7a399081a773d3a55073543aec9d009c49f5a27722f16` |
| Cotton OOD Params | `ood/cotton_e5_ood_params.npz` | 13,210,134 | `9451dbd88ba017dc93dde8d29746380abab2a63d3d1dfbffc7b4c889781cb052` |
| Groundnut OOD Config | `ood/groundnut_e5_ood_config.json` | 522 | `a811928d5faab8b8fa44c40001db02cd151ba7f7cf2b3a0387e1eea15118e835` |
| Groundnut OOD Params | `ood/groundnut_e5_ood_params.npz` | 13,189,654 | `c1926c8088ba9c53cf7ab37384e6ba5bcaedcf075f897c25fa6c47ce824e769a` |

---

## 2. Frozen Thresholds, Temperatures & Preprocessing

- **Preprocessing (All 4 Models / Gates):**
  - `exif_transpose: true`, `color_mode: "RGB"`, `resize_short_side: 256`, `interpolation: "BILINEAR"`, `crop_strategy: "CenterCrop"`, `crop_size: 224`
  - `normalize_mean: [0.485, 0.456, 0.406]`, `normalize_std: [0.229, 0.224, 0.225]`
- **Stage 1 — Quality Gate (`e5b1_v1`):**
  - `blur_metric: "laplacian_var_float64"` at `224x224`, `operating_point: "val_p2"`
  - `luma_min = 35.0`, `luma_max = 225.0`
  - `blur_min_by_crop`: `cotton = 76.094838`, `groundnut = 57.950812`
- **Stage 2 — Crop/Leaf Gate (`e5b2_weighted_calibrated_v2`):**
  - Architecture: `mobilenet_v3_small` (`4` classes)
  - Class order: `["cotton_leaf", "groundnut_leaf", "other_crop_leaf", "non_plant"]`
  - Temperature: `1.6212`
  - Abstention policy: `tau_conf = 0.0`, `tau_margin = 0.3` (`margin < 0.30` abstains)
- **Stage 3A — Cotton Disease Classifier (`cotton_e3a`):**
  - Architecture: `efficientnet_b0` (`10` classes)
  - Class order: `["alternaria_leaf_spot", "bacterial_blight", "curl_virus", "fusarium_wilt", "healthy", "herbicide_growth_damage", "leaf_hopper_jassids", "leaf_reddening", "leaf_variegation", "verticillium_wilt"]`
  - Temperature: `0.6496`, `low_confidence_threshold = 0.7`
- **Stage 3B — Groundnut Disease Classifier (`groundnut_e4`):**
  - Architecture: `efficientnet_b0` (`8` classes)
  - Class order: `["alternaria_leaf_spot", "early_leaf_spot", "healthy", "late_leaf_spot", "leaf_spot_combined", "nutrition_deficiency", "rosette_virus", "rust"]`
  - Temperature: `0.8007`, `low_confidence_threshold = 0.7`
- **Stage 4 — OOD Detection (`e5a_combined_w050`):**
  - Method: `Combined_Energy_T_Mahalanobis_ZScore`, `selected_covariance: "diag_0.01"`, `selected_w: 0.5`
  - Cotton: `e_center = -3.627409553527832`, `e_scale = 1.1545007228851318`, `m_center = 2943.445379733427`, `m_scale = 995.614636186537`, `threshold_val95 = 1.6579386280412005`
  - Groundnut: `e_center = -4.525636482238769`, `e_scale = 1.3578423976898193`, `m_center = 2020.9321110031706`, `m_scale = 526.8874162536997`, `threshold_val95 = 1.2782883201925583`

---

## 3. Feature Flag Defaults (Verified)

- `ai-service` (`ENABLE_V2_RELIABILITY_PIPELINE`): defaults to `false` (`ai-service/.env` absent).
- `backend` (`ENABLE_AI_RELIABILITY_V2`): defaults to `false` (absent in `backend/.env`; schema default `false` in `backend/src/config/env.ts`).

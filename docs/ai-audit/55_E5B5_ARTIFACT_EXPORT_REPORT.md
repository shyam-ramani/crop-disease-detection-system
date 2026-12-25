# E5-B5 Artifact Export Report

**Date:** 2026-12-25  
**Export Root:** `ml/experiments/e5b2/inference_artifacts/`  
**Manifest:** [manifest.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/inference_artifacts/manifest.json)  
**Export Script:** [export_artifacts.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/export_artifacts.py)

---

## 1. Source Checkpoint Provenance & Verification

| Component | Source Checkpoint | Exported Copy | Verified SHA-256 | Verified Temp ($T$) |
| :--- | :--- | :--- | :--- | :---: |
| **Cotton Disease (`E3-A`)** | `ml/experiments/e3/outputs/e3a_label_smoothing/cotton/cotton_efficientnet_b0_e3a_best.pt` | `checkpoints/cotton_efficientnet_b0_e3a_best.pt` | `a9ce83b1f8b1a8fb10178ddc77c2e7ed21c2380fa8c69de618a5198455f22a6f` | **`0.6496`** |
| **Groundnut Disease (`E4`)** | `ml/experiments/e4/outputs/groundnut/groundnut_efficientnet_b0_e4_best.pt` | `checkpoints/groundnut_efficientnet_b0_e4_best.pt` | `9ab0cf2c62f4c76d2099ad2f0a461c96f1ac38446d323ca770d00b20570ce5ce` | **`0.8007`** |
| **Crop/Leaf Gate (`E5-B2` `weighted`)** | `ml/experiments/e5b2/outputs/weighted/mobilenet_v3_small_gate_weighted_best.pt` | `checkpoints/mobilenet_v3_small_gate_weighted_best.pt` | `ef001df63fbb7cb9ae854cdfcb0ed854532442db32822199ec31cceedf051474` | **`1.6212`** |

- All three source checkpoints were copied unmodified (`src_sha == dst_sha`). Original `E0`–`E5B2` checkpoints, `ml/inference/predictor.py`, and FastAPI routes were untouched.

---

## 2. Exported Configuration, OOD & Quality Gate Artifacts (11 Files)

| Artifact (`inference_artifacts/...`) | Bytes | SHA-256 | Key Contents |
| :--- | ---: | :--- | :--- |
| `configs/cotton_e3a_config.json` | 954 | `7db6c387aa104569eae7b96f55129d5ea123c33212d9bf4a3590ee40dc16f45a` | 10 classes, `T=0.6496`, E1 `Resize(256, BILINEAR)->CenterCrop(224)` |
| `configs/groundnut_e4_config.json` | 894 | `7f228934bb1f90714bf6dd5d533fa69693fd2bbe42cb9c74059320a2cad978ce` | 8 classes, `T=0.8007`, E1 `Resize(256, BILINEAR)->CenterCrop(224)` |
| `configs/crop_gate_e5b2_config.json` | 907 | `b46de296f5bcb2efe128c821ad14193e22b40176d7e3d1403fde9b96d71dcd96` | 4 classes, `T=1.6212`, `abstention_threshold: null` *(see Blocker below)* |
| `configs/quality_gate_e5b1_config.json` | 646 | `1db3cee93dfcfb9004f15fd8d262766855e3ae4e8533ad70057cc18e6b577daa` | `laplacian_var_float64` `val_p2` (`76.094838` Cotton / `57.950812` Groundnut), `luma [35.0, 225.0]` |
| `ood/cotton_e5_ood_config.json` | 514 | `dc79b438a4cdf4fbbdc7a399081a773d3a55073543aec9d009c49f5a27722f16` | `w=0.5`, `diag_0.01`, `e_center=-3.6274`, `e_scale=1.1545`, `m_center=2943.4454`, `m_scale=995.6146`, `threshold_val95=1.6579` |
| `ood/cotton_e5_ood_params.npz` | 13,210,134 | `9451dbd88ba017dc93dde8d29746380abab2a63d3d1dfbffc7b4c889781cb052` | `means` + `precision_diag_0_01` fit on `train/` (`n=2,275`) |
| `ood/groundnut_e5_ood_config.json` | 522 | `a811928d5faab8b8fa44c40001db02cd151ba7f7cf2b3a0387e1eea15118e835` | `w=0.5`, `diag_0.01`, `e_center=-4.5256`, `e_scale=1.3578`, `m_center=2020.9321`, `m_scale=526.8874`, `threshold_val95=1.2783` |
| `ood/groundnut_e5_ood_params.npz` | 13,189,654 | `c1926c8088ba9c53cf7ab37384e6ba5bcaedcf075f897c25fa6c47ce824e769a` | `means` + `precision_diag_0_01` fit on `train/` (`n=3,326`) |

---

## 3. Reported Missing Parameter / Blocker

- **Crop/Leaf Gate Abstention Threshold (`abstention_threshold`):** `E5-B2` (`train_gate.py` / `e5b2_gate_comparison.json`) did **not** calibrate or store a validation-only confidence abstention threshold (`tau_gate`). Per strict anti-fabrication rules, `crop_gate_e5b2_config.json` explicitly exports `"abstention_threshold": null` and `"abstention_status": "NOT_CALIBRATED_IN_E5B2_BLOCKER_FOR_ABSTENTION"` rather than inventing a value. Calibrating `tau_gate` on `val/` (`n=2,251`) is required before enabling `rejected_uncertain_crop` abstention.

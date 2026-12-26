# E5-B5.5 Isolated Crop Health Reliability Pipeline Implementation Report

**Date:** 2026-12-25  
**Scope:** Exclusively under `ml/experiments/e5b2/` (no FastAPI, backend, frontend, Member 2, or original config/checkpoint changes)  
**Status:** Implemented & Verified (`25/25` tests passing)

---

## 1. Files Created

| File | Purpose |
| :--- | :--- |
| [ml/experiments/e5b2/reliability_pipeline.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/reliability_pipeline.py) | Unified fail-closed `ReliabilityPipeline` orchestrator (`Quality -> Calibrated Gate -> Disease -> OOD`) |
| [ml/experiments/e5b2/test_reliability_pipeline.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/test_reliability_pipeline.py) | 14-scenario integration test suite separating `[GENUINE]` and `[SIMULATED]` fixtures |

---

## 2. Fail-Closed Artifact Loading & Verified Hashes

`ReliabilityPipeline.__init__()` loads exclusively from `configs/crop_gate_e5b2_calibrated_v2_config.json` (never falling back to `crop_gate_e5b2_config.json` or `null` thresholds) and verifies SHA-256 digests on every binary artifact at load time:

| Artifact | Verified SHA-256 | Verified Temp ($T$) / Threshold |
| :--- | :--- | :--- |
| `checkpoints/mobilenet_v3_small_gate_weighted_best.pt` | `ef001df63fbb7cb9ae854cdfcb0ed854532442db32822199ec31cceedf051474` | `T = 1.6212`, `tau_conf = 0.0`, `tau_margin = 0.30` |
| `checkpoints/cotton_efficientnet_b0_e3a_best.pt` | `a9ce83b1f8b1a8fb10178ddc77c2e7ed21c2380fa8c69de618a5198455f22a6f` | `T = 0.6496` (10 classes) |
| `checkpoints/groundnut_efficientnet_b0_e4_best.pt` | `9ab0cf2c62f4c76d2099ad2f0a461c96f1ac38446d323ca770d00b20570ce5ce` | `T = 0.8007` (8 classes) |
| `ood/cotton_e5_ood_params.npz` | `9451dbd88ba017dc93dde8d29746380abab2a63d3d1dfbffc7b4c889781cb052` | `threshold_val95 = 1.6579`, `w = 0.50`, `diag_0.01` |
| `ood/groundnut_e5_ood_params.npz` | `c1926c8088ba9c53cf7ab37384e6ba5bcaedcf075f897c25fa6c47ce824e769a` | `threshold_val95 = 1.2783`, `w = 0.50`, `diag_0.01` |

---

## 3. Pipeline Outcomes & Separation of Concerns

`ReliabilityPipeline.predict(image_or_path, target_crop)` enforces strict short-circuiting and returns one of 7 structured statuses:
- `ACCEPTED`: Passes Quality, Gate (`margin >= 0.30`, matches `{target_crop}_leaf`), and OOD (`combined_score <= threshold_val95`); returns calibrated `predicted_class`, `confidence`, `low_confidence`, and `top_3`.
- `REJECTED_QUALITY`: Failed `224x224` `laplacian_var` or `mean_luma` check (`disease_prediction = None`).
- `REJECTED_LOW_GATE_MARGIN`: `margin < 0.30` (`detected_crop = "uncertain"`, `disease_prediction = None`).
- `REJECTED_NON_PLANT`: Gate predicted `non_plant` (`disease_prediction = None`).
- `REJECTED_UNSUPPORTED_CROP`: Gate predicted `other_crop_leaf` or wrong target crop (`disease_prediction = None`).
- `REJECTED_OOD`: `combined_score > threshold_val95` (`disease_prediction = None`).
- `INTERNAL_ERROR`: Corrupt image, invalid/NaN probabilities, or unsupported `target_crop` (`disease_prediction = None`).

Confidence is never treated as disease severity, and no agricultural treatment recommendations are generated inside this module.

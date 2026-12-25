# E5-B5.6 Independent Reliability Pipeline Code Audit

**Date:** 2026-12-25  
**Audited Code & Artifacts:**
- [ml/experiments/e5b2/reliability_pipeline.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/reliability_pipeline.py)
- [ml/experiments/e5b2/test_reliability_pipeline.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/test_reliability_pipeline.py)
- [ml/experiments/e5b2/test_reliability_pipeline_audit.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/test_reliability_pipeline_audit.py)
- [cotton_e3a_config.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/inference_artifacts/configs/cotton_e3a_config.json), [groundnut_e4_config.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/inference_artifacts/configs/groundnut_e4_config.json), [crop_gate_e5b2_calibrated_v2_config.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/inference_artifacts/configs/crop_gate_e5b2_calibrated_v2_config.json), [quality_gate_e5b1_config.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/inference_artifacts/configs/quality_gate_e5b1_config.json), [cotton_e5_ood_config.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/inference_artifacts/ood/cotton_e5_ood_config.json), [groundnut_e5_ood_config.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/inference_artifacts/ood/groundnut_e5_ood_config.json)

---

## 1. Line-by-Line Code & Flow Verification

| Audit Check | Verified Implementation Detail | Status |
| :--- | :--- | :---: |
| **1. Execution Flow (`Quality -> Gate -> Disease -> OOD`)** | `ReliabilityPipeline.predict()` runs: `_load_rgb` -> Stage 1 (`compute_all_quality_metrics_from_image`) -> Stage 2 (`_gate_probs` + `apply_abstention_policy`) -> Stage 3/4 (`_disease_and_ood_forward` + `Energy_T` + `Mahalanobis` + `combined > tau_ood`) -> `ACCEPTED`. Every rejection short-circuits before subsequent stages. | **PASS** |
| **2. Model Selection & Preprocessing** | Cotton uses `cotton_e3a_config.json` (`T=0.6496`, 10 classes); Groundnut uses `groundnut_e4_config.json` (`T=0.8007`, 8 classes). All three models use `Resize(256, BILINEAR) -> CenterCrop(224) -> ToTensor -> ImageNetNormalize` + `ImageOps.exif_transpose().convert("RGB")`. | **PASS** |
| **3. SHA-256 Checks Before Inference** | `__init__()` verifies `_sha256_file(ckpt_path) == cfg["checkpoint_sha256"]` for Gate, Cotton, Groundnut, and `_sha256_file(npz_path) == ood_cfg["params_npz_sha256"]` before any inference. | **PASS** |
| **4. Missing / Corrupted / Incompatible Artifacts** | Refuses `None` thresholds in gate config (`ValueError`), missing files (`FileNotFoundError`), SHA-256 mismatches (`ValueError`), and class-name mismatches (`ValueError`). | **PASS** |
| **5. Gate Temperature & Margin Threshold** | `_gate_probs()` divides logits by `1.6212`; `apply_abstention_policy()` enforces `tau_conf=0.0` and `tau_margin=0.30`. | **PASS** |
| **6. Exact Boundary at `0.30`** | `abstain = (p_max < 0.0) or (margin < 0.30)`: `margin == 0.30` sets `abstained=False` and passes; `margin < 0.30` abstains (`REJECTED_LOW_GATE_MARGIN`). | **PASS** |
| **7. OOD Math & Thresholds vs. E5** | Matches `e5_evaluation_summary.json` (`w=0.50`, `diag_0.01`, `e_center/e_scale`, `m_center/m_scale`, `threshold_val95=1.6579` Cotton / `1.2783` Groundnut). | **PASS** |
| **8. No Disease Call After Upstream Rejection** | Verified via `patch.object(..., "_disease_and_ood_forward").assert_not_called()` across `REJECTED_QUALITY`, `REJECTED_LOW_GATE_MARGIN`, `REJECTED_NON_PLANT`, and `REJECTED_UNSUPPORTED_CROP`. | **PASS** |
| **9. No Fabricated Disease Label on Rejection** | Every rejection status (`REJECTED_*`, `INTERNAL_ERROR`) sets `"disease_prediction": None`. | **PASS** |
| **10. Confidence vs. Severity Separation** | Only calibrated probability (`confidence`), `low_confidence`, and `confidence_note` are returned; no severity or treatment recommendations exist. | **PASS** |
| **11. Test Classification (Genuine vs. Simulated)** | In `test_reliability_pipeline.py`: `5` tests (`test_01`, `test_02`, `test_03`, `test_05`, `test_06`) execute genuine end-to-end model inference on real `test/` images; `9` tests (`test_04`, `test_07`–`test_14`) use controlled fixtures/mocks for boundaries and failure injection. | **PASS** |
| **12. Hidden Exception Handling Check** | `_load_rgb`, Gate, and Disease/OOD `try/except` blocks all return `INTERNAL_ERROR` with `disease_prediction=None` and `requires_expert_review=True` — none silently bypass a safety stage. | **PASS** |

---

## 2. Defect Found & Fixed During Audit

- **Defect Identified (Line 304 of `reliability_pipeline.py`):** If `ood_arrays` or the OOD computation produced `NaN` or `Inf`, `combined > tau_ood` in Python evaluates to `False` rather than raising, which would silently pass the OOD gate without raising an error.
- **Minimal Fix Applied:** Added an explicit finiteness assertion immediately before threshold comparison:
  ```python
  if not (np.isfinite(energy_t) and np.isfinite(maha) and np.isfinite(combined)):
      raise ValueError("Non-finite OOD score computed.")
  ```
- **Regression Test Added:** `test_ood_detector_failure_nan_fails_closed` in `test_reliability_pipeline_audit.py` injects `NaN` into `ood_arrays["cotton"]["means"]` and verifies `status == "INTERNAL_ERROR"` and `disease_prediction is None`.

---

## 3. Software Correctness vs. Real-World Reliability & Verdict

- **Isolated Software Correctness Verdict:** **PASS** (`31/31` tests passing across `test_reliability_pipeline.py`, `test_reliability_pipeline_audit.py`, `test_inference_parity.py`, and `test_gate_calibration.py`).
- **Real-World Model Reliability Distinction:** Software fail-closed correctness does **not** equate to production readiness. Real-world coverage remains bounded by sparse `soil_ground` `val`/`test` samples (`n=4`/`6`), `0` curated `unknown_disease` images, and unverified unseen-farm field validation. **Do not deploy to production.**

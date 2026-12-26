# E5-B3 Reliability Stack Integration Plan

**Date:** 2026-12-25  
**Scope:** End-to-end 4-layer reliability architecture and backward-compatible FastAPI contract (Planning Only — No production code modified).

---

## 1. End-to-End Inference Sequence

```text
Upload -> [0. Image Validation] -> [1. E5-B1 Quality Gate (224x224)] -> [2. E5-B2 Crop/Leaf Gate] -> [3. E3-A/E4 Disease Classifier] -> [4. E5-A/B1 Combined OOD] -> [5. Safe Response]
```

1. **Image Validation (`validate_and_load_rgb`):** JPEG/PNG/WebP check, `<= 10 MB`, decompression-bomb guard, EXIF transpose, RGB conversion.
2. **Layer 1 — Image Quality Gate (`224x224` float64):**
   - Computes `laplacian_var` (`< tau_blur`) and `mean_luma` (`< 35.0` or `> 225.0`) on `Resize(256, BILINEAR) -> CenterCrop(224)`.
   - Rejects severe blur/underexposure/overexposure before neural network inference.
3. **Layer 2 — 4-Class Crop/Leaf Gate (`weighted` `MobileNetV3-Small`, `T=1.6212`):**
   - Outputs calibrated probabilities over `{cotton_leaf, groundnut_leaf, other_crop_leaf, non_plant}`.
   - Enforces **hard target match** + **confidence abstention** (`p_max < tau_gate`, calibrated on `val/` only).
   - **Critical Invariant:** An image classified as `other_crop_leaf`, `non_plant`, wrong target crop (e.g. `groundnut_leaf` sent to `/predict/cotton`), or `uncertain` **never** reaches Layer 3.
4. **Layer 3 — Disease Classifier (Frozen Cotton `E3-A` `T=0.6496` / Groundnut `E4` `T=0.8007`):**
   - Single `EfficientNet-B0` forward pass yielding 1280-D penultimate embedding + logits + calibrated disease probabilities.
5. **Layer 4 — Post-Hoc OOD Rejection (`Combined Energy_T + Mahalanobis`, `w=0.50`, `diag_0.01`):**
   - Evaluates Layer 3's embedding & logits (`score > tau_ood` rejects).

---

## 2. Behavior Matrix Across All Required Scenarios

| Scenario | Layer 1 (Quality) | Layer 2 (Crop/Leaf Gate) | Layer 3 & 4 (Disease + OOD) | Final `gate_status` | Disease Prediction Returned? |
| :--- | :---: | :---: | :---: | :--- | :---: |
| **`cotton_leaf` (on `/predict/cotton`)** | Pass | `cotton_leaf` (`p >= tau_gate`) | Classifier runs; OOD `<= tau_ood` | `accepted` | **Yes** |
| **`groundnut_leaf` (on `/predict/groundnut`)** | Pass | `groundnut_leaf` (`p >= tau_gate`) | Classifier runs; OOD `<= tau_ood` | `accepted` | **Yes** |
| **`other_crop_leaf`** (or Cotton on `/predict/groundnut`) | Pass | `other_crop_leaf` (or wrong crop) | **Skipped** | `rejected_crop_mismatch` | **No** |
| **`non_plant`** | Pass | `non_plant` | **Skipped** | `rejected_non_plant` | **No** |
| **Uncertain gate prediction** (`p_max < tau_gate`) | Pass | `uncertain` | **Skipped** | `rejected_uncertain_crop` | **No** |
| **Poor-quality image** (blur / dark / overexposed) | **Reject** | **Skipped** | **Skipped** | `rejected_quality` | **No** |
| **Unsupported / unknown disease** (on valid crop leaf) | Pass | `cotton_leaf` / `groundnut_leaf` | Classifier runs; **OOD `> tau_ood`** | `rejected_ood` | **No** (safe abstention) |
| **Inference / validation failure** | Error | Error | Error | HTTP `400/413/415/500/503` | **No** |

---

## 3. Backward-Compatible FastAPI Integration Contract

Inspecting `ai-service/app/api/routes.py`, `ai-service/app/schemas/prediction.py`, and `ml/inference/predictor.py` confirms:
- Existing `PredictionResponse` requires: `success`, `crop`, `predicted_class`, `confidence`, `low_confidence`, `confidence_note`, `top_3`, `model_name`, `inference_time_ms`.
- **Non-Breaking Extension:** Add optional fields with defaults (`gate_status: str = "accepted"`, `detected_crop: Optional[str] = None`, `rejection_reason: Optional[str] = None`, `quality_flags: Optional[Dict[str, Any]] = None`) guarded by `ENABLE_RELIABILITY_GATES` (default `false` until integration tests pass).
- When a gate rejects an upload, return HTTP `200` with `success=False`, `predicted_class="rejected"`, `confidence=0.0`, `low_confidence=True`, `top_3=[]`, and populated `gate_status` + `rejection_reason`, preserving JSON schema compatibility for existing clients while preventing false disease diagnoses.

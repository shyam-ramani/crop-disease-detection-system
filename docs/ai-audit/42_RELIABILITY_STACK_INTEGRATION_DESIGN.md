# E5-B2 Reliability Stack Integration Design

**Date:** 2026-12-21  
**Inspected Inference Code:**
- [ai-service/app/api/routes.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/api/routes.py)
- [ai-service/app/schemas/prediction.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/schemas/prediction.py)
- [ai-service/app/utils/image_validation.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/utils/image_validation.py)
- [ml/inference/predictor.py](file:///c:/Users/Lenovo/smart-crop-health/ml/inference/predictor.py)

---

## 1. Current FastAPI Contract & Backward-Compatible Integration

Currently, `POST /predict/cotton` and `POST /predict/groundnut` in `ai-service/app/api/routes.py` call `validate_and_load_rgb()` and then `predictor.predict(rgb_image, top_k=3, use_temperature=True)`, returning `PredictionResponse`:
- Required existing fields: `success`, `crop`, `predicted_class`, `confidence`, `low_confidence`, `confidence_note`, `top_3`, `model_name`, `inference_time_ms`.

### Proposed Non-Breaking Contract Extension
To avoid breaking existing frontend/backend consumers, keep HTTP `200` and all existing `PredictionResponse` fields intact, adding **optional** reliability fields (defaulting to safe values when gates are disabled):
- `gate_status`: `"accepted" | "rejected_quality" | "rejected_non_plant" | "rejected_crop_mismatch" | "rejected_uncertain_crop" | "rejected_ood"`
- `detected_crop`: Optional string (`"cotton_leaf"`, `"groundnut_leaf"`, `"other_crop_leaf"`, `"non_plant"`, `"uncertain"`)
- `rejection_reason`: Optional human-readable message when `gate_status != "accepted"`
- `quality_flags`: Optional dict (`blur_score`, `mean_luma`, `passed`)

When a gate rejects an input, `success` can remain `False` (or `predicted_class = "rejected"` / `low_confidence = True`, `confidence = 0.0`, `top_3 = []`) according to a feature flag (`ENABLE_RELIABILITY_GATES=false` by default until approved).

---

## 2. Four-Layer Sequential Pipeline

1. **Image Validation (`validate_and_load_rgb`):** Format (`JPEG/PNG/WEBP`), max `10 MB`, decompression-bomb guard, EXIF transpose, RGB conversion.
2. **Layer 1 — Image Quality Gate (E5-B1 `224x224` float64):**
   - Computes `laplacian_var` (`< tau_blur`) and `mean_luma` (`< 35.0` or `> 225.0`) on the `224x224` center crop.
   - Fails fast (`< 2 ms`) before any neural network forward pass.
3. **Layer 2 — Crop / Leaf Identification Gate (`MobileNetV3-Small`):**
   - Classifies `{cotton_leaf, groundnut_leaf, other_crop_leaf, non_plant}` with temperature scaling and abstention (`uncertain`).
   - On `/predict/cotton`, only `cotton_leaf` proceeds to Layer 3; `groundnut_leaf`, `other_crop_leaf`, `non_plant`, and `uncertain` are rejected early. (Symmetric rule on `/predict/groundnut`.)
4. **Layer 3 — Disease Classifier (Frozen Cotton `E3-A` / Groundnut `E4`):**
   - Runs `EfficientNet-B0` forward pass, returning 1280-D embedding + logits + temperature-scaled probabilities.
5. **Layer 4 — Post-Hoc OOD Detector (`Combined Energy_T + Mahalanobis`):**
   - Evaluates `w * z(Energy_T) + (1 - w) * z(Mahalanobis)` on Layer 3's embedding & logits (zero extra backbone forward pass!).
   - Rejects unknown diseases and any residual off-manifold inputs that bypassed Layers 1–2.

---

## 3. Expected Outcomes Matrix (All 8 Required Scenarios)

| Input Scenario | Layer 1 (Quality) | Layer 2 (Crop/Leaf Gate) | Layer 3 (Classifier) | Layer 4 (OOD) | Final Outcome (`gate_status`) |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **1. Blurry image** | **REJECT** (`laplacian_var < tau`) | Skipped | Skipped | Skipped | `rejected_quality` (ask user to retake sharp photo) |
| **2. Non-plant image** | Pass (if sharp/lit) | **REJECT** (`non_plant`) | Skipped | Skipped | `rejected_non_plant` (no disease prediction) |
| **3. Tomato leaf** | Pass | **REJECT** (`other_crop_leaf`) | Skipped | Skipped | `rejected_crop_mismatch` (unsupported crop) |
| **4. Wheat leaf** | Pass | **REJECT** (`other_crop_leaf`) | Skipped | Skipped | `rejected_crop_mismatch` (unsupported crop) |
| **5. Cotton leaf** (on `/predict/cotton`) | Pass | **ACCEPT** (`cotton_leaf`) | Predicts disease | **PASS** (`score <= tau_ood`) | `accepted` (calibrated disease prediction) |
| **6. Groundnut leaf** (on `/predict/groundnut`) | Pass | **ACCEPT** (`groundnut_leaf`) | Predicts disease | **PASS** (`score <= tau_ood`) | `accepted` (calibrated disease prediction) |
| **7. Ambiguous crop** (e.g., partial/mixed leaf) | Pass | **ABSTAIN** (`uncertain`) | Skipped | Skipped | `rejected_uncertain_crop` (ask for clearer leaf photo) |
| **8. Unknown disease** (on Cotton/Groundnut leaf) | Pass | Pass (`cotton_leaf`/`groundnut_leaf`) | Runs | **REJECT** (`score > tau_ood`) | `rejected_ood` (novel/unrecognized symptom warning) |

*(Note: Submitting a Cotton leaf to `/predict/groundnut` or vice versa is also caught at Layer 2 as `rejected_crop_mismatch`.)*

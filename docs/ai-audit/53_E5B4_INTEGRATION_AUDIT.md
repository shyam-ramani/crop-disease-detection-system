# E5-B4 Complete AI Reliability Stack — Integration Audit

**Date:** 2026-12-25  
**Scope:** Audit of `ai-service/`, `ml/inference/`, `ml/experiments/{e5,e5b1,e5b2}/`, `ml/models/`, and `backend/src/integrations/ai/`  
**Status:** Audit Only — No code, checkpoints, or datasets modified.

---

## Part A — Inspection of Existing Implementation & Gaps

### 1. Verified Current Code & Config State

| Component | Inspected File(s) | Current Behavior on Disk | Gap vs. Target 5-Stage Reliability Stack |
| :--- | :--- | :--- | :--- |
| **Image Validation** | [ai-service/app/utils/image_validation.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/utils/image_validation.py) | Validates `JPEG/PNG/WEBP`, `<= 10 MB`, `MAX_IMAGE_PIXELS=50M`, `im.verify()`, `ImageOps.exif_transpose(im).convert("RGB")` | **Present** (no quality/blur/exposure check yet) |
| **Quality Gate (E5-B1)** | [ml/experiments/e5b1/blur_metrics.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b1/blur_metrics.py) | `224x224` `float64` `laplacian_var` + `mean_luma` (`35..225`) exists only in `ml/experiments/e5b1/` | **Missing in `ml/inference/` & `ai-service/`** |
| **Crop/Leaf Gate (E5-B2)** | [ml/experiments/e5b2/outputs/weighted/mobilenet_v3_small_gate_weighted_best.pt](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/outputs/weighted/mobilenet_v3_small_gate_weighted_best.pt) | Trained `MobileNetV3-Small` (`T=1.6212`) exists only in `ml/experiments/e5b2/outputs/` | **Missing in `ModelManager` & `ml/inference/`**; `val/`-calibrated abstention threshold (`tau_gate`) not yet exported |
| **Disease Classifiers** | [ml/inference/predictor.py](file:///c:/Users/Lenovo/smart-crop-health/ml/inference/predictor.py), [ml/models/cotton_efficientnet_b0_config.json](file:///c:/Users/Lenovo/smart-crop-health/ml/models/cotton_efficientnet_b0_config.json), [ml/models/groundnut_efficientnet_b0_config.json](file:///c:/Users/Lenovo/smart-crop-health/ml/models/groundnut_efficientnet_b0_config.json) | `load_cotton_predictor()` / `load_groundnut_predictor()` load **E0** (`T=1.0989` Cotton, `T=1.4766` Groundnut) without `preprocessing` key (falls back to `Resize((224,224))`) | **Version & Preprocessing Mismatch:** Stack requires **Cotton E3-A** (`T=0.6496`) and **Groundnut E4** (`T=0.8007`) with `Resize(256, BILINEAR) -> CenterCrop(224)` |
| **OOD Detector (E5-A/B1)** | [ml/experiments/e5/run_e5.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5/run_e5.py) | `Combined (Energy_T + Mahalanobis)` (`w=0.50`, `diag_0.01`) is computed inline from `train/` embeddings during experiment runs | **Missing serialized OOD artifact:** `means`, `prec_diag_0.01`, `e_center/e_scale`, `m_center/m_scale`, and `threshold_val95` are not exported to `.npz`/`.json`, and `CropDiseasePredictor.predict()` does not return penultimate 1280-D embeddings or logits |
| **FastAPI Routes & Schemas** | [ai-service/app/api/routes.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/api/routes.py), [ai-service/app/schemas/prediction.py](file:///c:/Users/Lenovo/smart-crop-health/ai-service/app/schemas/prediction.py) | `POST /predict/{crop}` returns `PredictionResponse` (`success=True`, `predicted_class`, `confidence`, `low_confidence`, `top_3`, `model_name`, `inference_time_ms`) | No `gate_status`, `detected_crop`, `rejection_reason`, `quality_flags`, `disease_prediction`, `model_versions`, or `requires_expert_review` |
| **Backend AI Client** | [backend/src/integrations/ai/ai.types.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/integrations/ai/ai.types.ts), [backend/src/integrations/ai/fastapi-ai.client.ts](file:///c:/Users/Lenovo/smart-crop-health/backend/src/integrations/ai/fastapi-ai.client.ts) | `fastApiCropResponseSchema` enforces **`success: z.literal(true)`** and `predicted_class: z.string().min(1)`; `inferSeverity()` maps `confidence` to `DiseaseSeverity` | **Critical Contract Constraint:** Returning HTTP `200` with `success: false` would break existing `FastApiAiClient` Zod parsing! Also note `inferSeverity()` conflates confidence with severity in existing backend code |

### 2. Exact Checkpoint & Artifact Paths
- **Cotton E3-A Classifier:** `ml/experiments/e3/outputs/e3a_label_smoothing/cotton/cotton_efficientnet_b0_e3a_best.pt` (`T = 0.6496`, 10 classes)
- **Groundnut E4 Classifier:** `ml/experiments/e4/outputs/groundnut/groundnut_efficientnet_b0_e4_best.pt` (`T = 0.8007`, 8 classes)
- **Crop/Leaf Gate (E5-B2):** `ml/experiments/e5b2/outputs/weighted/mobilenet_v3_small_gate_weighted_best.pt` (`T = 1.6212`, 4 classes)
- **E5 OOD Calibration Summary:** `ml/experiments/e5/outputs/e5_evaluation_summary.json` (`threshold_val95`: `1.6579` Cotton, `1.2783` Groundnut; `w = 0.50`, `diag_0.01`) — *note: Mahalanobis `means` and `prec_diag_0.01` must be exported cleanly for isolated integration testing*.

---

## Part B — Safe Decision Logic (9 Required Scenarios)

**Invariants:**
1. Unsupported crops and non-plant images **never** reach the Cotton/Groundnut disease classifier.
2. No disease prediction is forced if Layer 1, Layer 2, or Layer 4 rejects the input.
3. `confidence` is calibrated model probability, **not** disease severity.

| Scenario | Layer 1 (Quality) | Layer 2 (Gate) | Layer 3 (Classifier) | Layer 4 (OOD) | `gate_status` | `requires_expert_review` | Disease Output |
| :--- | :---: | :---: | :---: | :---: | :--- | :---: | :--- |
| **1. Valid Cotton leaf** (`/predict/cotton`) | Pass | `cotton_leaf` (`p >= tau_gate`) | Runs (`E3-A`) | Pass (`score <= 1.6579`) | `accepted` | `false` (or `true` if `low_confidence`) | Predicted class + calibrated confidence |
| **2. Valid Groundnut leaf** (`/predict/groundnut`) | Pass | `groundnut_leaf` (`p >= tau_gate`) | Runs (`E4`) | Pass (`score <= 1.2783`) | `accepted` | `false` (or `true` if `low_confidence`) | Predicted class + calibrated confidence |
| **3. Unsupported crop** (`other_crop_leaf` or wrong target crop) | Pass | `other_crop_leaf` / wrong crop | **Skipped** | **Skipped** | `rejected_crop_mismatch` | `true` | `None` (no disease diagnosis) |
| **4. Non-plant** (`non_plant`) | Pass | `non_plant` | **Skipped** | **Skipped** | `rejected_non_plant` | `false` | `None` (no disease diagnosis) |
| **5. Low-quality image** (blur / dark / overexposed) | **Reject** | **Skipped** | **Skipped** | **Skipped** | `rejected_quality` | `false` | `None` (prompt retake) |
| **6. Uncertain crop/leaf gate** (`p_max < tau_gate`) | Pass | `uncertain` | **Skipped** | **Skipped** | `rejected_uncertain_crop` | `true` | `None` (prompt clearer leaf photo) |
| **7. Disease classifier uncertainty** (`conf < 0.70`, OOD pass) | Pass | Pass | Runs (`low_confidence=True`) | Pass | `accepted_low_confidence` | `true` | Returned with `low_confidence=True` warning |
| **8. OOD rejection** (e.g., unknown disease on valid crop) | Pass | Pass | Runs | **Reject** (`> tau_ood`) | `rejected_ood` | `true` | `None` (safe abstention) |
| **9. Model loading / inference failure** | — | — | Error / Missing | — | `error` (HTTP `503`/`500`) | `true` | `None` |

---

## Part C — Backward-Compatible API Contract

To preserve compatibility with `backend/src/integrations/ai/ai.types.ts` (`fastApiCropResponseSchema` which requires `success: z.literal(true)`):
1. **Option 1 (Recommended for Isolated Integration Testing):** Expose a versioned route `POST /v2/predict/{crop}` returning the full `ReliabilityPredictionResponse` (HTTP `200` with `success: bool` and `disease_prediction: Optional[...]` nullable on rejection), while keeping existing `POST /predict/{crop}` untouched behind `ENABLE_RELIABILITY_GATES=false`.
2. **Option 2 (When Enabling Gates on `/predict/{crop}`):** For accepted predictions (`gate_status in {"accepted", "accepted_low_confidence"}`), return `success: true` with all existing fields plus optional additive fields (`gate_status`, `detected_crop`, `rejection_reason`, `quality_flags`, `disease_prediction`, `model_versions`, `requires_expert_review`). For rejected inputs, return HTTP `422 Unprocessable Entity` with structured detail (`gate_status`, `detected_crop`, `rejection_reason`, `quality_flags`, `requires_expert_review`) so `FastApiAiClient` never silently parses a rejected payload as a valid disease diagnosis.
3. **Member 2 Independence:** Member 2's agricultural recommendation module remains completely untouched and decoupled from classifier internals.

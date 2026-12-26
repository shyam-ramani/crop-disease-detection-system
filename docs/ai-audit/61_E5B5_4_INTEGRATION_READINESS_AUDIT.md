# E5-B5.4 Calibrated Gate Integration Readiness Audit

**Date:** 2026-12-25  
**Scope:** Audit of `calibrated_v2` config, `exported_inference.py`, `ai-service/`, and `backend/src/integrations/ai/` (Audit & Design Only — No code, configs, or checkpoints modified).

---

## 1. Verified Components

| Component | Verification Result | Evidence |
| :--- | :--- | :--- |
| **`calibrated_v2` Config & Checkpoint** | **VERIFIED** | `crop_gate_e5b2_calibrated_v2_config.json` matches `mobilenet_v3_small_gate_weighted_best.pt` (`sha_match: True`, `ef001df63fbb7cb9ae854cdfcb0ed854532442db32822199ec31cceedf051474`), 4-class order `['cotton_leaf', 'groundnut_leaf', 'other_crop_leaf', 'non_plant']`, `T = 1.6212`, `tau_conf = 0.0`, `tau_margin = 0.3`, and E1 `Resize(256, BILINEAR) -> CenterCrop(224)` preprocessing. |
| **Margin & Boundary Logic** | **VERIFIED** (`in calibrate_gate_abstention.py`) | `apply_abstention_policy()` computes `margin = probs[top1] - probs[top2]` after descending sort; abstains (`"uncertain"`) when `margin < 0.30` and accepts when `margin == 0.30`. |
| **Invalid Probabilities & Missing/Corrupt Artifacts** | **VERIFIED** | `apply_abstention_policy()` raises `ValueError` on NaN, negative, wrong-length, or non-unit-sum probabilities (`7/7` tests in `test_gate_calibration.py`). `ExportedReliabilityBundle` fails closed on missing dirs/files or corrupted `.pt` checkpoints (`4/4` tests in `test_inference_parity.py`). |
| **OOD Embeddings & Classifier Outputs** | **VERIFIED** | `ExportedReliabilityBundle.predict_disease_and_ood()` already extracts 1280-D `avgpool(features(x))` embeddings, raw `logits`, calibrated `probs`, `energy_t`, `mahalanobis`, `combined_ood_score`, and `ood_rejected` for both Cotton (`E3-A`) and Groundnut (`E4`). |
| **Upload Validation (`ai-service`)** | **VERIFIED** | `validate_and_load_rgb()` enforces `JPEG/PNG/WEBP`, `<= 10 MB`, `MAX_IMAGE_PIXELS=50M`, `im.verify()`, and `ImageOps.exif_transpose(im).convert("RGB")`. |

---

## 2. Missing Components & Exact Integration Blockers

1. **Blocker 1 — `ExportedReliabilityBundle` Hardcodes Original `null` Gate Config:**
   - `ml/experiments/e5b2/exported_inference.py` (line 55) loads `configs/crop_gate_e5b2_config.json` (`abstention_threshold: null`, no `abstention_margin_threshold`) instead of `crop_gate_e5b2_calibrated_v2_config.json`. Must support explicit config selection and fail closed if `abstention_margin_threshold` is missing/null when abstention is enabled.
2. **Blocker 2 — `predict_gate()` Does Not Execute Abstention:**
   - `ExportedReliabilityBundle.predict_gate()` (`lines 118–130`) returns raw argmax without calling `apply_abstention_policy()`.
3. **Blocker 3 — No Unified Fail-Closed Pipeline Orchestrator:**
   - `check_quality()`, `predict_gate()`, and `predict_disease_and_ood()` are standalone methods; an isolated `ReliabilityPipeline.predict(image, target_crop)` orchestrator enforcing `Quality -> Gate -> Classifier -> OOD` short-circuiting does not yet exist.
4. **Blocker 4 — No Runtime SHA-256 Verification on Load:**
   - `ExportedReliabilityBundle` does not yet verify `checkpoint_sha256` / `params_npz_sha256` at load time.
5. **Blocker 5 — Existing Backend Zod Schema (`fastApiCropResponseSchema`):**
   - `backend/src/integrations/ai/ai.types.ts` requires `success: z.literal(true)` and `predicted_class: z.string().min(1)` on `/predict/{crop}`. Returning HTTP `200` with `success: false` or `predicted_class: null` on `/predict/{crop}` would break existing backend parsing.

---

## 3. Proposed Versioned API Contract (`POST /v2/predict/{crop}`)

Keep `POST /predict/{crop}` untouched behind `ENABLE_RELIABILITY_GATES=false`. Expose `POST /v2/predict/{crop}` for isolated integration testing with:
- **Request:** `multipart/form-data` with `file` (`JPEG/PNG/WEBP`, `<= 10 MB`).
- **Success Example (`200 OK`, accepted):**
```json
{
  "success": true,
  "crop": "cotton",
  "gate_status": "accepted",
  "detected_crop": "cotton_leaf",
  "gate_confidence": 0.9961,
  "gate_margin": 0.9932,
  "rejection_reason": null,
  "quality_flags": {"laplacian_var": 148.2, "mean_luma": 118.4, "passed": true},
  "disease_prediction": {
    "predicted_class": "bacterial_blight",
    "confidence": 0.9412,
    "low_confidence": false,
    "top_3": [{"class": "bacterial_blight", "confidence": 0.9412}],
    "confidence_note": "Calibrated model confidence (temperature-scaled); not disease severity or guaranteed correctness."
  },
  "ood_metrics": {"combined_score": -0.42, "threshold": 1.6579, "rejected": false},
  "model_versions": {"quality_gate": "e5b1_v1", "crop_gate": "e5b2_calibrated_v2", "disease": "cotton_e3a", "ood": "e5a_combined_w050"},
  "requires_expert_review": false,
  "inference_time_ms": 26.4
}
```
- **Rejection Example (`200 OK` on `/v2/predict/{crop}`, never fabricates a disease label):**
```json
{
  "success": false,
  "crop": "cotton",
  "gate_status": "rejected_crop_mismatch",
  "detected_crop": "other_crop_leaf",
  "gate_confidence": 0.941,
  "gate_margin": 0.892,
  "rejection_reason": "Uploaded image appears to be an unsupported crop leaf rather than cotton.",
  "quality_flags": {"laplacian_var": 122.0, "mean_luma": 114.2, "passed": true},
  "disease_prediction": null,
  "ood_metrics": null,
  "model_versions": {"quality_gate": "e5b1_v1", "crop_gate": "e5b2_calibrated_v2", "disease": "cotton_e3a", "ood": "e5a_combined_w050"},
  "requires_expert_review": true,
  "inference_time_ms": 11.2
}
```

---

## 4. 14-Scenario Integration Test Plan

1. **Valid Cotton leaf** (`/v2/predict/cotton`) -> `accepted`, `disease_prediction` populated, `requires_expert_review: false`.
2. **Valid Groundnut leaf** (`/v2/predict/groundnut`) -> `accepted`, `disease_prediction` populated.
3. **Crop mismatch** (`cotton_leaf` sent to `/v2/predict/groundnut`) -> `rejected_crop_mismatch` at Layer 2, `disease_prediction: null`.
4. **Unsupported crop leaf** (Chilli/Tomato/Wheat) -> `rejected_crop_mismatch` at Layer 2, `disease_prediction: null`.
5. **Soil image** (`non_plant/soil_ground`) -> `rejected_non_plant` at Layer 2, `disease_prediction: null`.
6. **Hand/tool image** (`non_plant/hands_tools`) -> `rejected_non_plant` at Layer 2, `disease_prediction: null`.
7. **Insect/flower image** (`non_plant/other_objects`) -> `rejected_non_plant` / `rejected_crop_mismatch` / `rejected_uncertain_crop`, `disease_prediction: null`.
8. **Blurry leaf** (`laplacian_var < blur_min`) -> `rejected_quality` at Layer 1, Layers 2–4 skipped, `disease_prediction: null`.
9. **Low-light / overexposed leaf** (`mean_luma < 35` or `> 225`) -> `rejected_quality` at Layer 1, `disease_prediction: null`.
10. **Uncertain gate output** (`0.0 <= margin < 0.30`) -> `rejected_uncertain_crop` (`detected_crop: "uncertain"`), `disease_prediction: null`, `requires_expert_review: true`.
11. **Gate boundary (`margin == 0.30`)** -> accepted by Layer 2 (`abstained: false`) and proceeds to Layer 3.
12. **OOD / unknown disease** (`combined_score > threshold_val95`) -> `rejected_ood` at Layer 4, `disease_prediction: null`, `requires_expert_review: true`.
13. **Low disease confidence (OOD pass, `conf < 0.70`)** -> `accepted_low_confidence`, `low_confidence: true`, `requires_expert_review: true`.
14. **Corrupt / unsupported upload or missing/corrupt artifact** -> fails closed with HTTP `400`/`415`/`503` (never bypasses safety checks).

---

## 5. Rollback, Feature-Flag Strategy & Final Verdict

- **Feature Flag & Rollback:** Keep `ENABLE_RELIABILITY_GATES=false` and `POST /predict/{crop}` untouched. Run isolated integration tests in `ml/experiments/e5b2/` first, then gate `/v2/predict/{crop}` behind `ENABLE_V2_RELIABILITY_API=false`. Disabling the flag immediately reverts to baseline.
- **Final Verdict for Isolated Integration Implementation:** **CONDITIONAL GO**
  - **Conditions:** Before running isolated integration tests, implement Blockers 1–4 in an isolated `ml/experiments/e5b2/` pipeline module (explicitly loading `crop_gate_e5b2_calibrated_v2_config.json`, integrating `apply_abstention_policy(..., tau_margin=0.30)`, enforcing SHA-256 verification on load, and wiring the fail-closed `Quality -> Gate -> Disease -> OOD` orchestrator). **Not ready for production deployment.**

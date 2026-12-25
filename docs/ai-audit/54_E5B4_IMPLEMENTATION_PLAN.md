# E5-B4 Complete AI Reliability Stack — Implementation & Test Plan

**Date:** 2026-12-25  
**Scope:** Isolated integration testing plan & rollback strategy (Planning Only — No code modified yet).

---

## 1. Dependency Map & Implementation Sequence

```text
[Step 1: Export Frozen OOD & Gate Configs (isolated under ml/experiments/e5b4/)]
   ├── Cotton E3-A ckpt + OOD params (.npz/.json)
   ├── Groundnut E4 ckpt + OOD params (.npz/.json)
   └── Weighted MobileNetV3-Small gate ckpt + val-calibrated tau_gate
          │
          ▼
[Step 2: Isolated ReliabilityPipeline Module (ml/experiments/e5b4/pipeline.py)]
   ├── Layer 0: PIL EXIF + RGB + Resize(256, BILINEAR) -> CenterCrop(224)
   ├── Layer 1: E5-B1 float64 laplacian_var + mean_luma
   ├── Layer 2: MobileNetV3-Small gate + T=1.6212 + tau_gate abstention
   ├── Layer 3: E3-A (Cotton) / E4 (Groundnut) logits + 1280-D embedding
   └── Layer 4: Combined (Energy_T + Mahalanobis) OOD check
          │
          ▼
[Step 3: Isolated FastAPI / Integration Test Harness (14-Case Test Suite)]
          │
          ▼
[Step 4: Future Gated Rollout (Feature-Flagged ENABLE_RELIABILITY_GATES, separate approval required)]
```

---

## 2. Proposed Response Schema (`ReliabilityPredictionResponse`)

```json
{
  "success": true,
  "crop": "cotton",
  "predicted_class": "bacterial_blight",
  "confidence": 0.9412,
  "low_confidence": false,
  "confidence_note": "Calibrated model confidence (temperature-scaled); not a guaranteed probability of correctness.",
  "top_3": [{"class": "bacterial_blight", "confidence": 0.9412}],
  "model_name": "cotton_efficientnet_b0_e3a",
  "inference_time_ms": 24.5,
  "gate_status": "accepted",
  "detected_crop": "cotton_leaf",
  "rejection_reason": null,
  "quality_flags": {"blur_score": 142.3, "mean_luma": 118.4, "passed": true},
  "disease_prediction": {"predicted_class": "bacterial_blight", "confidence": 0.9412, "low_confidence": false},
  "model_versions": {"quality_gate": "e5b1_v1", "crop_gate": "e5b2_weighted_ep7", "disease": "cotton_e3a", "ood": "e5a_combined_w050"},
  "requires_expert_review": false
}
```

---

## 3. 14-Case Integration Test Matrix

| # | Test Case | Input Source | Expected Layer Triggered | Expected `gate_status` | Disease Prediction? | `requires_expert_review` |
| :-: | :--- | :--- | :---: | :--- | :---: | :---: |
| 1 | **Valid Cotton leaf** | Clean Cotton `test/` image on `/predict/cotton` | Pass all layers | `accepted` | **Yes** | `false` |
| 2 | **Valid Groundnut leaf** | Clean Groundnut `test/` image on `/predict/groundnut` | Pass all layers | `accepted` | **Yes** | `false` |
| 3 | **Chilli / Tomato / Wheat leaf** | `other_crop_leaf` `test/` image | Layer 2 (Gate) | `rejected_crop_mismatch` | **No** | `true` |
| 4 | **Soil image** | `non_plant/soil_ground` image | Layer 2 (Gate) | `rejected_non_plant` | **No** | `false` |
| 5 | **Hand / tool image** | `non_plant/hands_tools` image | Layer 2 (Gate) | `rejected_non_plant` | **No** | `false` |
| 6 | **Insect or flower image** | `non_plant/other_objects` image | Layer 2 (Gate) | `rejected_non_plant` or `rejected_crop_mismatch` / `rejected_uncertain_crop` | **No** | `false` / `true` |
| 7 | **Blurry leaf** | `poor_quality` blur image (`laplacian_var < tau`) | Layer 1 (Quality) | `rejected_quality` | **No** | `false` |
| 8 | **Low-light leaf** | `poor_quality` dark image (`mean_luma < 35.0`) | Layer 1 (Quality) | `rejected_quality` | **No** | `false` |
| 9 | **Unknown disease** | Synthetic/mocked off-manifold target-leaf embedding (`ood > tau_ood`) | Layer 4 (OOD) | `rejected_ood` | **No** | `true` |
| 10 | **Unsupported input** | Non-image / BMP / GIF / text file | Layer 0 (Validation) | HTTP `415` / `400` | **No** | — |
| 11 | **Corrupted image** | Truncated/corrupt JPEG bytes | Layer 0 (Validation) | HTTP `400` | **No** | — |
| 12 | **Model unavailable** | Missing/unloaded classifier or gate | Startup / Route guard | HTTP `503` | **No** | `true` |
| 13 | **OOD rejection** | High-energy / high-Mahalanobis input passing Layer 2 | Layer 4 (OOD) | `rejected_ood` | **No** | `true` |
| 14 | **Uncertain gate output** | Borderline sample with `p_max < tau_gate` | Layer 2 (Abstention) | `rejected_uncertain_crop` | **No** | `true` |

---

## 4. Rollback Strategy

- **Zero-Touch Baseline:** Keep `ml/models/*_efficientnet_b0_*`, `ml/inference/predictor.py`, and `ai-service` default behavior (`ENABLE_RELIABILITY_GATES=false`) unchanged during E5-B4 isolated integration testing.
- **Instant Toggle:** Any future `ai-service` integration must be gated behind `ENABLE_RELIABILITY_GATES` so flipping the environment variable to `false` immediately restores original `PredictionResponse` behavior without redeploying checkpoints.
- **Checkpoint Isolation:** Never overwrite `E0`–`E5B2` checkpoints; load frozen `E3-A`, `E4`, and `E5-B2` checkpoints by explicit versioned paths.

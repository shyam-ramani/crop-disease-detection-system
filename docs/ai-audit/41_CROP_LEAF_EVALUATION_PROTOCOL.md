# E5-B2 Evaluation Protocol: Crop / Leaf Identification Gate

**Date:** 2026-12-21  
**Scope:** Leakage-resistant training, calibration, and evaluation protocol for Layer 2 (`MobileNetV3-Small`)

---

## 1. Source-Aware & Duplicate-Isolated Splits

1. **Cotton & Groundnut (`cotton_leaf`, `groundnut_leaf`):**
   - Inherit the exact E1 `train` / `val` / `test` manifests (`ml/experiments/e1/data/{cotton,groundnut}/metadata.csv`) so zero E1 `test/` images ever leak into Layer 2 `train/` or `val/`.
2. **Other Crop Leaf (`other_crop_leaf`):**
   - Deduplicate `chilli_mendeley` (`resized_raw_images` only), `wheat_mendeley_leaf`, `wheat_mendeley_nitrogen_leaf_rust`, `tomato_mendeley_real_world`, `tomato_mendeley_khan`, and `plantdoc` (excluding `Bell_pepper`) using SHA-256 + `dHash <= 5` (`dup_group_id` grouping).
   - **Source-Aware Holdout:** Reserve at least **one entire unseen source** (e.g., `tomato_mendeley_khan` + `plantdoc` subset or `wheat_mendeley_leaf`) strictly in `test/` to measure cross-source unsupported crop rejection, while splitting remaining sources by `dup_group_id` (`70% train / 15% val / 15% test`).
3. **Non-Plant (`non_plant`):**
   - Split by **independent source/category provenance** (`~50% train / 25% val / 25% test`) with SHA-256 + `dHash <= 5` deduplication so no near-duplicate scenes cross splits.

---

## 2. Calibration & Confidence-Based Abstention (Validation-Only)

- **No Test-Set Tuning:** Model checkpoint selection (val Macro F1), temperature scaling ($T_{\text{gate}}$), and abstention thresholds ($\tau_{\text{gate}}, \delta_{\text{gate}}$) are fitted **exclusively on `val/`**.
- **5th Outcome (`uncertain / ambiguous`):** Rather than forcing a hard argmax on borderline inputs, abstain as `uncertain` when calibrated max probability $p_{\max} < \tau_{\text{gate}}$ OR top-2 probability margin $p_{(1)} - p_{(2)} < \delta_{\text{gate}}$, calibrated on `val/` to keep Cotton/Groundnut false rejection `<= 2.0%`.

---

## 3. Required Evaluation Metrics (Measured on Untouched `test/`)

| Metric | Definition / Target |
| :--- | :--- |
| **Per-Crop Precision & Recall** | Precision, recall, and F1 for `cotton_leaf`, `groundnut_leaf`, `other_crop_leaf`, `non_plant` |
| **Non-Plant False Acceptance Rate (FAR)** | Fraction of `non_plant` test images predicted as `cotton_leaf` or `groundnut_leaf` (Target: `<= 2.0%`) |
| **Unsupported Crop FAR** | Fraction of `other_crop_leaf` test images predicted as `cotton_leaf` or `groundnut_leaf` (Target: `<= 3.0%`) |
| **Cotton / Groundnut FRR** | Fraction of true `cotton_leaf` / `groundnut_leaf` test images rejected as `other_crop`, `non_plant`, or `uncertain` (Target: `<= 2.0%`) |
| **Selective Coverage** | Fraction of test images passing abstention (`p_max >= tau_gate`) |
| **Endpoint Mismatch Check** | Verify `/predict/cotton` rejects `groundnut_leaf` (wrong target crop) and `/predict/groundnut` rejects `cotton_leaf` |

---

## 4. Independent Field-Validation Set Design

Because Cotton and Groundnut each only have 2 Mendeley source datasets on disk, Layer 2 must also be evaluated on an **independent external field-validation set** (never used in training or threshold tuning):
- **Target Size:** `>= 50` Cotton field photos, `>= 50` Groundnut field photos, `>= 50` other-crop field photos (e.g., Chilli/Tomato/Wheat from unseen farms/cameras), and `>= 50` real farm non-plant photos (soil, hands, tools, sky).
- **Capture Diversity:** Varying smartphone cameras, natural sunlight/shade, partial occlusion, and cluttered soil/canopy backgrounds.

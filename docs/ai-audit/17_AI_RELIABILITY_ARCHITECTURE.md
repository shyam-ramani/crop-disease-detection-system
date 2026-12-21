# 17 — Reliable AI Diagnosis Pipeline Architecture

> **Core Safety Principle:** A crop disease system must **abstain** rather than hallucinate a confident diagnosis on unrecognized, unsupported, or low-quality images. **A softmax confidence threshold alone (`< 0.70`) does NOT solve out-of-distribution (OOD) detection** (Hendrycks & Gimpel, 2017; Liu et al., 2020).

---

## 1. End-to-End 5-Stage Safe Inference Pipeline

```mermaid
flowchart TD
    IN["Uploaded Image Bytes"] --> S1["Stage 1: Image Quality Validation"]
    S1 -->|"Corrupt / wrong MIME / >10 MB"| E400["Reject: 400 / 413 / 415"]
    S1 -->|"Blurry / too dark / overexposed / too small"| R_QUAL["Safe Abstain: QUALITY_LOW (Ask to retake)"]
    S1 -->|"Pass"| S2["Stage 2: Supported Crop & Leaf Verification"]
    S2 -->|"Non-leaf / background / unsupported crop"| R_CROP["Safe Abstain: UNSUPPORTED_OR_NON_LEAF"]
    S2 -->|"Matches selected crop"| S3["Stage 3: Crop-Specific Disease Classification"]
    S3 --> S4["Stage 4: Multi-Signal Uncertainty & OOD Assessment"]
    S4 -->|"High Energy / High Mahalanobis / Low Calibrated Prob / High Entropy"| R_UNC["Safe Abstain: UNCERTAIN_DIAGNOSIS"]
    S4 -->|"In-Distribution & Reliable"| S5["Stage 5: Safe Prediction Response + Disclaimer"]
```

---

## 2. Stage-by-Stage Specification

### Stage 1: Image Quality Validation (FastAPI, Zero ML Cost)
- **Already implemented:** MIME/format check (`JPEG`/`PNG`/`WEBP`), byte size limit (`10 MB`), decompression bomb guard (`50 MP`), `ImageOps.exif_transpose()`, RGB conversion.
- **To add:**
  - **Minimum resolution:** reject if `min(width, height) < 128 px`.
  - **Blur check (Laplacian variance):** grayscale resize to `256px` short side, flag `blur_score < T_blur` (calibrate `T_blur` on real smartphone photos; note `35.0` is the current audit baseline).
  - **Exposure check (mean luminance):** flag `< 35` (underexposed/dark) or `> 225` (washed out/overexposed).
- **Output on fail:** Return `status: "RETAKE_REQUIRED"` with a human-readable hint (e.g., *"Image appears too blurry. Hold steady 20–30 cm from the leaf."*).

### Stage 2: Supported Crop & Leaf Gate (Lightweight CNN)
- **Model:** `MobileNetV3-Small` or `EfficientNet-B0` (~2–4M params, `< 15 ms` CPU).
- **Classes:** `cotton`, `groundnut`, *(future: `wheat`, `chilli`, ...)*, **`other_crop`** (PlantDoc other species), **`non_leaf`** (COCO/ImageNet soil, hands, tools, sky, buildings).
- **Behavior:**
  - If predicted `non_leaf` → return `status: "NOT_A_LEAF"`.
  - If predicted crop ≠ user-selected crop (with high gate confidence) → return `status: "CROP_MISMATCH"` suggesting the detected crop instead of forcing the wrong model.

### Stage 3: Disease Classification (Improved EfficientNet-B0)
- Unified preprocessing between training and inference: `ImageOps.exif_transpose()` → aspect-preserving `Resize(256)` + `CenterCrop(224)` → `ToTensor` → ImageNet normalization.
- Exported to **ONNX Runtime** (eliminates `pickle` / `torch.load(weights_only=False)`).

### Stage 4: Multi-Signal Uncertainty & OOD Assessment
Replace the single `< 0.70` softmax threshold with a **3-signal decision rule** tuned on `val/` + known OOD negatives:
1. **Temperature-Scaled Softmax Probability (`MSP`):** `p_max = max(softmax(z / T))` — baseline (Hendrycks & Gimpel, 2017; Guo et al., 2017).
2. **Free Energy Score (Liu et al., 2020):**
   `E(x) = -T * log(sum(exp(z_i / T)))`
   Lower energy = more in-distribution; high energy flags unknown diseases and OOD textures even when softmax peaks sharply.
3. **Feature-Space Mahalanobis Distance (Lee et al., 2018):**
   Compute distance from the penultimate EfficientNet embedding `f(x)` to the nearest class centroid `(μ_c, Σ)` fit on `train/`. Directly catches images far from any seen disease cluster.

**Decision Policy:**
- **Abstain (`UNCERTAIN_DIAGNOSIS`)** if **any** OOD signal triggers (`E(x) > τ_E` OR `d_M(x) > τ_M`) **OR** calibrated `p_max < τ_conf` (e.g., `0.70`).
- **Low-Confidence Warning** if in-distribution but `0.70 ≤ p_max < 0.85` (or top-2 margin `p_1 - p_2 < 0.15`).
- **Normal Prediction** otherwise — still accompanied by the mandatory disclaimer.

### Stage 5: Safe Prediction Response Contract
Extend the JSON response backward-compatibly with:
- `prediction_status`: `"CONFIDENT" | "LOW_CONFIDENCE" | "UNCERTAIN" | "RETAKE_REQUIRED" | "UNSUPPORTED_CROP" | "NOT_A_LEAF"`
- `quality_checks`: `{ passed, blur_score, mean_luma, issues[] }`
- `crop_gate`: `{ detected_crop, confidence, matches_selected }`
- `uncertainty`: `{ calibrated_confidence, energy_score, ood_flag, top1_top2_margin }`
- `severity_note`: `"NOT_ASSESSED"` (decoupled from model confidence until a true lesion-area model or farmer severity input exists)
- `disclaimer`: `"AI-generated estimate. Verify with field observations or a local agronomist before treatment."`

---

## 3. Prioritized Implementation Roadmap (Two-Member Team)

| Priority | Step | Effort | Value |
| :---: | --- | :---: | --- |
| **P0** | Run **Experiment E1** (fix EXIF, resize consistency, black rotation corners, quarantine cross-class dup conflicts, online augmentation) | 1–2 days | High |
| **P0** | Build **initial external `field_test/` set** (`150–250` smartphone photos/crop + `150` OOD negatives) | 1–2 weeks | Critical |
| **P1** | Implement **Stage 1 Image Quality Gate** in `ai-service/` (no training required!) | 0.5 day | High |
| **P1** | Run **Experiments E2 & E3** (strong online aug + label smoothing + discriminative LR) & evaluate on `field_test/` | 2–3 days | High |
| **P1** | Implement **Stage 4 Energy + Mahalanobis OOD detector** (**Experiment E5**) | 1–2 days | Critical |
| **P2** | Train **Stage 2 Crop/Leaf Gate** (`MobileNetV3-Small`) using local datasets + COCO/ImageNet negatives | 2–3 days | Critical |
| **P2** | Decouple `severity` from `confidence` & replace hardcoded recommendations with DB knowledge base | 2–3 days | High |
| **P3** | Run **E4 (Focal Loss)** & **E6 (TTA)** ablations; export winners to **ONNX Runtime** | 2–3 days | Medium |

---

## 4. Scientific References
1. **Hendrycks & Gimpel (2017)**, *A Baseline for Detecting Misclassified and Out-of-Distribution Examples in Neural Networks*, ICLR 2017.
2. **Guo, Pleiss, Sun & Weinberger (2017)**, *On Calibration of Modern Neural Networks*, ICML 2017.
3. **Lee, Lee, Lee & Shin (2018)**, *A Simple Unified Framework for Detecting Out-of-Distribution Samples and Adversarial Attacks*, NeurIPS 2018.
4. **Liu, Wang, Owens & Li (2020)**, *Energy-based Out-of-Distribution Detection*, NeurIPS 2020.
5. **Mohanty, Hughes & Salathé (2016)**, *Using Deep Learning for Image-Based Plant Disease Detection*, Frontiers in Plant Science.
6. **Ferentinos (2018)**, *Deep Learning Models for Plant Disease Detection and Diagnosis*, Computers and Electronics in Agriculture.
7. **Singh et al. (2020)**, *PlantDoc: A Dataset for Visual Plant Disease Detection*, ACM CoDS-COMAD 2020.
8. **Müller, Kornblith & Hinton (2019)**, *When Does Label Smoothing Help?*, NeurIPS 2019.

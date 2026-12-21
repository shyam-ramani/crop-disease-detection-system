# 08 — Real-World Reliability & Safety

## 1. Current System Behavior vs. Real-World Failure Modes

| Failure Mode | Current Behavior | Risk Level | Recommended Mitigation |
| --- | --- | :---: | --- |
| **Unknown disease (not in training classes)** | Forced closed-set softmax assigns probabilities summing to 1.0 across existing classes. | **CRITICAL** | Add energy-based / Mahalanobis OOD score + `"Uncertain / Unknown condition"` abstention state. |
| **Unsupported crop (e.g., tomato uploaded to Cotton endpoint)** | Runs Cotton CNN and returns a Cotton disease label (potentially > 0.90 confidence). | **CRITICAL** | Add a Crop Identifier + `"Non-crop / Unsupported"` gate model before disease inference. |
| **Non-leaf / random photo (hand, soil, sky, car)** | Same — forced Cotton/Groundnut label. | **CRITICAL** | Binary `Leaf / Non-leaf` or multi-class gate including `background/other` class (ImageNet/COCO negatives). |
| **Healthy leaves** | Groundnut misclassifies `12/229` healthy as `early_leaf_spot` and `17/132` `early_leaf_spot` as `healthy`. | **HIGH** | Collect more early-stage & healthy field images; use focal loss / harder negative mining & threshold tuning to reduce false negatives on diseased leaves. |
| **Multiple diseases on one leaf (co-infection)** | Single-label `CrossEntropyLoss` + `softmax` cannot represent two concurrent diseases (only Groundnut has a manual `leaf_spot_combined` class). | **MEDIUM** | Future upgrade: multi-label `BCEWithLogitsLoss` + sigmoid outputs for co-occurring stresses. |
| **Poor-quality images (blur, dark, overexposed, tiny leaf)** | FastAPI checks file format, bytes, and decompression bomb (`50 MP`), **not** blur or exposure. | **HIGH** | Add pre-inference quality gate in FastAPI: Laplacian blur variance check, brightness histogram check, minimum resolution check (e.g. `≥ 128×128`), returning actionable prompt to retake photo. |
| **Different lighting & cameras** | Trained with only `±8%` brightness/contrast offline augmentation. | **HIGH** | Add online `ColorJitter`, random gamma, white-balance jitter, JPEG compression noise, and `RandomResizedCrop`. |
| **Background variations** | Model may exploit dataset-specific background clues (soil color, hands, paper). | **HIGH** | Evaluate with **Grad-CAM** saliency maps to confirm attention focuses on leaf lesions rather than backgrounds; add background augmentation. |
| **Regional crop varieties** | Trained solely on Bangladesh (Cotton) and India (Groundnut) data. | **HIGH** | Build a geographically diverse external validation set before global rollout. |
| **Out-of-distribution calibration** | Temperature scaling (`T = 1.0989` / `1.4766`) only guarantees calibration **in-distribution**. | **HIGH** | Always pair calibrated confidence with an OOD detector and never present confidence as a correctness guarantee. |

## 2. Recommended Multi-Stage Guardrail Pipeline

```mermaid
flowchart LR
    IMG["Uploaded Image"] --> Q["1. Quality Gate (blur, brightness, min size)"]
    Q -->|Fail| RETAKE["Return: 'Retake clearer photo'"]
    Q -->|Pass| CROP["2. Crop / Leaf Gate (supported crops + other)"]
    CROP -->|Non-leaf / Unsupported| REJECT["Return: 'Unsupported crop or non-leaf image'"]
    CROP -->|Supported| DIS["3. Disease Classifier (EfficientNet-B0)"]
    DIS --> OOD["4. OOD & Uncertainty Check (Energy / Mahalanobis + Calibrated Prob)"]
    OOD -->|OOD / Low Confidence| ABSTAIN["Return: 'Uncertain — consult agronomist'"]
    OOD -->|In-Distribution & Confident| RESULT["Return: Top-3 + Disclaimer + Recommendations"]
```

## 3. Principle: Abstention Over Hallucination

A reliable agricultural AI system must **never** confidently fabricate a disease diagnosis on an unrecognized image. Returning `"Unable to confidently identify — please retake a clear photo or consult a local agricultural extension officer"` is far safer than triggering unnecessary pesticide application.

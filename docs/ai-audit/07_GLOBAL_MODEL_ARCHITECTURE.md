# 07 — Global Model Architecture Research

## 1. Comparative Evaluation of 7 Architectural Approaches

| Approach | Accuracy | Generalization | Inference Latency | Memory (RAM/VRAM) | Training Cost | Scalability (15+ crops) | Ease of Adding New Crop | Deployment Complexity |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **1. Separate model per crop** *(current)* | High (specialized) | Moderate (narrow per-crop data) | Low (1 model runs) | **Poor** at scale (`N × 16 MB` resident) | Low per crop | Poor (`15+` checkpoints to maintain) | **High** (retrain only new crop) | Moderate–High |
| **2. Single flat multi-crop model** | Moderate–High | Moderate (cross-crop visual confusion) | Very Low (1 pass) | **Best** (1 model) | High (full retrain per new crop) | Good | **Low** (must retrain everything) | **Low** |
| **3. Crop ID → Crop-specific disease model** *(recommended Stage 1)* | **High** | Good (stops wrong-crop inputs!) | Low–Med (2 tiny passes) | Moderate (lazy load / LRU cache) | Low per crop | Good (with LRU cache) | **High** | Moderate |
| **4. Hierarchical multi-task (Shared backbone + Crop head + Disease heads)** *(recommended Stage 2)* | **High** | **Best** (shared foliar representations) | **Low** (1 forward pass) | **Very Good** (1 backbone + tiny heads) | Medium | **Best** | **High** (fine-tune new head) | **Low–Med** |
| **5. Vision Transformer (ViT / Swin)** | High (with large data) | High (global context) | Med–High (heavier on CPU) | High | **High** (data & GPU hungry) | Good | Moderate | Med–High |
| **6. EfficientNet-B0 / B2 / ConvNeXt-Tiny** | **High** | Good (fine-grained lesion texture) | **Low** (~22–26 ms CPU on B0) | **Very Low** (`~16 MB` / `70 MB` VRAM) | **Low** | Very Good | High | **Low** |
| **7. Hybrid CNN + Transformer** | High | Good | Med–High | Med–High | High | Good | Moderate | High |

## 2. Recommended Architecture for Smart Crop Health

### Short-Term (Two-Member Student Team, CPU/Single-GPU Budget)
**Approach 3: Crop Validator / Identifier Gate + Crop-Specific EfficientNet-B0 (with optional ONNX Runtime)**
- Keeps your already-trained `cotton_efficientnet_b0` and `groundnut_efficientnet_b0` intact.
- Adds a lightweight **Crop Gate** (`EfficientNet-B0` or `MobileNetV3-Small`) trained on supported crops + an `"other / non-leaf"` class.
  - Prevents users from uploading a tomato leaf or random photo to `/predict/cotton` and receiving a confident cotton disease label.
- Add **Wheat** and **Chilli** as independent EfficientNet-B0 models using the datasets already on disk.
- Export to **ONNX** later for faster CPU inference and safe model loading (no `pickle` / `weights_only=False`).

### Medium-Term (Scaling to 8–15+ Crops Globally)
**Approach 4: Hierarchical Multi-Task Architecture (Shared `ConvNeXt-Tiny` / `EfficientNetV2-S` backbone + Crop head + Per-crop Disease heads)**
- Shares low/mid-level visual features (leaf veins, chlorosis, necrosis, fungal pustules, water-soaked lesions) across all crops — dramatically improving sample efficiency for rare classes like Groundnut `rosette_virus` (`n = 95`).
- Single forward pass computes both:
  - `crop_logits` → identifies the crop & verifies against user selection.
  - `disease_logits[crop]` → outputs calibrated disease probabilities only for the valid crop taxonomy.
- Naturally integrates an **Out-of-Distribution (OOD) embedding distance check** (Mahalanobis distance or cosine similarity against per-class centroids on the shared backbone features).

## 3. Why Not Pure ViT Right Now?
- Standard ViT-B/16 (`~86M` params, `~330 MB`) requires substantially more training data and GPU memory than EfficientNet-B0 (`4.02M` params, `15.6 MB`).
- On small regional field datasets (`1,800–4,800` images/crop), ViTs overfit faster than CNNs without large-scale pretraining or heavy regularization.
- Benchmark literature confirms hybrid/MoE ViTs excel in **cross-domain OOD generalization** once you have large, multi-source field datasets — making them a strong **Phase 5+** research upgrade, not a Phase 1 replacement.

## 4. References
- Tan & Le (2019), *EfficientNet: Rethinking Model Scaling for Convolutional Neural Networks*, ICML 2019.
- Guo et al. (2017), *On Calibration of Modern Neural Networks*, ICML 2017.
- Singh et al. (2020), *PlantDoc: A Dataset for Visual Plant Disease Detection*, ACM CoDS-COMAD 2020.
- Hughes & Salathé (2015), *An open access repository of images on plant health to enable the development of mobile disease diagnostics*, arXiv:1511.08060.

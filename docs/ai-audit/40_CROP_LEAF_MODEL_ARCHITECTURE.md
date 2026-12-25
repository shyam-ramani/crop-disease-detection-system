# E5-B2 Model Architecture Research: Crop / Leaf Identification Gate

**Date:** 2026-12-21  
**Scope:** Lightweight architecture comparison for Layer 2 (`cotton_leaf`, `groundnut_leaf`, `other_crop_leaf`, `non_plant` + abstention)

---

## 1. Candidate Architecture Comparison

Parameter counts verified directly from `torchvision.models` (`weights=None` in `ml\.venv`):

| Architecture | Parameters | Approx. FP32 Checkpoint | Input Size | Relative CPU Latency | Relative GPU Latency (GTX 1650) | Pretraining & Ecosystem | Open-Set Behavior |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| **`MobileNetV3-Small`** | **2,542,856** | **~9.7 MB** | `224x224` | **Fastest (~8–15 ms)** | **< 3 ms** | ImageNet-1K (`torchvision`) | Good 4-class separability + requires confidence/OOD abstention |
| `ShuffleNetV2_x1_0` | 2,278,604 | ~8.7 MB | `224x224` | Very fast (~10–18 ms) | < 3 ms | ImageNet-1K (`torchvision`) | Slightly weaker fine-grained leaf texture features |
| `EfficientNet-B0` | 5,288,548 | ~20.2 MB | `224x224` | Moderate (~20–35 ms) | ~4–6 ms | ImageNet-1K (`torchvision`) | Strong features, but 2× size/CPU cost on top of Layer 3 |
| `MobileNetV3-Large` | 5,483,032 | ~21.0 MB | `224x224` | Moderate (~18–30 ms) | ~4–5 ms | ImageNet-1K (`torchvision`) | Over-parameterized for a 4-class coarse gate |
| Zero-Shot CLIP (`ViT-B/32`) | ~151M | ~580 MB | `224x224` | Slow (~150–300 ms) | ~12–20 ms | OpenCLIP / external dependency | Strong open-set, but prohibitive RAM/disk/CPU cost and new dependency |

---

## 2. Deployment & Infrastructure Fit

- **Existing Infrastructure (`ai-service/` + `ml/inference/`):**
  - `ai-service` currently loads two `EfficientNet-B0` checkpoints (`~20 MB` each) and runs on either CUDA (GTX 1650, 4 GB VRAM) or CPU fallback (`CropDiseasePredictor` in `ml/inference/predictor.py`).
  - Layer 2 runs **on every single request** before Layer 3. Adding another `5.3M+` param model or a `151M` CLIP model would noticeably increase CPU latency and memory footprint, whereas `MobileNetV3-Small` adds only **~9.7 MB** (`2.54M` params) and runs in a few milliseconds on CPU/GPU while sharing the exact `224x224` `Resize(256, BILINEAR) -> CenterCrop(224)` tensor already prepared for Layer 3.
- **Training Requirements:**
  - Two-stage fine-tuning (frozen backbone warmup + full fine-tune with AdamW & cosine LR, ~15–20 epochs) trains in **< 10 minutes on GTX 1650** with batch size 32 and FP16/AMP, using zero new Python dependencies.
- **Open-Set Limitations:**
  - A closed-set 4-class `MobileNetV3-Small` classifier (`cotton_leaf`, `groundnut_leaf`, `other_crop_leaf`, `non_plant`) can still be overconfident on unseen crops or ambiguous close-ups. Therefore, Layer 2 **must** pair `MobileNetV3-Small` with:
    1. Validation-only temperature scaling ($T_{\text{gate}}$).
    2. Confidence-based abstention (`uncertain / ambiguous` if $\max_c p_c < \tau_{\text{gate}}$ or margin $p_{(1)} - p_{(2)} < \delta_{\text{gate}}$).
    3. Downstream Layer 4 (`Combined Energy_T + Mahalanobis`) as the residual safety net.

---

## 3. Architecture Recommendation

**Recommended Architecture: `MobileNetV3-Small` (ImageNet-1K pretrained, 4-class head + temperature-scaled abstention)**

- **Why not `EfficientNet-B0` or CLIP?** Crop/leaf routing (`cotton` vs `groundnut` vs `other_crop` vs `non_plant`) is a coarse botanical/texture task compared to 10-class disease grading. `MobileNetV3-Small` cuts parameter count and model size by **>50%** vs `EfficientNet-B0` (`2.54M` vs `5.29M`), minimizes CPU fallback latency in FastAPI, and requires zero new dependencies.

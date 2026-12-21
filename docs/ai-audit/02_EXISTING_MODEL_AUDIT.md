# 02 — Existing Model Audit

> **Status:** Verified from `ml/models/*.json`, `ml/models/*.pt` file sizes, `ml/evaluation/*`, and `ml/inference/predictor.py`.

## 1. Inventory of Model Artifacts on Disk (`ml/models/`)

Four trained model checkpoints exist on disk. **Only the two EfficientNet-B0 checkpoints are served by FastAPI.** ResNet18 checkpoints were trained as baselines for comparison and are not loaded in production.

| Artifact | Crop | Architecture | Classes | Served by FastAPI | Checkpoint Size | Params |
| --- | --- | --- | ---: | :---: | ---: | ---: |
| `cotton_efficientnet_b0_best.pt` + `_config.json` | Cotton | `efficientnet_b0` | 10 | **Yes** | 16,387,794 B (15.63 MB) | 4.02 M |
| `groundnut_efficientnet_b0_best.pt` + `_config.json` | Groundnut | `efficientnet_b0` | 8 | **Yes** | 16,378,710 B (15.62 MB) | 4.02 M |
| `cotton_resnet18_best.pt` + `_config.json` | Cotton | `resnet18` | 10 | No (baseline) | 44,807,844 B (42.73 MB) | 11.18 M |
| `groundnut_resnet18_best.pt` + `_config.json` | Groundnut | `resnet18` | 8 | No (baseline) | 44,804,126 B (42.73 MB) | 11.18 M |

## 2. Production Model Class Labels

### Cotton (`cotton_efficientnet_b0`, 10 classes)
Ordered alphabetically as sorted in `ml/training/dataset.py`:
1. `alternaria_leaf_spot` *(fungal disease)*
2. `bacterial_blight` *(bacterial disease)*
3. `curl_virus` *(viral disease)*
4. `fusarium_wilt` *(fungal disease)*
5. `healthy` *(healthy)*
6. `herbicide_growth_damage` *(abiotic stress)*
7. `leaf_hopper_jassids` *(pest/insect damage)*
8. `leaf_reddening` *(mixed/uncertain stress — not confirmed infectious disease)*
9. `leaf_variegation` *(mixed/uncertain stress — not confirmed infectious disease)*
10. `verticillium_wilt` *(fungal disease)*

### Groundnut (`groundnut_efficientnet_b0`, 8 classes)
1. `alternaria_leaf_spot` *(fungal disease)*
2. `early_leaf_spot` *(fungal disease)*
3. `healthy` *(healthy)*
4. `late_leaf_spot` *(fungal disease)*
5. `leaf_spot_combined` *(fungal disease — source dataset merged early/late leaf spot)*
6. `nutrition_deficiency` *(abiotic stress)*
7. `rosette_virus` *(viral disease — very small sample count)*
8. `rust` *(fungal disease)*

## 3. Inference Logic Verification

In `ml/inference/predictor.py`:
- Instantiates `torchvision.models.efficientnet_b0(weights=None)` and replaces `model.classifier[1]` with `nn.Linear(in_features, len(class_names))`.
- Validates that `ckpt["class_names"] == config["class_names"]` at load time.
- Preprocesses inputs with:
  1. `Resize((224, 224))` (note: stretches non-square images without center-crop or aspect-ratio padding).
  2. `ToTensor()` (`[0, 1]`).
  3. `Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])`.
- Applies **temperature scaling**: `probs = softmax(logits / T)` where:
  - Cotton: `T = 1.0989`
  - Groundnut: `T = 1.4766`
- Flags `low_confidence = (top1_confidence < 0.70)`.

## 4. Checkpoint Contents & Security Note

Per `ml/training/train_baseline.py`, each `.pt` file stores a Python dict containing:
- `model_state_dict`
- `class_names`
- `arch`
- `crop`
- `val_macro_f1`
- `epoch`
- `config`

Loading uses `torch.load(..., weights_only=False)` because `class_names` and `config` dicts are serialized inside the pickle. For untrusted/remote environments, exporting to `safetensors` or ONNX is safer.

## 5. Key Limitations of Current Models

- **Closed-set softmax:** Both models must assign 100% probability mass across their 10 (or 8) known classes. Uploading a tomato leaf, blurry photo, hand, or unknown cotton disease produces a confident class label (sometimes ≥ 0.70).
- **Single-label only:** Cannot detect co-infections (e.g., rust + late leaf spot on the same leaf).
- **No aspect-ratio preservation:** Non-square smartphone images are squashed to `224×224`, distorting lesion geometry.
- **Ambiguous/merged labels:** Groundnut keeps `leaf_spot_combined` separate from `early_leaf_spot` and `late_leaf_spot`; Cotton includes `leaf_reddening` and `leaf_variegation` (non-specific stress labels).
- **Geographic narrowness:** Cotton originates solely from Bangladesh Mendeley datasets; Groundnut originates solely from India Mendeley datasets.

# 24 — Experiment E3 Plan: Training Optimization (Label Smoothing & Discriminative Learning Rates)

> **Status:** **PLANNING ONLY — DO NOT IMPLEMENT OR TRAIN UNTIL REVIEWED.**
> **Primary Baseline Reference:** Experiment **E1** (`Cotton Macro F1 = 0.9676`, `Groundnut Macro F1 = 0.9375`).
> **Note:** E2 (`0.9587` / `0.9311` Macro F1) did not beat E1; E3 builds directly on **E1** and **excludes** E2's `RandomResizedCrop` and `ColorJitter`.

---

## 1. Exact Experiment Configurations

All E3 runs reuse the exact **E1** dataset manifests (`ml/experiments/e1/data/{cotton,groundnut}/metadata.csv`), `EfficientNet-B0` (`IMAGENET1K_V1`), E1 preprocessing (`load_rgb_exif` + `Resize(256, BILINEAR) → CenterCrop(224)`), E1 online train-only augmentation (`RandomHorizontalFlip(p=0.5)` + `ReflectRotate(±10°)`), inverse-sqrt class weights, `batch_size=32`, `seed=42`, `AdamW(weight_decay=1e-4)`, `Stage 1 = 4` epochs (`lr=1e-3`), `Stage 2 = 12` epochs (`CosineAnnealingLR(T_max=12)`, early stopping `patience=4` on `val_macro_f1`).

| Run ID | Technique Tested | `CrossEntropyLoss` `label_smoothing` | Stage 2 `features[5:]` LR | Stage 2 `classifier` LR | Output Subdirectory |
| --- | --- | ---: | ---: | ---: | --- |
| **E1** *(ref)* | Clean Baseline | `0.0` | `2e-4` | `2e-4` | `ml/experiments/e1/outputs/{crop}/` |
| **E3-A** | Label Smoothing only | **`0.05`** | `2e-4` | `2e-4` | `ml/experiments/e3/outputs/e3a_label_smoothing/{crop}/` |
| **E3-B** | Discriminative LRs only | `0.0` | **`5e-5`** *(4× lower)* | **`2e-4`** | `ml/experiments/e3/outputs/e3b_discriminative_lr/{crop}/` |
| **E3-C** | Combined *(conditional)* | **`0.05`** | **`5e-5`** | **`2e-4`** | `ml/experiments/e3/outputs/e3c_combined/{crop}/` |

**Gating Rule for E3-C:** Execute **E3-C** *only if* E3-A and/or E3-B show measurable improvements (or complementary gains across Macro F1, ECE, and target error pairs) over E1.

---

## 2. Hyperparameter Choices & Justification

1. **Why test E3-A and E3-B independently first?**
   - Changing loss smoothing and backbone learning rate simultaneously conflates optimization dynamics with regularization/calibration effects. Separate ablations isolate which factor reduces Groundnut overfitting (`train_loss=0.0201` vs `val_loss=0.2884` in E1) and Cotton/Groundnut calibration error.
2. **Label Smoothing = `0.05` (E3-A):**
   - Standard `0.10` is often too aggressive for fine-grained 8–10 class pathology with subtle visual differences (`early_leaf_spot ↔ healthy`, `bacterial_blight ↔ healthy`). `0.05` softens overconfident logits caused by residual Mendeley label noise while preserving class separation (Müller et al., 2019).
   - *Calibration note:* Softened logits change optimal temperature `T`, so `T` must be re-fitted strictly on `val/` logits for every run.
3. **Discriminative Stage 2 LRs: `features[5:] = 5e-5`, `classifier = 2e-4` (E3-B):**
   - In E1, unfreezing `features[5:]` at `2e-4` caused rapid memorization (`train_f1 > 0.99` by epoch 12). Lowering the backbone LR by `4×` (`5e-5`) preserves pretrained ImageNet edge/texture filters while allowing the classifier head (`2e-4`) to adapt to crop-specific lesions.
   - `CosineAnnealingLR` scales both parameter groups proportionally down to `0` over `12` epochs.

---

## 3. Files to Create (Upon Approval)

- `ml/experiments/e3/__init__.py`
- `ml/experiments/e3/train_e3.py` (reuses `ml/experiments/e1/transforms.py` and `load_e1_splits`; adds `--variant {e3a,e3b,e3c}`)
- `ml/experiments/e3/evaluate_e3.py` (evaluates on untouched E1 `test/`, fits validation-only `T`, saves `evaluation.json`, `confusion_matrix.png`, `training_curves.png`)
- `ml/experiments/e3/outputs/{e3a_label_smoothing,e3b_discriminative_lr,e3c_combined}/{cotton,groundnut}/`
- Reports after execution: `docs/ai-audit/25_E3_IMPLEMENTATION_REPORT.md`, `docs/ai-audit/26_E3_EVALUATION_RESULTS.md`

---

## 4. Planned Training & Evaluation Commands

```powershell
# E3-A: Label Smoothing (0.05)
ml\.venv\Scripts\python.exe ml\experiments\e3\train_e3.py --variant e3a --crops cotton groundnut --num-workers 2
ml\.venv\Scripts\python.exe ml\experiments\e3\evaluate_e3.py --variant e3a

# E3-B: Discriminative LRs (backbone=5e-5, head=2e-4)
ml\.venv\Scripts\python.exe ml\experiments\e3\train_e3.py --variant e3b --crops cotton groundnut --num-workers 2
ml\.venv\Scripts\python.exe ml\experiments\e3\evaluate_e3.py --variant e3b

# E3-C: Combined (run ONLY if justified by E3-A / E3-B results)
ml\.venv\Scripts\python.exe ml\experiments\e3\train_e3.py --variant e3c --crops cotton groundnut --num-workers 2
ml\.venv\Scripts\python.exe ml\experiments\e3\evaluate_e3.py --variant e3c
```

---

## 5. GPU Memory Considerations (`NVIDIA GeForce GTX 1650`, 4 GB VRAM)

- **EfficientNet-B0 (`batch_size=32`, `224×224`):** Peak inference memory was `~70.4 MB`; Stage 2 training with AdamW states fits comfortably within `4 GB` VRAM (verified during E1 & E2 with `0` OOMs).
- **DataLoader (`num_workers=2`, `persistent_workers=True`):** Keeps GPU fed on high-res `4624×3472` Groundnut JPEGs without exceeding system RAM. If any OOM occurs, fall back to `batch_size=16` with documented config.

---

## 6. Reproducibility Strategy

- Fixed `seed=42` across `random`, `numpy`, `torch`, `torch.cuda`, deterministic `cudnn`, seeded `DataLoader` `generator` and `worker_init_fn`.
- Record E1 manifest SHA-256 hashes (`bd5ce019a952b7c9...` Cotton, `b7f650084267fd1b...` Groundnut), `torch` version, GPU name, and exact hyperparameters in each run's `config.json`.
- Zero overwriting of `E0`, `E1`, or `E2` checkpoints or manifests.

---

## 7. Comparison Methodology (Against E1)

Compare E3-A, E3-B, and (if run) E3-C directly against **E1** on the identical E1 test splits (`Cotton n=486`, `Groundnut n=715`):
1. **Primary Metrics:** Accuracy, Balanced Accuracy, Macro F1, Train/Val loss gap, Validation-only `T`, Test NLL & 10-bin ECE, and training duration.
2. **Priority Error Pairs:**
   - **Cotton:** `bacterial_blight` recall & `bacterial_blight → healthy` false negatives (`4` in E1).
   - **Groundnut:** `early_leaf_spot` recall & `early_leaf_spot ↔ healthy` confusion (`20` FN + `13` FP in E1).
3. **Promotion Criterion:** Only promote an E3 variant over E1 if it improves or matches Macro F1 **without** regressing critical disease recall (`bacterial_blight`, `early_leaf_spot`, `rust`) or calibration ECE.

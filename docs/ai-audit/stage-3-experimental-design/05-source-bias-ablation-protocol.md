# 05 — Source-Bias & Acquisition Robustness Ablation Protocol

**Priority:** CRITICAL  
**Design Status:** PROPOSAL ONLY — NOT EXECUTED

---

## 1. Controlled Ablation Specifications

| ID | Intervention | Hypothesis | Controlled Variables | Dataset / Training Need | Expected Interpretation | Failure Condition |
|---|---|---|---|---|---|---|
| **E2-Base** | Original image baseline (`X3-A` Stage 1/2) | Reference | Already run (`seeds 42–44`) | None (frozen reference) | Baseline shortcut profile | N/A |
| **E2b** | **Background-only diagnostic** (zero/fill foreground leaf) | **H2** | Same `efficientnet_b0`, `bs=16`, FP32, seeds `{42,43}` | Requires leaf masks; **diagnostic only, NEVER production** | High accuracy (> chance) proves background carries spurious signal | Mask leakage (leaf edges left visible) |
| **E2c** | **Foreground-only classification** (mask out background) | **H2, H3** | Same recipe, seeds `{42,43}` | Requires verified leaf masks (inspect sample first) | Gain over `X3-A` supports background shortcut; no gain shifts focus to H1/H3 | Poor masks clip marginal blight lesions |
| **E2e** | **Background perturbation** (synthetic neutral/blur/swap backdrop) | **H2** | Frozen Stage 2 `X3-A` checkpoints (eval only) | Masks on `val`/`dev_test` only | Large prediction flip rate proves background dependence | Unnatural seam artifacts dominate logits |
| **E2d** | **Color & illumination normalization** (gray-world / CLAHE / luminance norm) | **H1** | Same recipe, seeds `{42,43}` | Deterministic transform applied identically to train/val/dev_test | Improved cross-source recall supports color/lighting bias | Normalization removes diagnostic chlorosis/browning |
| **E2f** | **Resolution & compression normalization** | **H1** | Same recipe, seed `42` | Fixed JPEG quality / pre-resize | Reduced source-id probe AUROC supports compression shortcut | Destroys fine lesion texture |
| **E1a** | **Source-balanced sampling** (`1/√n_c · 1/√n_{c,s}`) | **H4** | Same recipe, seeds `{42,43,44}` | No new data | Improved worst-source recall supports source-imbalance confounding | Rare `(class, source)` cells overfit rapidly |
| **E1b** | **Source-ID linear probe** on frozen `X3-A` embeddings | **H1, H4** | Frozen Stage 2 checkpoints (no retrain) | `train`/`val` embeddings only | High source AUROC quantifies encoded source identity | Does not prove causal reliance on its own |

---

## 2. Acquisition-Condition Robustness Suite (`S3-E3a`, Eval-Only)

Separate **synthetic perturbation robustness** from **real independent-source generalization**. Apply controlled perturbations to `val` and `dev_test` only (no retraining):
- Brightness/exposure (`±20%`, `±35%`)
- Contrast (`±25%`)
- Synthetic shadow gradient
- Gaussian blur (`σ = 0.5, 1.0, 1.5`)
- JPEG re-compression (`q = 50, 70, 85, 95`)
- Slight aspect/scale framing crop (`80%`, `90%`)

Report: **prediction flip rate**, **mean confidence shift**, **recall degradation curve**, and **per-class sensitivity**. Never report synthetic robustness as proof of real-world field generalization.

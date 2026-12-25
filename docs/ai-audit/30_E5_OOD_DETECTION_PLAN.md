# 30 — Experiment E5 Plan: Post-Hoc Out-of-Distribution (OOD) Detection (Refined)

> **Status:** **CONDITIONALLY APPROVED PLAN — REFINED BEFORE IMPLEMENTATION. DO NOT WRITE CODE OR TRAIN.**
> **Detailed Dataset & Validation Protocol:** See `docs/ai-audit/31_E5_VALIDATION_AND_DATASET_PROTOCOL.md`.
> **Frozen Reference Checkpoints (Unmodified):**
> - **Cotton:** `ml/experiments/e3/outputs/e3a_label_smoothing/cotton/cotton_efficientnet_b0_e3a_best.pt` (`E3-A`, Macro F1 = `0.9713`, `10` classes, `T = 0.6496`)
> - **Groundnut:** `ml/experiments/e4/outputs/groundnut/groundnut_efficientnet_b0_e4_best.pt` (`E4`, Macro F1 = `0.9420`, `8` classes, `T = 0.8007`)

---

## 1. Leakage-Free 5-Stage ID & OOD Calibration Strategy

| Stage | Data Split Used | What Is Fitted / Selected | Strictly Forbidden |
| --- | --- | --- | --- |
| **1. Model Training** | ID `train/` (`2,275` Cotton, `3,326` Groundnut) | EfficientNet-B0 weights (already frozen in `E3-A` / `E4`) + Mahalanobis class means $\hat{\mu}_c$ and tied covariance $\hat{\Sigma}$ | Using `val/`, `test/`, or any OOD data |
| **2. Model Selection** | ID `val/` (`490` Cotton, `712` Groundnut) | Best epoch checkpoint (already fixed: `E3-A` ep 10, `E4` ep 15) | Using `test/` |
| **3. Temperature Calibration** | ID `val/` logits only | Scalar temperature $T$ (`0.6496` Cotton, `0.8007` Groundnut) | Fitting $T$ on `test/` or OOD |
| **4. OOD Threshold & Fusion Calibration** | **5-Fold Group-Stratified CV** on ID `val/` + `ood_val/` (respecting `dup_group_id`) | Out-of-fold evaluation of raw vs. $T$-scaled Energy, shrinkage $\lambda$ / Ledoit-Wolf, z-score $(\mu_{\text{OOF}}, \sigma_{\text{OOF}})$, thresholds $(\tau_E, \tau_M, \tau_{\text{comb}})$, fusion weight $w$ | Tuning on ID `test/` or `ood_test/` |
| **5. Final Evaluation (Once)** | ID `test/` (`486` Cotton, `715` Groundnut) + `ood_test/` | AUROC, AUPR-OOD, FPR@95TPR, ID false rejection, category detection rates, unfiltered vs. selective accuracy & coverage | Re-tuning any threshold after viewing `test/`/`ood_test/` |

---

## 2. Separation of Responsibilities (4-Layer Safety Stack)

| Layer | Responsibility | Signals & Interfaces | Metrics Tracked Separately |
| --- | --- | --- | --- |
| **1. Image Quality Gate** | Pre-ML rejection of unreadable, undersized (`min(W,H) < 128px`), blurry (`blur_score < T_blur`), or dark/overexposed (`luma < 35` or `> 225`) images. | Pure PIL/NumPy image checks (`RETAKE_REQUIRED`). | **Quality Gate Metrics:** `poor_quality` rejection rate, clean ID false quality-rejection rate, Quality AUROC. |
| **2. Crop / Leaf Gate** | Verifies leaf presence and crop match (`cotton`, `groundnut`, `other_crop`, `non_leaf`). | Separate lightweight gate model (`NOT_A_LEAF` / `CROP_MISMATCH`). | Gate accuracy & false-rejection rate (separate track). |
| **3. Disease Classifier** | Classifies quality-passing supported crop images. | `224×224` RGB → `1280`-D embedding `f(x)` + `C` logits `z` + calibrated `softmax(z / T)`. | Unfiltered Accuracy, Balanced Accuracy, Macro F1, ECE. |
| **4. OOD Rejection Layer (E5)** | Flags unknown diseases, domain-shifted inputs, or gate-escaped OOD inputs. | Energy `S_energy(x)`, Mahalanobis `S_maha(x)`, Combined `S_comb(x)` → `UNCERTAIN_DIAGNOSIS`. | OOD AUROC, AUPR-OOD, FPR@95TPR, per-category OOD detection rate, Selective Accuracy & Coverage. |

---

## 3. Technical Plan: Energy, Mahalanobis & Combined Detection

### A. Energy-Based Detection: Raw-Logit vs. Temperature-Scaled Comparison
- **Exact Calculation:**
  - **Raw-Logit Energy ($T = 1.0$, Liu et al., 2020):**
    $$S_{\text{energy,raw}}(x) = -\log \sum_{c=1}^{C} \exp(z_c)$$
  - **Temperature-Scaled Energy ($T = T_{\text{val}}$):**
    $$S_{\text{energy,T}}(x) = -T_{\text{val}} \cdot \log \sum_{c=1}^{C} \exp\left(\frac{z_c}{T_{\text{val}}}\right)$$
- **Comparison Rationale:** Because $T_{\text{val}} < 1$ (`0.6496` Cotton, `0.8007` Groundnut) sharpens dominant logits before `logsumexp`, it can either widen ID/OOD separation or amplify overconfident OOD logits. **Both $T=1.0$ and $T=T_{\text{val}}$ will be evaluated on `val/` + `ood_val/`**, selecting the variant with higher `ood_val/` AUROC and lower FPR@95TPR.
- **Score Direction:** More negative = higher logit mass = **ID**; higher (less negative) = **OOD**.

### B. Mahalanobis Distance on `1280`-D Embeddings & Covariance Regularization
- **Feature Extraction:** `f(x) = model.avgpool(model.features(x)).flatten(1)` (`1280`-D) on `train/` in `eval()` mode (no augmentation).
- **Why Tied + Regularized Covariance Is Required:** With `d = 1,280` features and `N_train = 2,275` (Cotton) / `3,326` (Groundnut) — and minority classes as small as `rosette_virus` (`n = 66`) and `leaf_variegation` (`n = 81`) — per-class `1280×1280` covariance matrices are rank-deficient/singular, and even the tied empirical covariance $\hat{\Sigma}$ has $N/d \approx 1.78\text{–}2.60$ (ill-conditioned).
- **Regularization Strategy:** Compute a **shared tied covariance** $\hat{\Sigma}$ across all classes and regularize via **Ledoit-Wolf shrinkage** (and compare against diagonal shrinkage $\Sigma_{\text{reg}} = (1 - \lambda)\hat{\Sigma} + \lambda \frac{\text{tr}(\hat{\Sigma})}{d} I$, $\lambda \in \{0.01, 0.05, 0.10, 0.25\}$) selected on `val/` + `ood_val/`. Invert via symmetric `scipy.linalg.pinvh` / `np.linalg.pinv` (or Cholesky with `1e-6` jitter).
- **Score Direction:** $S_{\text{maha}}(x) = \min_c (f(x) - \hat{\mu}_c)^\top \Sigma_{\text{reg}}^{-1} (f(x) - \hat{\mu}_c)$ (higher = further from all class centroids = **more likely OOD**).

### C. Score Normalization, Threshold Selection & Fusion
- **Normalization (Validation-Only):** Standardize each score using **`val/` ID mean and std** ($\tilde{S} = (S - \mu_{\text{val}}) / \sigma_{\text{val}}$) so `test/` statistics never leak.
- **Threshold Selection:** Primary operating threshold $\tau$ set at the **95th percentile of `val/` ID scores** (targeting `≤ 5%` ID false rejection), with sensitivity sweeps evaluated on `val/` + `ood_val/`.
- **Combined Fusion:** Test weighted linear sum $S_{\text{comb}} = w \tilde{S}_{\text{energy}} + (1 - w)\tilde{S}_{\text{maha}}$ ($w \in \{0.25, 0.50, 0.75\}$) and logical OR gate calibrated on `val/` + `ood_val/` to keep combined `val/` ID rejection $\le 5\%$.

---

## 4. Evaluation Metrics & Anti-Inflation Reporting

- **OOD Metrics (reported separately per crop & per OOD category vs. `MSP` baseline):** AUROC, AUPR-OOD, FPR@95TPR, ID False Rejection Rate (`test/`), and OOD Detection Rate per category (`unsupported_crop`, `non_plant`, `poor_quality`, `unknown_disease`).
- **Selective Accuracy & Coverage (without hiding errors):**
  - $\text{Coverage} = \frac{N_{\text{accepted}}}{N_{\text{total,ID}}}$, $\text{Selective Accuracy} = \frac{N_{\text{correct,accepted}}}{N_{\text{accepted}}}$, $\text{Unfiltered Accuracy} = \frac{N_{\text{correct,all}}}{N_{\text{total,ID}}}$.
  - Always report **Unfiltered Accuracy & Macro F1** alongside **Selective Accuracy, Selective Macro F1, Coverage, and Risk-Coverage AURC**, plus a breakdown of rejected ID samples (true errors caught vs. valid minority-class images falsely rejected, e.g., `rosette_virus`).

---

## 5. Implementation Sequence, Risks & Acceptance Criteria

1. **Sequence:** (a) Build & hash-verify OOD dataset manifest (`31_E5_VALIDATION_AND_DATASET_PROTOCOL.md`) → (b) Fit `train/` Mahalanobis parameters & calibrate `val/`/`ood_val/` thresholds → (c) Run single-pass evaluation on `test/` + `ood_test/` → (d) Generate `32_E5_EVALUATION_RESULTS.md`.
2. **Risks:** Domain shift on external farm photos inflating Mahalanobis distances; insufficient `unknown_disease` samples on disk; `T < 1` over-sharpening OOD logits.
3. **Acceptance Criteria:** Zero modification to `E3-A` Cotton / `E4` Groundnut checkpoints; `0` hash/dHash overlap between OOD sets and ID `train`/`val`/`test`; beats MSP on AUROC & FPR@95TPR with `≤ 5%` ID false rejection; Quality Gate and OOD Layer metrics reported separately.

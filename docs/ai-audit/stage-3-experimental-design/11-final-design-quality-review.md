# 11 — Final Stage 3 Design Quality Review (Independent Scientific Audit)

**Date:** 2026-12-28  
**Scope:** Independent documentation-only audit of `01` through `10` inside `docs/ai-audit/stage-3-experimental-design/`.  
**Original 10 documents modified:** **NO** (all corrections recorded in [12-corrective-actions-and-unresolved-questions.md](12-corrective-actions-and-unresolved-questions.md)).  
**Execution status:** **NO EXECUTION AUTHORIZATION**

---

## Review 1 — Statistical Validity

| Check | Verdict | Mathematical Reasoning & Findings |
|---|---|---|
| **1. Three-seed protocol sufficiency** | **PARTIAL — Underpowered for small effects** | With `n=3` seeds (`df = 2`), `t_{0.975,2} = 4.303`. For Stage 2 `X3-A` combined recall (`0.3401 ± 0.0156`), `SE = 0.0156/√3 = 0.0090`, giving a **95% CI on the mean of `[0.3014, 0.3788]`** (half-width `±0.0387`). Three seeds can detect **large** fixes (e.g., `bacterial_blight` moving `0.00 → 0.30+`), **not** subtle `+0.02–0.03` shifts. |
| **2. Clustered agricultural CIs** | **SOUND WITH LIMITATION** | Cluster bootstrapping by `source_group` (`B=10,000`) in Doc 06 is methodologically correct for `SAR-CLD` (camera days) and `10361` (runs), **but** fails to fully account for clustering in **`Ripon`** (weak file-number blocks, no timestamps) and **`1720`** (no order or timestamps). |
| **3. Paired statistical testing** | **JUSTIFIED (same seed, same images)** | Pairing ablations against `X3-A` on identical `dev_test` images eliminates image-level variance. However, comparing *different* training runs across only 3 seeds leaves substantial optimization variance — paired seed-matched deltas should be shown individually alongside the mean. |
| **4. McNemar's exact test** | **CAVEAT REQUIRED** | Naive McNemar's exact test assumes **independent images**. Because agricultural datasets contain near-duplicate / burst-shot clusters, naive McNemar underestimates variance and inflates false-positive significance (`p`-values too small). Must treat naive McNemar as **exploratory only** and rely primarily on **cluster-bootstrapped paired differences** where group metadata exists. |
| **5. `0.3701` noise-floor threshold** | **NOT MATHEMATICALLY JUSTIFIED as a formal significance bar** | `0.3701 = 0.3401 + 0.03` is a **heuristic** from `plan.json` (max spread `0.0277`, rounded up to `0.03`). **Mathematical check:** `0.3701` falls **inside** the baseline mean's 95% t-interval `[0.3014, 0.3788]`. Under a two-sample equal-variance `t`-test (`n₁=n₂=3`, `df=4`, `t_{0.975,4}=2.776`), `SE_diff = 0.0156√(2/3) = 0.0127`, requiring **`Δ ≥ 0.0354` (`≥ 0.3755`)** combined — and on individual folds, **`D1` (`s=0.0314`) requires `Δ ≥ 0.071`** and **`D2` (`s=0.0404`) requires `Δ ≥ 0.092`**. |
| **6. Combining `D1` and `D2` recall** | **RISK — Can hide serious failure** | `D1` and `D2` each contain **2 groundnut classes** (`10361 ↔ 1720`, correlated via 710 similar pairs) and **2 cotton classes** (`cotton/healthy` `n=20` in `D2`). A `+0.10` gain on groundnut pushes the combined average past `0.3701` **even if `cotton/bacterial_blight` remains `0.00%`**. Doc 04 prohibits averaging blight directions, but Doc 06 should explicitly subordinate the combined score to **per-direction, per-class pass checks**. |
| **7. Practical vs. statistical significance** | **NEEDS SHARPER SEPARATION** | Doc 06 mixes a noise-floor heuristic (`+0.03`) with statistical CI testing. It must explicitly report: (a) **statistical significance** (paired cluster-bootstrap 95% CI excluding 0), (b) **noise-floor clearance** (exceeding seed spread + `t`-adjusted MDE), and (c) **practical/agronomic significance** (requiring external agricultural expert input — currently **undefined**). |

---

## Review 2 — Cross-Source Validity

- **`Ripon → SAR-CLD` (`D1`) and `SAR-CLD → Ripon` (`D2`) isolation:** **Verified clean** at the SHA-256, recorded-group, and collection levels (`split_v1` Phase 3 report: 0 overlaps).
- **Farm / session separation:** **Incomplete metadata.** `SAR-CLD` has camera-day metadata; `10361` has inferred file-number runs; **`Ripon` has no timestamps or filename gaps** (weak 20-photo block buffers only); **`1720` has no order or timestamps** (training-only in `full`).
- **Class-source confounding:** **Severe.** `12 of 16` X3 classes are single-source. Even in `D1`/`D2`, the *non-overlapping* cotton classes (`fusarium_wilt`, `verticillium_wilt`, `alternaria_leaf_spot` in `Ripon`; `curl_virus`, `leaf_reddening`, `herbicide_growth_damage`, `leaf_hopper_jassids`, `leaf_variegation` in `SAR-CLD`) create a **structural shortcut**: learning *source = Ripon* narrows the label set from 16 to 8.
- **Availability of required classes in both sources:** Only **2 of 10 cotton classes** (`bacterial_blight`, `healthy`) and **2 of 6 groundnut classes** (`healthy`, `rust`) appear in *both* training collections.
- **Can planned experiments distinguish disease recognition from source recognition?** **Partially.** `E1` + `E2b` + `E2c` + `E1b` can strongly *diagnose* whether source/background features dominate `bacterial_blight` collapse. They **cannot conclusively prove universal disease recognition** without a **3rd independent, expert-verified cotton collection**.

---

## Review 3 — Ablation Validity

| Experiment | Validity Findings & Confounding Variables |
|---|---|
| **`S3-E1b` (Frozen Stage 2 embedding source-ID probe)** | **CRITICAL CLARIFICATION:** Even though the EfficientNet-B0 backbone is frozen, **fitting a linear source-ID probe (logistic regression / ridge) is still a new model-fitting operation.** It must use its own strict `train`/`val` split (no fitting and evaluating on the same embeddings), fix regularization before inspecting `val`, and never be called "zero training." High probe AUROC proves source identity is *linearly decodable*, **not** that the disease classifier *causally relies* on it. |
| **`S3-E1a` (Source-balanced sampling)** | Changes **both** source balance *and* effective class frequency / repetition count of rare `(class, source)` cells (e.g., `D1` `cotton/healthy` has only **11** Ripon photos, repeated heavily!). Overfitting risk on rare cells confounds the source-balance effect unless monitored per class. |
| **`S3-E2a` (Strong natural domain augmentation)** | Bundles **7 simultaneous transforms** (RRC, flips, ±30° rot, brightness, contrast, sat/hue, blur). If it improves `bacterial_blight`, it validates *strong aug as a package*, **not** which specific transform removed the shortcut. Acceptable for P0 efficiency, provided this bundle-confounding caveat is explicitly stated. |
| **`S3-E2b` (Background-only diagnostic)** | Valid causal shortcut check **only if** masks cleanly remove the entire leaf margin (zero lesion leakage) **and** mask silhouette shape doesn't encode source/framing (square vs rectangular resize artifacts). Also note: filling leaf pixels with zero/black creates a leaf-shape silhouette shortcut — prefer **inpainting / random texture / mean-color fill** and inspect ≥ 50 masks per source before running. |
| **`S3-E2c` (Foreground-only classification)** | **Confounded by mask quality & segmentation domain shift.** Poor masks can clip marginal blight lesions (hurting recall artificially), or mask edges can create new artificial borders correlated with leaf shape/source. |
| **`S3-E5a` (Fine-tuning ablation)** | **Must control epoch/selection rule carefully:** Comparing `head-only Ep 12` vs `last-3 Ep 12` vs `ft_lr=5e-5 Ep 12` vs `best_val_loss.pt` mixes *learning strategy* with *early stopping* unless both `last.pt` and `best_val_loss.pt` are reported for **every** variant. Also note `D2` `val` has **0 groundnut photos**, so `best_val_loss.pt` on `D2` optimizes **cotton-only `val_loss`**. |

---

## Review 4 — Dataset Readiness

- **Possible with existing data (`split_v1`):**
  - `S3-E1b` (linear source-ID probe on frozen Stage 2 embeddings)
  - `S3-E5a` (fine-tuning depth / LR ablation on `D1`/`D2`)
  - `S3-E1a` (source-balanced sampling on `D1`/`D2`)
  - `S3-E2a` (strong natural augmentation on `D1`/`D2`)
  - `S3-E3a` (synthetic acquisition-condition perturbations — **not** real-world validation)
- **Requires prerequisite work / new artifacts (not yet ready):**
  - `S3-E2b` / `S3-E2c` / `S3-E2e`: require validated leaf-segmentation masks (not yet generated or QC'd).
  - `S3-E4a`: requires qualified agricultural expert participation (not yet secured).
- **IMPOSSIBLE with existing data (do not invent):**
  - **Gujarat field validation** (`0` photos exist).
  - **Expert-verified ground truth** (`0` photos verified).
  - **Unseen evaluation for 8/16 classes** (missing unseen test photos) and **`val` monitoring for 4/16 classes**.
  - **True 3rd-source mixed-source cotton generalization** (no 3rd independent cotton collection with `bacterial_blight` labels; `6hm6pc3y43` and `Zenodo` are correlated test-only sets).

---

## Review 5 — Resource Feasibility

- **GTX 1650 runtime estimates:** **Reasonable.** Directly anchored to measured Stage 1/2 active runtimes (`D1`: `13.8–16.7 min`, `D2`: `31.7–38 min`). Explicitly labeled as **estimates**, though Doc 08 should add `~15–20%` margin for CPU decode jitter (especially `S3-E2a` strong aug with `ColorJitter` + `GaussianBlur` on CPU).
- **RAM estimates (`5.86 GB` total):** **Slightly optimistic for long sequential runs.** Stage 2 `X3-A_D1_seed44` aborted once at `0.19 GB` free RAM despite passing `1.20 GB` pre-flight. Raising the recommended pre-flight target to **`≥ 1.50 GB` free** (with `num_workers=0`, `cache_gb=0`, fresh process per run) is appropriate.
- **Disk estimates (`D:` `44.9 GB` free):** **Conservative and safe** (`< 0.6 GB` for P0 checkpoints), **but** Doc 08 should explicitly budget extra space if **both** `best_val_loss.pt` and `last.pt` are saved (`2×` checkpoint size = ~`31.3 MB`/run, still `< 1.2 GB` total).
- **Sequential execution & dependency order:** **Correctly ordered** (diagnostics `E1b`/`E4a` → `E5a` → `E1a`/`E2a` → mask-gated `E2b` → decision gate before P1/P2).

---

## Review 6 — Separate Non-Cascading Decision Gates

Passing one gate **must NEVER automatically pass another**:

| Gate | Name | Minimum Independent Evidence Required | Currently Met? |
|---|---|---|---|
| **G1** | **Source-bias diagnosis** | `S3-E1b` probe (with held-out probe `val`) + `S3-E2b` validated background-only diagnostic + `S3-E5a` / `S3-E1a` / `S3-E2a` directional ablation evidence. | **NO** |
| **G2** | **Cross-source improvement** | Paired cluster-bootstrapped 95% CI excluding 0 vs `X3-A` on **both** `D1` and `D2` `cotton/bacterial_blight` independently, clearing statistical MDE (not just `0.3701` heuristic), with no hidden regression on `healthy` or `groundnut`. | **NO** |
| **G3** | **Robustness improvement** | Measured stability under controlled `S3-E3a` perturbations (brightness, shadow, blur, JPEG, crop) reported separately from real cross-source scores. | **NO** |
| **G4** | **Agricultural field validation** | Independent **Gujarat field photos** with **external agricultural expert-verified labels** covering all target disease classes (including the 8 currently missing unseen classes). | **NO** |
| **G5** | **Production-readiness consideration** | Gates G1–G4 passed + licence/ImageNet clearance + proven unknown-disease & wrong-crop rejection + calibrated NLL/ECE + `x3_pre_1` service compatibility + formal approval workflow. | **NO** |

---

## Final Review Status

**`REVIEW PASSED WITH CORRECTIONS REQUIRED`**

*(Documentation-only review. No training, scripts, evaluations, or Stage 3 execution authorized.)*

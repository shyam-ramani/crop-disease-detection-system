# 14 — Corrective Action Closure Report (C1–C9)

**Date:** 2026-12-28  
**Scope:** Documentation-only closure of corrective actions **C1–C9** raised in [11-final-design-quality-review.md](11-final-design-quality-review.md) and [12-corrective-actions-and-unresolved-questions.md](12-corrective-actions-and-unresolved-questions.md).  
**Original documents `01`–`13`:** **PRESERVED UNTOUCHED**  
**Execution status:** **NO EXECUTION AUTHORIZATION**

---

## C1 — Unsupported Statistical Threshold (`0.3701`)

- **Original issue:** Doc 06 presented `0.3701` (`0.3401 + 0.03`) as a formal noise-floor success bar, although `0.3701` falls **inside** the baseline mean's 95% t-interval `[0.3014, 0.3788]` (`n=3`, `df=2`, `t_{0.975,2}=4.303`, `SE=0.0090`).
- **Correction:** The `0.3701` bar is **retired as a statistical significance threshold**. Doc 15 and Doc 16 now separate three distinct quantities:
  1. **Baseline mean uncertainty (`n=3`):** combined `0.3401 ± 0.0156`, 95% `t`-CI **`[0.3014, 0.3788]`**.
  2. **Two-sample minimum detectable difference (equal-var `t`-test, `n₁=n₂=3`, `df=4`, `t_{0.975,4}=2.776`):**
     - Combined (exploratory only): `Δ ≥ 0.0354` (`≥ 0.3755`).
     - **`D1` (`s=0.0314`):** `Δ ≥ 0.0713` (`SE_diff = 0.0257`).
     - **`D2` (`s=0.0404`):** `Δ ≥ 0.0916` (`SE_diff = 0.0330`).
  3. **Agronomic / practical threshold:** **UNDEFINED — pending agricultural expert and Project Owner approval.**
- **Supporting reasoning:** Three seeds cannot establish subtle `+0.02–0.03` improvements with statistical confidence. Reporting only MDE vs. agronomic target avoids conflating seed noise with field readiness.
- **Remaining limitations:** Equal-variance `t` MDE assumes roughly symmetric seed distributions; only `n=5+` seeds narrow intervals substantially.
- **Closure status:** **CLOSED (documentation)** — agronomic threshold remains an open owner/expert decision (see Doc 17).

---

## C2 — Combined `D1`/`D2` Score Hiding Directional Failure

- **Original issue:** Combining `D1` and `D2` recall into one headline metric could allow correlated groundnut gains (`10361 ↔ 1720`, 710 similar pairs) to push the average upward even if `cotton/bacterial_blight` stays at `0.00%`.
- **Correction:** The combined `D1`/`D2` average is **demoted to an auxiliary summary only**. Primary reporting requires **four independent directional columns**:
  1. `D1` `cotton/bacterial_blight` (`Ripon → SAR-CLD`, `n=201`)
  2. `D2` `cotton/bacterial_blight` (`SAR-CLD → Ripon`, `n=125`)
  3. `D1` `groundnut` (`10361 → 1720`, flagged *optimistic*)
  4. `D2` `groundnut` (`1720 → 10361`, flagged *optimistic*)
- **Supporting reasoning:** Prevents cross-crop averaging from masking complete single-class collapse.
- **Remaining limitations:** `D2` `cotton/healthy` has only `n=20` photos (`±5 pp` per image).
- **Closure status:** **CLOSED (documentation)**.

---

## C3 — Naive McNemar Assumption Violation on Clustered Data

- **Original issue:** Doc 06 listed McNemar's exact test alongside cluster bootstrapping without warning that naive McNemar assumes independent images.
- **Correction:** Naive McNemar's exact test is reclassified as **EXPLORATORY ONLY** (unadjusted lower bound on variance). **Primary paired inference** is **cluster-bootstrapped paired differences** (`B=10,000`, clustered by `source_group` where metadata exists), explicitly reporting cluster counts alongside every CI.
- **Supporting reasoning:** Burst-shot agricultural images exhibit intra-cluster correlation; naive image-level tests inflate Type I error.
- **Remaining limitations:** `Ripon` lacks timestamps (weak block IDs) and `1720` has no order/timestamps, so even cluster bootstrapping is approximate on those two sources.
- **Closure status:** **CLOSED (documentation)**.

---

## C4 — `S3-E1b` Linear Source-ID Probe Misclassified as "No Training"

- **Original issue:** Earlier docs framed `S3-E1b` (linear source-ID probe on frozen Stage 2 embeddings) as "zero training / zero retraining."
- **Correction:** `S3-E1b` is formally reclassified as a **new model-fitting operation** (linear classifier fitted on frozen `efficientnet_b0` penultimate embeddings). It requires:
  - Its own strict **`train` → `val` probe split** (group-separated; **never** evaluated on the same embeddings used to fit).
  - Pre-specified regularization (`L2` / `C=1.0`, or nested CV inside probe `train` only).
  - Explicit caveat that high probe AUROC proves *linear decodability of source identity*, **not** causal reliance by the disease head.
- **Supporting reasoning:** Fitting logistic regression on 1,280-D embeddings with small group counts can overfit and exaggerate source separability if not held out properly.
- **Remaining limitations:** Still requires a separate execution authorization before running.
- **Closure status:** **CLOSED (documentation)**.

---

## C5 — Bundled Augmentation (`S3-E2a`) & Rare-Cell Repetition (`S3-E1a`) Confounds

- **Original issue:** `S3-E2a` bundled 7 transforms simultaneously; `S3-E1a` source-balanced sampling heavily repeats rare `(class, source)` cells (e.g., `D1` `cotton/healthy` has only **11** Ripon photos).
- **Correction:**
  - **`S3-E2a` split into scientific tiers** (Doc 15):
    - `S3-E2a-geom` (geometry only: RRC 50–100%, flips, ±30° rot)
    - `S3-E2a-photo` (photometric only: brightness/contrast ±30%, sat ±25%, hue ±3%)
    - `S3-E2a-blur` (Gaussian blur 20% only)
    - `S3-E2a-full` (combined package — only if P0 comparison warrants bundle test)
  - **`S3-E1a` capped oversampling safeguard:** Document max effective repetition factor (e.g., cap sampling weight at `3×` median per class or track exact unique-vs-repeated image counts per epoch) and report **duplicate-exposure counts** alongside metrics so repeated rare photos are never misread as increased dataset diversity.
- **Supporting reasoning:** Isolates *which* invariance reduces shortcuts without attributing rare-cell memorization to "diversity."
- **Remaining limitations:** More granular ablations increase compute cost; owner selects whether to run `E2a-full` first (screening) or separated variants immediately (see Doc 17).
- **Closure status:** **CLOSED (documentation)** — execution scope choice pending owner decision.

---

## C6 — `S3-E2b` / `S3-E2c` Segmentation Mask Validation & Fill Policy

- **Original issue:** Doc 05 allowed zero/black-fill leaf masking without ruling out silhouette shortcuts or unvalidated mask clipping.
- **Correction:** Mandatory prerequisites defined in Doc 15 and Doc 16 before **any** `E2b`/`E2c` run:
  1. **Manual QC gate:** Inspect **≥ 50 random masks per source** (`Ripon`, `SAR-CLD`, `10361`, `1720`); document mask IoU/boundary error rate and reject automated masking if marginal lesions are clipped on `> 5–10%` of inspected leaves.
  2. **Non-silhouette fill policy for `E2b` (background-only):** Do **not** use flat zero/black fills alone; compare **inpainting** or **source-global mean RGB fill + random noise** so leaf outline geometry does not trivially encode source framing.
- **Supporting reasoning:** Prevents mistaking frame/silhouette artifacts for genuine background pathology shortcuts.
- **Remaining limitations:** No segmentation tool is approved or benchmarked yet inside `5.86 GB` RAM.
- **Closure status:** **CLOSED (documentation)** — tool selection pending owner decision (Doc 17).

---

## C7 — `S3-E5a` Dual Checkpoint Policy & `D2` Cotton-Only `val` Disclosure

- **Original issue:** Saving only `last.pt` mixes fine-tune depth with early stopping; `D2` `val` has **0 groundnut photos** (476 cotton-only), so `best_val_loss.pt` on `D2` optimizes cotton only.
- **Correction:**
  - Every `S3-E5a` variant **must save and report both `last.pt` and `best_val_loss.pt`** independently.
  - **Explicit exclusion rule:** **`D2` `val` metrics and `D2` `best_val_loss.pt` selection must NEVER be used to claim groundnut performance or cross-crop balance.**
  - Checkpoint disk budget doubled accordingly in Doc 16 (`~31.3 MB`/run for `efficientnet_b0`, `< 1.2 GB` total for P0 wave on `D:`).
- **Supporting reasoning:** Cleanly separates optimization dynamics from checkpoint-selection bias and prevents invalid `D2` groundnut inferences.
- **Remaining limitations:** Structural lack of `D2` groundnut `val` cannot be fixed without new data.
- **Closure status:** **CLOSED (documentation)**.

---

## C8 — CPU Transform Headroom & Tight RAM Margin

- **Original issue:** Runtime estimates lacked CPU transform overhead for strong aug (`ColorJitter` + `GaussianBlur` with `num_workers=0`), and Stage 2 aborted once at `0.19 GB` free RAM despite passing `1.20 GB`.
- **Correction:** Updated in Doc 16 with **explicitly marked estimates** adding **`+15–20%` CPU transform headroom** for photometric/blur runs, raising recommended pre-flight free RAM to **`≥ 1.50 GB`**, and keeping OS sleep disabled during long `D2` runs.
- **Supporting reasoning:** Matches observed Stage 2 operational behavior on `5.86 GB` total RAM.
- **Remaining limitations:** Actual runtimes depend on live background Windows processes.
- **Closure status:** **CLOSED (documentation)**.

---

## C9 — Independent Non-Cascading Decision Gates (`G1`–`G5`)

- **Original issue:** Doc 10 summarized outcomes without formally encoding independent non-cascading gates.
- **Correction:** Formalized in Doc 15 and Doc 16: **G1 (Source-bias diagnosis)**, **G2 (Cross-source improvement)**, **G3 (Robustness improvement)**, **G4 (Agricultural field validation)**, and **G5 (Production-readiness consideration)** are strictly independent — **passing one gate NEVER automatically passes another**.
- **Supporting reasoning:** Prevents synthetic robustness or diagnostic gains from being misrepresented as field or production readiness.
- **Remaining limitations:** None (all 5 gates currently **NOT MET**).
- **Closure status:** **CLOSED (documentation)**.

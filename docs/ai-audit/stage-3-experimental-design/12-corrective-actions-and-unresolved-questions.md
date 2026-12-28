# 12 — Corrective Actions & Unresolved Questions

**Date:** 2026-12-28  
**Purpose:** Track all corrections required by [11-final-design-quality-review.md](11-final-design-quality-review.md) **without silently editing the original 10 documents (`01`–`10`)**.

---

## 1. Required Corrections Before Any Stage 3 Execution

| ID | Target Doc(s) | Required Correction | Priority |
|---|---|---|---|
| **C1** | `06-statistical-evaluation-protocol.md` | Replace the heuristic `0.3701` threshold with **explicitly separated** metrics: (a) baseline 95% t-interval `[0.3014, 0.3788]`, (b) two-sample MDE (`Δ ≥ 0.0354` combined; `D1 ≥ 0.071`; `D2 ≥ 0.092` at `n=3`, `α=0.05`), and (c) **agronomic/practical threshold = PENDING EXPERT INPUT**. | **High** |
| **C2** | `04`, `06` | Explicitly subordinate any combined `D1`/`D2` score to **independent per-direction, per-class checks** so groundnut gains cannot mask `cotton/bacterial_blight` remaining at `0%`. | **High** |
| **C3** | `06` | Mark naive McNemar's exact test as **exploratory only** due to image clustering; designate **cluster-bootstrapped paired differences** as primary (and disclose `Ripon`/`1720` clustering weakness). | **High** |
| **C4** | `03`, `05` | Clarify that **`S3-E1b` (linear source-ID probe)** is **still a new model-fitting operation** (not "zero training"): requires its own held-out `train`/`val` probe split and fixed regularization. | **High** |
| **C5** | `03`, `05` | Document the **`S3-E2a` bundle confound** (7 transforms changed simultaneously) and the **`S3-E1a` rare-cell repetition confound** (`D1` `cotton/healthy` has only 11 Ripon photos). | **Medium** |
| **C6** | `05`, `09` | Specify **`S3-E2b` mask fill policy** (avoid black silhouettes; inspect ≥ 50 masks per source before training). | **Medium** |
| **C7** | `03`, `07`, `08` | In `S3-E5a`, record **both `last.pt` and `best_val_loss.pt`** for every variant, double the estimated checkpoint disk budget in `08` (`< 1.2 GB`), and flag that `D2` `val` contains **cotton only (0 groundnut)**. | **Medium** |
| **C8** | `08` | Add `+15–20%` CPU decode/transform headroom for `S3-E2a` (`ColorJitter` + `GaussianBlur` on CPU with `num_workers=0`). | **Low** |
| **C9** | `10` | Replace the single outcome summary with the **5 separate non-cascading gates (G1–G5)** defined in Doc 11. | **High** |

---

## 2. Unresolved Questions (Requiring Project Owner / Expert Input)

1. **Statistical threshold choice:** Accept the `t`-adjusted MDE (`n=3` seeds) as a *screening bar*, or budget `n=5` seeds only for promising P0 winners to tighten CIs?
2. **Leaf-segmentation method for `S3-E2b`/`E2c`:** Which segmentation tool/model is approved to run locally within `5.86 GB` RAM, and who will manually QC the 50 masks per source?
3. **Agricultural expert review (`S3-E4a`):** Which qualified agronomist/plant pathologist can review sampled `Ripon` vs `SAR-CLD` `bacterial_blight` photos?
4. **3rd independent cotton source & Gujarat field data:** Is there a timeline/plan to collect Gujarat field photos with expert labels (required for G4 and G5)?
5. **Licence resolution (`Ripon`, `1720`) & ImageNet commercial weights:** Still open from governance review; does not block research-only Stage 3, **but blocks G5 production consideration**.

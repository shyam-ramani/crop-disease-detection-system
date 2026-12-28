# 16 — Revised Stage 3 Execution Prerequisites & Resource Budget

**Date:** 2026-12-28  
**Supersedes (without deleting):** [08-compute-and-execution-plan.md](08-compute-and-execution-plan.md)  
**All figures below are ESTIMATES** extrapolated from measured Stage 1/2 active runs (`D1`: 13.8–16.7 min, `D2`: 31.7–38 min).

---

## 1. Revised Estimated Resource Table (With Dual Checkpoints & CPU Headroom)

| Experiment | Runs | Est. Runtime *(incl. +15–20% CPU aug headroom)* | Est. Peak VRAM | Min Free RAM at Launch | Est. Disk on `D:` *(saving `last.pt` + `best_val_loss.pt`)* |
|---|---:|---:|---:|---:|---:|
| **`S3-E1b`** *(linear probe — new model fit)* | 6 probes | ~12–20 min | ~1.0 GB | ≥ 1.20 GB | < 10 MB |
| **`S3-E5a`** *(3 variants × 3 seeds × D1,D2)* | 18 runs | ~7.5–9.5 hrs | ~1.5 GB | **≥ 1.50 GB** | ~565 MB *(31.3 MB/run)* |
| **`S3-E1a`** *(capped source-balanced, 3 seeds)* | 6 runs | ~2.6–3.0 hrs | ~1.5 GB | **≥ 1.50 GB** | ~190 MB |
| **`S3-E2a-geom`** *(2 seeds × D1,D2)* | 4 runs | ~2.0–2.4 hrs | ~1.5 GB | **≥ 1.50 GB** | ~125 MB |
| **`S3-E2a-photo`** *(2 seeds × D1,D2)* | 4 runs | ~2.1–2.6 hrs *(+20% CPU)* | ~1.5 GB | **≥ 1.50 GB** | ~125 MB |
| **`S3-E2b`** *(bg-only, 2 seeds, mask-gated)* | 4 runs | ~1.8–2.2 hrs | ~1.5 GB | **≥ 1.50 GB** | ~125 MB |
| **Total P0 core wave (above)** | **36 training + 6 probes** | **~16–20 hrs total** *(across sessions)* | **~1.5 GB** | **≥ 1.50 GB** | **< 1.2 GB** *(D: has ~44.9 GB free)* |

*(Note: `S3-E5a` can start with **1 variant × D1** first or **2 seeds** before scaling to all 18 runs to save compute if the direction is clearly negative.)*

---

## 2. Hard Pre-Flight Prerequisites (Per Fresh Python Process)
- [ ] Explicit Project Owner approval naming the **exact Wave / Experiment IDs** (Doc 17).
- [ ] Free system RAM **≥ 1.50 GB**; runtime watchdog abort **< 0.30 GB**.
- [ ] Zero competing Python / training processes; OS sleep disabled during `D2` runs.
- [ ] FP32 only (`mixed_precision=False`), `batch_size=16`, `num_workers=0`, `cache_gb=0`.
- [ ] Disk `D:` free **≥ 6.0 GB**; outputs written strictly to `D:\SmartCropHealth_X3_Runs\stage3\`.
- [ ] Read-only SHA-256 verification of `cleaned_manifest.csv`, `locked_test_manifest.csv` *(untouched)*, and frozen Stage 1/2 checkpoints.
- [ ] **Additional gate for `S3-E2b` / `S3-E2c` ONLY:** Approved local segmentation tool + manual QC report of **≥ 50 masks per source** + non-silhouette fill verified.
- [ ] **Additional gate for `S3-E4a` ONLY:** Qualified agricultural expert assigned.
- [ ] **`D2` `val` rule:** Never report `D2` `val` or `D2` `best_val_loss.pt` as evidence of groundnut performance or cross-crop balance.

# 08 — Compute & Sequential Execution Plan (Estimates Only)

**Hardware reference:** AMD Ryzen 5 5600H · **5.86 GB total RAM** · **NVIDIA GTX 1650 (4 GB VRAM)** · `C:` ~22.7 GB free · `D:` ~44.9 GB free.  
**Important:** All runtimes below are **estimates** extrapolated from measured Stage 1/2 runs (`D1`: ~14–17 min, `D2`: ~32–38 min active). Actual runtime depends on CPU decode load and RAM pressure.

---

## 1. Estimated Resource Matrix

| Experiment | Priority | Runs | Est. Runtime (Sequential) | Peak VRAM (est.) | RAM Needed (est.) | Ckpt Storage (`D:`) |
|---|---|---:|---:|---:|---:|---:|
| **`S3-E1b`** *(source-id probe, frozen Stage 2)* | **P0** | 6 probes | ~10–15 min | ~1.0 GB | ≥ 1.2 GB free | < 5 MB |
| **`S3-E4a`** *(expert review package prep)* | **P0** | 0 training | Manual / protocol | — | — | < 20 MB |
| **`S3-E5a`** *(freeze / last-3 / `ft_lr=5e-5`, 3 seeds × D1,D2)* | **P0** | 12–18 runs | ~5.0–7.5 hrs | ~1.5 GB | ≥ 1.5 GB free | ~190–285 MB |
| **`S3-E1a`** *(source-balanced sampling, 3 seeds × D1,D2)* | **P0** | 6 runs | ~2.5–2.8 hrs | ~1.5 GB | ≥ 1.5 GB free | ~95 MB |
| **`S3-E2a`** *(strong natural domain aug, 3 seeds × D1,D2)* | **P0** | 6 runs | ~2.6–3.0 hrs | ~1.5 GB | ≥ 1.5 GB free | ~95 MB |
| **`S3-E2b`** *(background-only diagnostic, 2 seeds × D1,D2)* | **P0** | 4 runs | ~1.7–2.0 hrs | ~1.5 GB | ≥ 1.5 GB free | ~65 MB |
| **`S3-E2e` / `S3-E3a`** *(eval-only perturbation suites)* | **P1** | 0 training | ~15–25 min | ~1.0 GB | ≥ 1.2 GB free | < 20 MB |
| **`S3-E2c` / `S3-E2d`** *(foreground / color norm, 2 seeds)* | **P1** | 8 runs | ~3.4–4.0 hrs | ~1.5 GB | ≥ 1.5 GB free | ~130 MB |
| **`S3-E2f` / `S3-E5b`** *(compression / LS+weights)* | **P2** | 8 runs | ~3.4–4.0 hrs | ~1.5 GB | ≥ 1.5 GB free | ~130 MB |

**Total P0 training wave:** ~11.8–15.3 hrs (spread across sessions, **strictly sequential**, `< 0.6 GB` total disk on `D:`).

---

## 2. Recommended Sequential Execution Order (When Separately Approved)
1. **Wave 0 (Diagnostics, zero retraining):** `S3-E1b` (source-id linear probe) + `S3-E4a` (blind expert-review package).
2. **Wave 1 (Fastest overfitting/regularization check):** `S3-E5a` (save `best_val_loss.pt` + `last.pt` on `D1` first, then `D2`).
3. **Wave 2 (Direct shortcut interventions):** `S3-E1a` (source-balanced) and `S3-E2a` (strong natural augmentation).
4. **Wave 3 (Causal background test):** `S3-E2b` (requires validated leaf masks first).
5. **Decision gate:** Stop and evaluate Outcomes A–E before launching any P1/P2 wave.

---

## 3. Mandatory Pre-Flight Checklist (Per Fresh Python Process)
- [ ] Free system RAM **≥ 1.50 GB** (hard launch floor `1.20 GB`; runtime watchdog abort `< 0.30 GB`).
- [ ] Zero conflicting Python / training processes running.
- [ ] GPU free VRAM ≥ 3,000 MiB; FP32 only (`mixed_precision=False`).
- [ ] Disk `D:` free ≥ 6.0 GB (writes strictly to `D:\SmartCropHealth_X3_Runs\stage3\`).
- [ ] `num_workers=0`, `cache_gb=0`, `batch_size=16`.
- [ ] SHA-256 verification of `cleaned_manifest.csv` and frozen Stage 1/2 checkpoint hashes before loading.
- [ ] Prevent OS sleep during long `D2` runs (`~35–40 min` active).

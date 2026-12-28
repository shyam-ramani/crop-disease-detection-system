# 19 — Stage 3 Approval Scope Comparison (Wave 0 vs. Wave 0+1 vs. Pause)

**Date:** 2026-12-28  
**Prepared for:** Shyam Ramani (Project Owner)  
**Documents `01`–`17` modified:** **NO**  
**Execution status:** **NOT AUTHORIZED**

---

## Side-by-Side Scope Comparison

| Dimension | **Option A: Wave 0 Only** | **Option B: Wave 0 + Wave 1** | **Option C: Pause Stage 3** |
|---|---|---|---|
| **Included Items** | `S3-E1b` (linear source-ID probe on frozen Stage 2 embeddings) + `S3-E4a` (blind expert-review package prep) | Wave 0 + `S3-E5a` (fine-tune depth/LR ablation: `head-only`, `last-3`, `ft_lr=5e-5`, saving `last.pt` & `best_val_loss.pt`) | No scripts, no probes, no training |
| **Est. GPU Runtime** *(estimates)* | **~12–20 min** | **~7.7–9.8 hrs** *(+ Wave 0)* | **0 min** |
| **Est. Disk on `D:`** *(estimates)* | **< 30 MB** | **~595 MB** *(dual checkpoints)* | **0 MB** |
| **Free RAM Gate** | `≥ 1.20 GB` | **`≥ 1.50 GB`** *(watch `< 0.30 GB`)* | N/A |
| **Locked-Test Access** | **NONE** (`locked_test_touched: false`) | **NONE** (`locked_test_touched: false`) | **NONE** |
| **Gates Advanced** | **G1** *(partial — decodability only)* | **G1** + **G2** *(partial — tests H5)* | None |
| **Gates Still Blocked** | G2, G3, G4, G5 | G3, G4, G5 *(plus H2 mask test & H3 expert review)* | G1–G5 |
| **Main Strength** | Minimal compute; verifies source encoding before spending hours | Directly tests overfitting/fine-tune collapse (H5) observed in all 10 Stage 1/2 runs | Zero compute risk; waits for ground-truth expert labels |
| **Main Risk** | Does not prove causal reliance or improve blight recall | Runs hours of training before expert confirms `bacterial_blight` labels (`H3`) | Stalls technical diagnosis indefinitely if expert review is slow |
| **Recommended Default** | **Recommended starting gate** *(owner decides)* | Appropriate *only* after Wave 0 or if comfortable committing ~8–10 hrs now | Appropriate if expert review is imminent (days) |

---

## Non-Cascading Gate Independence Reminder
- Passing **G1** (source-bias diagnosis) does **not** pass **G2** (cross-source improvement).
- Passing **G2** does **not** pass **G3** (perturbation robustness).
- Passing **G1–G3** does **not** pass **G4** (Gujarat field validation with expert labels).
- Passing **G1–G4** does **not** pass **G5** (licences, OOD/wrong-crop rejection, calibration, `x3_pre_1` service compatibility, formal approval).

---

*Owner sign-off remains intentionally blank in [17-owner-decisions-required.md](17-owner-decisions-required.md).*

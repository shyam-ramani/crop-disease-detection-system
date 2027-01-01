# Tomato Leaf Disease Model — Phase 3 & 4 Comparison Report

**Date:** 2026-12-28  
**Dataset:** Clean grouped `PlantDoc Tomato` (`CC BY 4.0`, `split_manifest.csv`: `520 train` / `116 val` / `68 untouched test`; `0` SHA-256 leaks, `0` near-duplicate `group_id` leaks, `14` conflicting near-duplicate photos quarantined)  
**Settings:** Seed `42`, FP32, `batch_size=16`, `num_workers=0`, `cache_gb=0`, class-weighted CE, `label_smoothing=0.05`, `best_val_loss.pt` selected strictly on `val`, temperature `T` fitted strictly on `val`.  
**Existing Cotton/Groundnut models & production artifacts modified:** **NO**

---

## 1. Overall Architecture Comparison (Untouched Test Set, `n = 68`)

| Metric | **`efficientnet_b0`** *(Best Overall)* | **`mobilenet_v3_small`** | **`resnet18`** |
|---|---:|---:|---:|
| **Best epoch (`val_loss`)** | Ep 19 (`1.2839`) | Ep 17 (`1.3774`) | Ep 5 (`1.3615`, early stop Ep 10) |
| **Model size** | 15.61 MB | **5.95 MB** | 42.73 MB |
| **Latency (ms / photo)** | 46.55 ms | 34.02 ms | **29.56 ms** |
| **Temperature `T` (fitted on `val`)** | `1.0189` | `1.1544` | `1.0037` |
| **Test Accuracy** | **0.5882** | 0.5294 | 0.4412 |
| **Test Balanced Accuracy** | **0.5929** | 0.5339 | 0.4356 |
| **Test Macro F1** | **0.5813** | 0.5240 | 0.4136 |
| **Calibrated NLL** | **1.0191** | 1.2886 | 1.3325 |
| **Calibrated ECE** | `0.1006` | **`0.0999`** | `0.1448` |
| **Accepted share @ `0.70` conf** | **29.41%** (20/68) | 23.53% (16/68) | 23.53% (16/68) |
| **Accepted accuracy @ `0.70` conf** | **95.0%** (19/20) | 87.5% (14/16) | 87.5% (14/16) |
| **Uncertain / needs expert review @ `0.70`** | 70.59% (48/68) | 76.47% (52/68) | 76.47% (52/68) |

---

## 2. Per-Class Test Performance (`efficientnet_b0`, `n = 68`)

| Class | Support | Precision | Recall | F1 | Reliability Note |
|---|---:|---:|---:|---:|---|
| `yellow_leaf_curl_virus` | 6 | 1.0000 | 0.8333 | **0.9091** | Small n=6 |
| `septoria_leaf_spot` | 11 | 0.7500 | 0.8182 | **0.7826** | Strongest medium-n class |
| `late_blight` | 10 | 0.7500 | 0.6000 | **0.6667** | Moderate |
| `early_blight` | 9 | 0.6000 | 0.6667 | **0.6316** | Moderate |
| `healthy` | 8 | 0.4286 | 0.7500 | **0.5455** | Moderate false positives from diseased leaves |
| `bacterial_spot` | 8 | 0.5000 | 0.3750 | **0.4286** | Weak recall |
| `leaf_mold` | 6 | 0.2727 | 0.5000 | **0.3529** | Weak precision; small n=6 |
| `mosaic_virus` | 10 | 1.0000 | 0.2000 | **0.3333** | Severe under-recall (8/10 missed) |

*(Full per-class CSVs and 8×8 confusion matrices for all three architectures are saved in `D:\SmartCropHealth_Tomato_Runs\<exp>\eval\`.)*

---

## 3. Model Selection Decision & Honest Limitations

- **Best research candidate:** **`efficientnet_b0`** (`D:\SmartCropHealth_Tomato_Runs\tomato_efficientnet_b0_s42\best_val_loss.pt`) — leads decisively on Balanced Accuracy (**`0.5929`**), Macro F1 (**`0.5813`**), Calibrated NLL (**`1.0191`**), and Accepted Accuracy @ 0.70 (**`95.0%`**, 19/20), with near-tied ECE (`0.1006` vs `0.0999`).
- **Why NOT ready for production deployment:**
  1. Small real-world dataset (`520` train, `68` test; `±1` image shifts per-class recall by `9–17 pp`).
  2. Weak recall on `mosaic_virus` (`0.20`) and `bacterial_spot` (`0.375`).
  3. High abstention (`70.6%` routed to `uncertain_needs_expert_review` at `0.70` confidence).
  4. **Unverified publisher labels**, **0 Gujarat field tomato photos**, and **13 unsupported tomato diseases**.
  5. **No OOD / non-tomato leaf rejection** verified yet.

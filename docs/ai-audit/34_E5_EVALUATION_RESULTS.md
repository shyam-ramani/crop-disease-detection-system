# Experiment E5-A Evaluation Results: Post-Hoc OOD Detection

**Date:** 2026-12-21  
**Source Data:** [e5_evaluation_summary.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5/outputs/e5_evaluation_summary.json), [ood_dataset_summary.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5/data/ood_dataset_summary.json)  
**Frozen Classifiers:** Cotton E3-A (`T=0.6496`, Unfiltered Acc `0.9671`, Macro F1 `0.9713`); Groundnut E4 (`T=0.8007`, Unfiltered Acc `0.9259`, Macro F1 `0.9420`)

---

## 1. Unsupported Crop OOD Detection (`ood_test`, `n = 322`)

### 1.1 Cotton (`test = 486`, `ood_test = 322`)

| Detector | Threshold (Val 95% ID Ret) | AUROC | AUPR-OOD | FPR@95TPR | ID FRR | OOD Det Rate | Coverage | Selective Acc | Selective Macro F1 | AURC |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **MSP** | `0.1742` | `0.9533` | `0.9198` | `0.1749` | `0.0617` | **`0.7857`** | `0.9383` | `0.9868` | `0.9874` | `0.0039` |
| **Energy_Raw** | `-1.8689` | `0.9149` | `0.8492` | `0.2716` | `0.0370` | `0.4099` | `0.9630` | `0.9765` | `0.9792` | `0.0049` |
| **Energy_T** | `-1.6256` | `0.9346` | `0.8907` | `0.2366` | `0.0453` | `0.5932` | `0.9547` | `0.9849` | `0.9868` | `0.0043` |
| **Mahalanobis** | `4764.9978` | `0.9314` | `0.8988` | `0.2654` | **`0.0288`** | `0.5528` | `0.9712` | `0.9703` | `0.9747` | `0.0123` |
| **Combined** | `1.6579` | **`0.9633`** | **`0.9363`** | **`0.1461`** | **`0.0288`** | `0.6491` | `0.9712` | `0.9725` | `0.9764` | `0.0055` |

ROC Plot: [cotton/ood_roc_unsupported_crop.png](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5/outputs/cotton/ood_roc_unsupported_crop.png)

### 1.2 Groundnut (`test = 715`, `ood_test = 322`)

| Detector | Threshold (Val 95% ID Ret) | AUROC | AUPR-OOD | FPR@95TPR | ID FRR | OOD Det Rate | Coverage | Selective Acc | Selective Macro F1 | AURC |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **MSP** | `0.4383` | `0.7842` | `0.6757` | `0.9692` | **`0.0392`** | `0.3075` | `0.9608` | `0.9403` | `0.9548` | `0.0129` |
| **Energy_Raw** | `-2.5169` | `0.8275` | `0.7401` | `1.0000` | `0.0490` | `0.4907` | `0.9510` | `0.9309` | `0.9494` | `0.0351` |
| **Energy_T** | `-2.3634` | `0.8303` | `0.7483` | `1.0000` | `0.0490` | `0.5155` | `0.9510` | `0.9324` | `0.9514` | `0.0336` |
| **Mahalanobis** | `2972.2379` | `0.9346` | `0.8805` | `0.2979` | `0.0448` | `0.6646` | `0.9552` | `0.9283` | `0.9428` | `0.0494` |
| **Combined** | `1.2783` | **`0.9688`** | **`0.9318`** | **`0.1455`** | `0.0545` | **`0.8354`** | `0.9455` | `0.9349` | `0.9495` | `0.0298` |

ROC Plot: [groundnut/ood_roc_unsupported_crop.png](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5/outputs/groundnut/ood_roc_unsupported_crop.png)

---

## 2. Threshold Sensitivity Analysis (Unsupported Crop `ood_test`)

| Crop | Detector | 99% ID Ret (ID FRR / OOD DR) | 95% ID Ret (ID FRR / OOD DR) | 90% ID Ret (ID FRR / OOD DR) |
| :--- | :--- | :---: | :---: | :---: |
| Cotton | **MSP** | `0.0165 / 0.5373` | `0.0617 / 0.7857` | `0.1091 / 0.8913` |
| Cotton | **Energy_Raw** | `0.0144 / 0.1522` | `0.0370 / 0.4099` | `0.0967 / 0.6708` |
| Cotton | **Energy_T** | `0.0062 / 0.1708` | `0.0453 / 0.5932` | `0.1008 / 0.8137` |
| Cotton | **Mahalanobis** | `0.0103 / 0.3851` | `0.0288 / 0.5528` | `0.0658 / 0.6832` |
| Cotton | **Combined** | `0.0123 / 0.4317` | `0.0288 / 0.6491` | `0.0679 / 0.8199` |
| Groundnut | **MSP** | `0.0098 / 0.1646` | `0.0392 / 0.3075` | `0.0769 / 0.4348` |
| Groundnut | **Energy_Raw** | `0.0112 / 0.1460` | `0.0490 / 0.4907` | `0.1007 / 0.6553` |
| Groundnut | **Energy_T** | `0.0126 / 0.1677` | `0.0490 / 0.5155` | `0.0993 / 0.6584` |
| Groundnut | **Mahalanobis** | `0.0126 / 0.4068` | `0.0448 / 0.6646` | `0.1077 / 0.8137` |
| Groundnut | **Combined** | `0.0182 / 0.6242` | `0.0545 / 0.8354` | `0.1119 / 0.9193` |

---

## 3. Image Quality Gate vs. OOD Stress Evaluation (`poor_quality`, `n = 120` per crop)

The Image Quality Gate (`blur_min = 35.0`, `luma_min = 35.0`, `luma_max = 225.0`) is evaluated **separately** from OOD detectors:

| Crop | Clean ID False Rejection | Overall Poor-Quality Rejection | Blur Rejection | Dark Rejection | Overexposed Rejection |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Cotton | `0.0000` (`0%`) | `0.7083` (`70.83%`) | `0.1250` (`12.5%`) | `1.0000` (`100%`) | `1.0000` (`100%`) |
| Groundnut | `0.0000` (`0%`) | `0.6500` (`65.00%`) | `0.0000` (`0.0%`) | `1.0000` (`100%`) | `0.9500` (`95.0%`) |

- **Finding:** Exposure gating (`luma_min=35.0`, `luma_max=225.0`) catches `95%–100%` of dark and overexposed inputs with `0%` clean ID false rejection, whereas `blur_min=35.0` is too permissive for Gaussian-blurred leaves (`0%` Groundnut, `12.5%` Cotton).
- For reference (kept strictly separate from `unsupported_crop`), standalone OOD scores on `poor_quality` reached `AUROC = 0.9481` (Cotton Combined) and `0.8579` (Groundnut Energy_T).

---

## 4. Non-Plant & Unknown Disease Categories

- **Non-plant:** `0` images on disk → **INSUFFICIENT DATA** (not evaluated).
- **Unknown disease:** `0` images on disk → **INSUFFICIENT DATA** (not evaluated).

---

## 5. Key Findings & Experimental Recommendation

1. **Temperature-Scaled Energy vs. Raw Energy:** `Energy_T` consistently outperformed `Energy_Raw` on both Cotton (`AUROC 0.9346` vs `0.9149`) and Groundnut (`AUROC 0.8303` vs `0.8275`).
2. **Why Groundnut Logits Alone Struggle:** Groundnut E4 has `FPR@95TPR = 1.0000` for both `Energy_Raw` and `Energy_T` (`0.9692` for `MSP`), showing that logit-space detectors alone assign high confidence to unsupported crops. Adding 1280-D feature-space **Mahalanobis** distance drops Groundnut `FPR@95TPR` to `0.2979` (`AUROC 0.9346`).
3. **Strongest Experimental Approach:** **Combined (`Energy_T + Mahalanobis`, $w=0.50$, `diag_0.01` covariance)** is the strongest overall OOD detector across both crops:
   - **Cotton:** Highest AUROC (`0.9633`), highest AUPR-OOD (`0.9363`), lowest FPR@95TPR (`0.1461`), and lowest ID FRR (`0.0288`).
   - **Groundnut:** Highest AUROC (`0.9688`), highest AUPR-OOD (`0.9318`), lowest FPR@95TPR (`0.1455`), and highest OOD detection rate (`0.8354`).
4. **Status:** Experimental validation complete; **do not promote to production** until `non_plant` and `unknown_disease` evaluation sets and a tighter blur threshold are addressed.

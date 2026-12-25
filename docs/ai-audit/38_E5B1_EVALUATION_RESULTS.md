# Experiment E5-B1 Evaluation Results

**Date:** 2026-12-21  
**Source:** [e5b1_evaluation_summary.json](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b1/outputs/e5b1_evaluation_summary.json)  
**Baseline:** E5-A ([34_E5_EVALUATION_RESULTS.md](file:///c:/Users/Lenovo/smart-crop-health/docs/ai-audit/34_E5_EVALUATION_RESULTS.md))  
**Dataset Counts:** Cotton (`val=490`, `test=486`, `pq_test=120`), Groundnut (`val=712`, `test=715`, `pq_test=120`), Unsupported Crop (`ood_val=318`, `ood_test=322`).

---

## 1. Part A — `224x224` Image Quality Gate Results (`test/` vs `poor_quality ood_test/`)

### 1.1 Blur Metric Comparison (Threshold-Free AUROC & `val_p2` Operating Point)

| Crop | Metric | Test Blur AUROC | `val_p2` Threshold | Clean ID Blur FRR | Blur Rejection | Combined Gate Clean FRR | Combined Gate PQ Rejection |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Cotton | **E5-A Baseline** (`blur_min=35`) | — | `35.0` | `0.0000` | `0.1250` | `0.0000` | `0.7083` |
| Cotton | **`laplacian_var`** *(val-selected)* | **`1.0000`** | `76.0948` | `0.0144` | **`1.0000`** | `0.0144` | **`0.9833`** |
| Cotton | `tenengrad` | `0.9827` | `1848.2644` | `0.0082` | `0.7500` | `0.0082` | `0.9000` |
| Cotton | `fft_hf_ratio` | `0.8198` | `0.0305` | `0.0144` | `0.4500` | `0.0144` | `0.8000` |
| Groundnut | **E5-A Baseline** (`blur_min=35`) | — | `35.0` | `0.0000` | `0.0000` | `0.0000` | `0.6500` |
| Groundnut | **`laplacian_var`** *(val-selected)* | **`0.9044`** | `57.9508` | `0.0252` | **`0.6000`** | `0.0252` | **`0.8667`** |
| Groundnut | `tenengrad` | `0.7878` | `2580.9037` | `0.0266` | `0.3750` | `0.0266` | `0.7917` |
| Groundnut | `fft_hf_ratio` | `0.7793` | `0.0672` | `0.0224` | `0.2500` | `0.0224` | `0.7500` |

- Dark & Overexposed (`mean_luma < 35` or `> 225`) with `laplacian_var` at `val_p2`: Cotton `100%` dark / `95.0%` overexposed; Groundnut `100%` dark / `100%` overexposed.
- **Honest Assessment:** Removing uint8 clamping and evaluating at `224x224` improved Cotton blur rejection from `12.5%` to `100%` (`AUROC 1.0000`) and Groundnut from `0.0%` to `60.0%` (`AUROC 0.9044`). However, Groundnut blur rejection (`60.0%`) shows that mild blur on high-res photos downscaled to `224x224` still overlaps with naturally soft leaf backgrounds.

---

## 2. Part B — OOD Normalization Comparison (`unsupported_crop`, `n = 322`)

| Crop | Detector | Threshold (`val95`) | AUROC | AUPR-OOD | FPR@95TPR | ID FRR | OOD DR | Selective Acc | Coverage | AURC |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Cotton | `Combined_ZScore` (E5-A) | `1.6579` | `0.9633` | `0.9363` | `0.1461` | `0.0288` | `0.6491` | `0.9725` | `0.9712` | `0.0055` |
| Cotton | `Combined_Robust` (E5-B1) | `1.2939` | `0.9632` | `0.9361` | `0.1461` | `0.0288` | `0.6460` | `0.9725` | `0.9712` | `0.0055` |
| Groundnut | `Combined_ZScore` (E5-A) | `1.2783` | `0.9688` | `0.9318` | `0.1455` | `0.0545` | `0.8354` | `0.9349` | `0.9455` | `0.0298` |
| Groundnut | `Combined_Robust` (E5-B1) | `0.9901` | `0.9689` | `0.9320` | `0.1455` | `0.0559` | `0.8354` | `0.9348` | `0.9441` | `0.0297` |

- `Combined_Robust` and `Combined_ZScore` perform virtually identically (`±0.0001` AUROC).

---

## 3. Per-Crop & Per-Source OOD Breakdown (`Combined_ZScore`)

### 3.1 Per-Crop (`ood_test`)

| OOD Crop (`n`) | Cotton AUROC / OOD DR / FPR@95 | Groundnut AUROC / OOD DR / FPR@95 |
| :--- | :---: | :---: |
| `chilli` (`81`) | `0.9689` / `0.7284` / `0.1070` | `0.9442` / `0.6667` / `0.1650` |
| `plantdoc_other` (`80`) | `0.9739` / `0.7625` / `0.1235` | `0.9795` / `0.9000` / `0.1077` |
| `tomato` (`81`) | `0.9452` / `0.5062` / `0.2016` | `0.9687` / `0.8765` / `0.1175` |
| `wheat` (`80`) | `0.9654` / `0.6000` / `0.1111` | `0.9832` / `0.9000` / `0.0797` |

### 3.2 Per-Source (`ood_test`) & Leave-One-Source-Out (LOSO) Validation (`Combined_ZScore`)

| Source Dataset (`n_test` / `n_all`) | Cotton Per-Source (AUROC / OOD DR) | Cotton LOSO Unseen (`all_unseen`: AUROC / OOD DR) | Groundnut Per-Source (AUROC / OOD DR) | Groundnut LOSO Unseen (`all_unseen`: AUROC / OOD DR) |
| :--- | :---: | :---: | :---: | :---: |
| `chilli_mendeley_cropped` (`16` / `31`) | `0.9856` / `0.8750` | `0.9820` / `0.8387` (`w=0.5`) | `0.9707` / `0.8750` | `0.9741` / `0.8710` (`w=0.5`) |
| `chilli_mendeley_resized_raw` (`65` / `129`) | `0.9648` / `0.6923` | `0.9487` / `0.7287` (`w=0.75`) | `0.9376` / `0.6154` | `0.9411` / `0.6744` (`w=0.5`) |
| `plantdoc` (`80` / `160`) | `0.9739` / `0.7625` | `0.9609` / `0.7625` (`w=0.75`) | `0.9795` / `0.9000` | `0.9750` / `0.8500` (`w=0.5`) |
| `tomato_mendeley_khan` (`9` / `17`) | `0.9915` / `1.0000` | `0.9877` / `0.9412` (`w=0.5`) | `0.9786` / `0.8889` | `0.9805` / `0.8824` (`w=0.5`) |
| `tomato_mendeley_real_world` (`72` / `143`) | `0.9394` / `0.4444` | `0.9476` / `0.4755` (`w=0.5`) | `0.9675` / `0.8750` | `0.9677` / `0.8741` (`w=0.5`) |
| `wheat_mendeley_leaf` (`42` / `84`) | `0.9921` / `0.9524` | `0.9931` / `0.9524` (`w=0.5`) | `0.9681` / `0.8095` | `0.9748` / `0.8810` (`w=0.5`) |
| `wheat_mendeley_nitrogen_leaf_rust` (`38` / `76`) | `0.9359` / `0.2105` | `0.9350` / `0.2237` (`w=0.5`) | `1.0000` / `1.0000` | `0.9999` / `1.0000` (`w=0.5`) |

---

## 4. Other OOD Categories & Limitations

- **`non_plant` (`n = 0`) & `unknown_disease` (`n = 0`):** `INSUFFICIENT_DATA_ON_DISK` — no claims made.
- **Source Sample Size Caveat:** `tomato_mendeley_khan` (`n_test = 9`) and `chilli_mendeley_cropped` (`n_test = 16`) are small sources; `plantdoc` (`n_test = 80`), `tomato_mendeley_real_world` (`n_test = 72`), and `chilli_mendeley_resized_raw` (`n_test = 65`) carry the main statistical weight.
- **Cotton Weakness on Specific Sources:** `wheat_mendeley_nitrogen_leaf_rust` (`OOD_DR = 0.2105`) and `tomato_mendeley_real_world` (`OOD_DR = 0.4444`) show why post-hoc OOD alone does not replace a dedicated Crop/Leaf Identification Gate.

---

## 5. GO / NO-GO Recommendation for E5-B2

**Recommendation: CONDITIONAL GO for E5-B2**

- **GO** to build and evaluate **Layer 2 (Dedicated Crop/Leaf Identification Gate)** and curate the **`non_plant` (`>= 200` licensed images)** evaluation set so Cotton's low `OOD_DR` on `wheat_mendeley_nitrogen_leaf_rust` (`21.05%`) and `tomato_mendeley_real_world` (`44.44%`) is caught before disease classification.
- **HOLD** on claiming `unknown_disease` performance or promoting any detector to production until `non_plant` and expert-labeled `unknown_disease` datasets are curated and verified.

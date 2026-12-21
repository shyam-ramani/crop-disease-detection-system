# 05 — Model Performance Audit

> **Status:** Verified directly from `ml/evaluation/*.md`, `ml/evaluation/calibration-report.md`, `ml/evaluation/error-analysis.md`, and `ml/evaluation/inference-benchmark.md`.

## 1. Overall Comparison (Untouched Internal Test Sets)

Evaluation device: `cuda`.

| Crop | Architecture | Best Ep | Val Macro F1 | Test Acc | Macro Prec | Macro Recall | Macro F1 | Size (MB) | Params (M) | CUDA (ms/img) | CPU (ms/img) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cotton | `resnet18` | 13 | 0.9845 | 0.9695 | 0.9716 | 0.9641 | 0.9677 | 42.73 | 11.18 | 4.396 | **UNKNOWN** |
| **Cotton** | **`efficientnet_b0`** | **9** | **0.9909** | **0.9797** | **0.9810** | **0.9781** | **0.9791** | **15.63** | **4.02** | **12.209** | **26.237** |
| Groundnut | `resnet18` | 8 | 0.9402 | 0.9157 | 0.9375 | 0.9173 | 0.9258 | 42.73 | 11.18 | 3.304 | **UNKNOWN** |
| **Groundnut** | **`efficientnet_b0`** | **16** | **0.9611** | **0.9284** | **0.9461** | **0.9359** | **0.9402** | **15.62** | **4.02** | **11.426** | **22.222** |

Peak CUDA inference memory: `70.42 MB` (Cotton) / `70.38 MB` (Groundnut).

## 2. Per-Class Metrics (Served EfficientNet-B0 Models)

### Cotton (`n = 492`, 10 total errors)
| Class | Precision | Recall | F1-Score | Support | FN | FP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `alternaria_leaf_spot` | 1.0000 | 0.9231 | 0.9600 | 26 | 2 | 0 |
| `bacterial_blight` | 0.9846 | 0.9552 | 0.9697 | 67 | 3 | 1 |
| `curl_virus` | 1.0000 | 1.0000 | 1.0000 | 64 | 0 | 0 |
| `fusarium_wilt` | 1.0000 | 0.9792 | 0.9895 | 48 | 1 | 0 |
| `healthy` | 0.9846 | 1.0000 | 0.9922 | 64 | 0 | 1 |
| `herbicide_growth_damage` | 1.0000 | 1.0000 | 1.0000 | 42 | 0 | 0 |
| `leaf_hopper_jassids` | 0.9697 | 0.9697 | 0.9697 | 33 | 1 | 1 |
| `leaf_reddening` | 0.9770 | 0.9770 | 0.9770 | 87 | 2 | 2 |
| `leaf_variegation` | 1.0000 | 1.0000 | 1.0000 | 18 | 0 | 0 |
| `verticillium_wilt` | 0.8936 | 0.9767 | 0.9333 | 43 | 1 | 5 |

**Main Cotton Errors:** `alternaria_leaf_spot → verticillium_wilt` (2), `bacterial_blight → healthy` (1 — false negative of real disease). `verticillium_wilt` attracts the most false positives (5).

### Groundnut (`n = 712`, 51 total errors)
| Class | Precision | Recall | F1-Score | Support | FN | FP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `alternaria_leaf_spot` | 0.9844 | 0.9545 | 0.9692 | 66 | 3 | 1 |
| `early_leaf_spot` | 0.8661 | 0.8333 | **0.8494** | 132 | 22 | 17 |
| `healthy` | 0.9118 | 0.9476 | 0.9293 | 229 | 12 | 21 |
| `late_leaf_spot` | 0.9717 | 0.9904 | 0.9810 | 104 | 1 | 3 |
| `leaf_spot_combined` | 0.9683 | 0.9385 | 0.9531 | 65 | 4 | 2 |
| `nutrition_deficiency` | 0.8889 | 0.9600 | 0.9231 | 50 | 2 | 6 |
| `rosette_virus` | 1.0000 | 1.0000 | 1.0000 | 15 | 0 | 0 |
| `rust` | 0.9778 | 0.8627 | **0.9167** | 51 | 7 | 1 |

**Main Groundnut Errors:** Severe mutual confusion between `early_leaf_spot` and `healthy`:
- `early_leaf_spot → healthy`: **17** (false negatives — missed disease!)
- `healthy → early_leaf_spot`: **12** (false positives)
- `early_leaf_spot → nutrition_deficiency`: **4**
- `rust → early_leaf_spot`: **3**
- `rosette_virus` reports 1.0000 F1, **but only has `n = 15` test images** — statistically unreliable.

## 3. Confusion Matrices

Stored on disk (not embedded here):
- `ml/evaluation/cotton_efficientnet_b0_cm.png`
- `ml/evaluation/cotton_resnet18_cm.png`
- `ml/evaluation/groundnut_efficientnet_b0_cm.png`
- `ml/evaluation/groundnut_resnet18_cm.png`

## 4. Calibration Audit (Are Confidence Scores Genuinely Calibrated?)

**Yes — mathematically calibrated on the held-out internal validation set using Temperature Scaling** (Guo et al., ICML 2017; `ml/evaluation/validate_and_benchmark.py`).

| Metric | Cotton (`T = 1.0989`) | Groundnut (`T = 1.4766`) |
| --- | ---: | ---: |
| Val NLL (Before → After) | `0.0369` → `0.0365` | `0.1677` → `0.1494` |
| Val ECE (Before → After) | `0.0079` → `0.0073` | `0.0225` → `0.0044` |
| Test NLL (Before → After) | `0.1025` → `0.0972` | `0.2077` → `0.1807` |
| Test ECE (Before → After) | `0.0132` → `0.0133` | `0.0379` → `0.0155` |
| Test Confidence (mean / median / min) | `0.9844` / `0.9996` / `0.4786` | `0.9436` / `0.9946` / `0.4030` |
| Low-Confidence Flag (`< 0.70`) | `9 / 492` (`3` were errors) | `43 / 712` (`23` were errors) |

**Critical caveat:** Temperature scaling only calibrates probabilities **within the same distribution** as the validation set (same Mendeley sources, cameras, and regions). On **out-of-distribution (OOD)** real-world farm photos, these scores **will be overconfident and miscalibrated**.

## 5. Confidence vs. Accuracy vs. Calibrated Confidence

- **Model Confidence (Raw Softmax):** `max(softmax(logits))`. Modern CNNs tend to be severely overconfident because minimizing cross-entropy pushes logits larger even after accuracy plateaus (Guo et al., 2017).
- **Actual Classification Accuracy:** Fraction of labeled images in an evaluation set predicted correctly (`correct / total`). It is a dataset-level metric, not a per-image guarantee.
- **Calibrated Confidence:** Softmax probabilities adjusted by temperature `T > 0` (`softmax(logits / T)`) fit on a held-out validation set so that among predictions with ~80% confidence, ~80% are actually correct **on in-distribution data**.

## 6. Unseen Real-World Field Performance

**NOT VERIFIED.** As explicitly noted in `ml/evaluation/error-analysis.md`:
> *"No independent Cotton or Groundnut field photographs exist outside the Mendeley datasets in `ml/datasets/raw/`."*

Real-world accuracy on unseen farmer smartphones, lighting conditions, backgrounds, and regions is currently **UNKNOWN**.

# 20 — E0 vs. E1 Comparative Validation Audit

> **Scope:** Read-only audit comparing baseline **E0** (`ml/models/*`) against **E1** (`ml/experiments/e1/outputs/*`). No E0 or E1 checkpoints, splits, or datasets were modified.

---

## 1. Are E0 and E1 Test Sets Identical?

**No.** `prepare_e1.py` ran a fresh group-stratified split after Cotton cross-class conflict quarantine (`60` files removed), which changed group ordering and shuffling (`seed=42`). Consequently, E0 and E1 were evaluated on **different** 15% test partitions:

| Crop | E0 Test Count | E1 Test Count | Common Test Images (`E0 ∩ E1`) | E0 Test → E1 Train / Val | E1 Test → E0 Train / Val | Label Mismatches on Common |
| --- | ---: | ---: | ---: | --- | --- | ---: |
| **Cotton** | 492 | 486 | **82** (`16.7%` / `16.9%`) | 330 / 73 | 347 / 57 | **0** |
| **Groundnut** | 712 | 715 | **96** (`13.5%` / `13.4%`) | 495 / 121 | 509 / 110 | **0** |

**Key Implication:** Comparing E0's full-test score (`n=492` / `712`) directly against E1's full-test score (`n=486` / `715`) reflects **split variance** in addition to pipeline changes. Evaluating both models on the **exact same common test subset** (`82` Cotton, `96` Groundnut) removes split variance (though note each model's common subset has `0` overlap with its own training set).

---

## 2. Common Test Subset Evaluation (`E0` vs. `E1` on Identical Images)

| Crop | Common `n` | Model | Accuracy | Balanced Acc | Macro Prec | Macro Recall | **Macro F1** | Errors |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Cotton** | 82 | E0 | 0.9512 | 0.9487 | 0.9451 | 0.9487 | 0.9456 | 4 |
| **Cotton** | 82 | **E1** | **0.9634** | **0.9598** | **0.9709** | **0.9598** | **0.9640** | **3** |
| **Groundnut** | 96 | **E0** | **0.9688** | **0.9658** | **0.9658** | **0.9658** | **0.9644** | **3** |
| **Groundnut** | 96 | E1 | 0.9479 | 0.9575 | 0.9548 | 0.9575 | 0.9542 | 5 |

---

## 3. Cotton — Separate Analysis

### Common Test Subset (`n = 82`) Per-Class Comparison
| Class (Support) | E0 P / R / F1 | E1 P / R / F1 |
| --- | --- | --- |
| `alternaria_leaf_spot` (3) | 1.0000 / 1.0000 / 1.0000 | 1.0000 / 1.0000 / 1.0000 |
| `bacterial_blight` (9) | 0.8750 / 0.7778 / 0.8235 | 0.8000 / 0.8889 / **0.8421** |
| `curl_virus` (12) | 1.0000 / 1.0000 / 1.0000 | 1.0000 / 1.0000 / 1.0000 |
| `fusarium_wilt` (11) | **1.0000** / 0.9091 / **0.9524** | 0.9091 / 0.9091 / 0.9091 |
| `healthy` (10) | 0.9091 / 1.0000 / 0.9524 | **1.0000** / 1.0000 / **1.0000** |
| `herbicide_growth_damage` (10) | 1.0000 / 1.0000 / 1.0000 | 1.0000 / 1.0000 / 1.0000 |
| `leaf_hopper_jassids` (3) | 1.0000 / 1.0000 / 1.0000 | 1.0000 / 1.0000 / 1.0000 |
| `leaf_reddening` (15) | 1.0000 / 1.0000 / 1.0000 | 1.0000 / 1.0000 / 1.0000 |
| `leaf_variegation` (4) | 1.0000 / 1.0000 / 1.0000 | 1.0000 / 1.0000 / 1.0000 |
| `verticillium_wilt` (5) | 0.6667 / 0.8000 / 0.7273 | **1.0000** / 0.8000 / **0.8889** |

- **Most Confused Cotton Pairs (Full E1 Test `n=486`, 18 errors):**
  1. `bacterial_blight → healthy`: **4** (critical disease false negatives)
  2. `leaf_reddening → bacterial_blight`: **3**
  3. `bacterial_blight → fusarium_wilt`: **2**
  4. `verticillium_wilt → bacterial_blight`, `fusarium_wilt → bacterial_blight`, `bacterial_blight → leaf_reddening`, `leaf_variegation → healthy`, `curl_virus → leaf_reddening`, `curl_virus → leaf_hopper_jassids`, `leaf_hopper_jassids → curl_virus`, `leaf_reddening → leaf_hopper_jassids`, `leaf_reddening → herbicide_growth_damage`: **1 each**
- **Common-Subset Takeaway:** On the exact same `82` images, **E1 outperformed E0** (`0.9640` vs `0.9456` Macro F1), eliminating `bacterial_blight → healthy` (`1 → 0`) and improving `verticillium_wilt` precision (`0.6667 → 1.0000`).

---

## 4. Groundnut — Separate Analysis

### Common Test Subset (`n = 96`) Per-Class Comparison
| Class (Support) | E0 P / R / F1 | E1 P / R / F1 |
| --- | --- | --- |
| `alternaria_leaf_spot` (13) | 1.0000 / 0.9231 / 0.9600 | 1.0000 / **1.0000** / **1.0000** |
| `early_leaf_spot` (14) | **0.9286** / 0.9286 / **0.9286** | 0.8125 / 0.9286 / 0.8667 |
| `healthy` (33) | **1.0000** / **1.0000** / **1.0000** | 0.9688 / 0.9394 / 0.9538 |
| `late_leaf_spot` (12) | 0.9231 / **1.0000** / **0.9600** | **1.0000** / 0.9167 / 0.9565 |
| `leaf_spot_combined` (7) | 0.8750 / 1.0000 / 0.9333 | **1.0000** / 1.0000 / **1.0000** |
| `nutrition_deficiency` (6) | **1.0000** / 1.0000 / **1.0000** | 0.8571 / 1.0000 / 0.9231 |
| `rosette_virus` (3) | 1.0000 / 1.0000 / 1.0000 | 1.0000 / 1.0000 / 1.0000 |
| `rust` (8) | 1.0000 / 0.8750 / 0.9333 | 1.0000 / 0.8750 / 0.9333 |

- **Most Confused Groundnut Pairs (Full E1 Test `n=715`, 56 errors):**
  1. `early_leaf_spot → healthy`: **20** (35.7% of all errors)
  2. `healthy → early_leaf_spot`: **13** (23.2% of all errors — combined `33/56 = 58.9%`)
  3. `alternaria_leaf_spot → leaf_spot_combined`: **4**
  4. `rust → early_leaf_spot`: **3**; `late_leaf_spot → early_leaf_spot`: **3**
  5. `nutrition_deficiency → rust` / `early_leaf_spot`, `leaf_spot_combined → healthy`, `late_leaf_spot → rust`: **2 each**
- **Common-Subset Takeaway:** `early_leaf_spot ↔ healthy` remains the dominant bottleneck (`33/56` full-test errors; `3/5` common-subset errors). `CenterCrop(224)` alone can crop peripheral leaf-margin spots on wide `1200×800` images, motivating `RandomResizedCrop` in **E2**.

---

## 5. Quarantine Impact on Class Balance

- **Cotton:** `30` conflicting hashes (`60` files) quarantined + `199` same-class duplicates excluded (`3,510 → 3,251` kept originals). Largest reductions: `healthy` (`590 → 426`, `-27.8%`), `bacterial_blight` (`468 → 435`), `alternaria_leaf_spot` (`173 → 158`), `fusarium_wilt` (`337 → 316`), `verticillium_wilt` (`312 → 291`), `curl_virus` (`431 → 426`). Overall max/min class imbalance ratio (`leaf_reddening: 578` / `leaf_variegation: 116` = **`4.98×`**) did **not** change.
- **Groundnut:** `0` conflicting hashes (`0` quarantined files); `25` same-class duplicates excluded (`4,778 → 4,753`). Max/min ratio (`healthy: 1,529` / `rosette_virus: 95` = **`16.09×`**) remained unchanged.

---

## 6. Verification of Temperature Scaling & Metric Calculations

- **Validation-Only Temperature Scaling:** Verified in `ml/experiments/e1/evaluate_e1.py` (line 121): `temp = fit_temperature(val_logits, val_targets)` optimizes `T` strictly on `val/` logits (`LBFGS` minimizing validation NLL). `test_logits` is never accessed during `fit_temperature`.
- **Metric Calculation Integrity:** Verified `accuracy_score`, `balanced_accuracy_score`, `precision_recall_fscore_support(..., average="macro")`, `confusion_matrix`, `compute_ece` (10-bin), and `F.cross_entropy` (NLL) in `ml/experiments/e1/evaluate_e1.py` match `e1_evaluation_summary.json` and `19_E1_EVALUATION_RESULTS.md`.

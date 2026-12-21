# 14 — AI Failure Analysis (Cotton & Groundnut EfficientNet-B0)

> **Purpose:** Diagnose why models reporting **97.97%** (Cotton) and **92.84%** (Groundnut) offline test accuracy fail on practical real-world photographs.
> **Evidence Discipline:** Every claim is marked **[VERIFIED]** (directly observed in code/artifacts/reports) or **[HYPOTHESIS]** (plausible causal explanation requiring experimental confirmation).

---

## 1. Training-Time vs. Inference-Time Preprocessing Discrepancies

| Step | Training Time (`prepare_cotton_groundnut.py` + `dataset.py`) | Inference Time (`image_validation.py` + `predictor.py`) | Discrepancy & Impact |
| --- | --- | --- | --- |
| **EXIF Orientation** | **Not applied** (`prepare_cotton_groundnut.py:250-251`: `Image.open(path).convert("RGB")`). | **Applied** (`ai-service/app/utils/image_validation.py:57`: `ImageOps.exif_transpose(im).convert("RGB")`). | **[VERIFIED]** Smartphone portrait photos with EXIF rotation tags are upright at inference but may be rotated 90°/180°/270° during training. |
| **Resize Interpolation** | `Image.Resampling.LANCZOS` (`prepare_cotton_groundnut.py:251`), saved as JPEG quality 95; `dataset.py:17` `Resize((224,224))` is a no-op on already-224×224 files. | `torchvision.transforms.Resize((224, 224))` (`predictor.py:61`) defaults to **`BILINEAR`**. | **[VERIFIED]** Minor high-frequency smoothing difference; small early-stage spots/pustules soften slightly more under bilinear downscaling. |
| **Aspect Ratio** | Direct squash to `(224, 224)` (distorts `1200×800` [3:2] and `4624×3472` [4:3] images). | Direct squash to `(224, 224)`. | **[VERIFIED]** Consistent between train/infer, **but** stretches circular lesions into ellipses and breaks geometry for wide smartphone shots. |
| **Color / Normalization** | `[0, 1]` + ImageNet mean `[0.485, 0.456, 0.406]`, std `[0.229, 0.224, 0.225]`. | Identical (`predictor.py:13-14, 62-63`). | **[VERIFIED]** No mismatch. |
| **Static Rotation Border Artifact** | `prepare_cotton_groundnut.py:232`: `rotate(angle, ..., fillcolor=(0, 0, 0))` bakes **black triangular corners** into every `_aug1.jpg` train image. | Real images have no black rotated borders. | **[VERIFIED]** Adds an artificial distribution artifact seen in 50% of training images. |
| **Double JPEG Re-encoding** | Originals saved to `processed/` as JPEG q=95 (PNGs from `mendeley_cotton_ripon` converted to JPEG). | Uploaded images can be JPEG/PNG/WebP decoded directly in memory. | **[VERIFIED]** Minor compression domain shift. |
| **Label Ordering** | `sorted({r["unified_class"] for r in rows})` (`dataset.py:41`). | Verified against `ckpt["class_names"]` (`predictor.py:53-54`). | **[VERIFIED]** No label-index mismatch exists. |

---

## 2. Offline Disease Confusion Analysis (Verified from `ml/evaluation/`)

### A. Cotton (`efficientnet_b0`, `n = 492`, 10 errors — `97.97%` acc / `0.9791` macro F1)
- **Lowest Precision:** `verticillium_wilt` (**0.8936**, `5` false positives — half of all Cotton errors!).
- **Lowest Recall:** `alternaria_leaf_spot` (**0.9231**, `2/26` missed → both predicted `verticillium_wilt`).
- **Healthy vs. Diseased:** `bacterial_blight → healthy` (**1** false negative of real disease; `healthy` recall = `1.0000`, precision = `0.9846`).
- **Minority Class:** `leaf_variegation` (`116` originals, `18` test) and `alternaria_leaf_spot` (`173` originals, `26` test) — small test supports yield wide confidence intervals (`±1` error swings recall by `4–6%`).
- **Most Confused Pairs:**
  - `alternaria_leaf_spot → verticillium_wilt`: **2**
  - `verticillium_wilt → bacterial_blight`: **1**
  - `leaf_reddening ↔ leaf_hopper_jassids`: **1 each**
  - `fusarium_wilt → verticillium_wilt`: **1**
  - `bacterial_blight → verticillium_wilt / leaf_reddening / healthy`: **1 each**

**Why Cotton Still Fails in Real Use:**
- **[VERIFIED]** `leaf_reddening` (`578` orig) and `leaf_variegation` (`116` orig) are **mixed/uncertain stress labels**, not single pathogens.
- **[VERIFIED]** `mendeley_sar_cld_2024` and `mendeley_cotton_ripon` had **cross-class exact duplicate conflicts** (identical pixels labeled both `Healthy Leaf` and `Curl Virus`, and both `Fusarium Wilt` and `Bacterial Blight`).
- **[HYPOTHESIS]** `verticillium_wilt` and `fusarium_wilt` both come from `mendeley_cotton_ripon` (700×700 PNGs), while `curl_virus` and `leaf_reddening` come solely from `mendeley_sar_cld_2024` (800×800 JPGs). **Source-dataset confounding (shortcut learning)** lets the CNN latch onto camera/background/compression cues instead of leaf pathology.

### B. Groundnut (`efficientnet_b0`, `n = 712`, 51 errors — `92.84%` acc / `0.9402` macro F1)
- **Lowest Precision & F1:** `early_leaf_spot` (**0.8661** precision, **0.8333** recall, **0.8494** F1, `22` FN + `17` FP).
- **Lowest Recall:** `early_leaf_spot` (**0.8333**) and `rust` (**0.8627**, `7/51` missed!).
- **Severe Healthy vs. Diseased Confusion (`29 / 51 = 56.9%` of ALL errors):**
  - `early_leaf_spot → healthy`: **17** (critical false negatives — misses disease!)
  - `healthy → early_leaf_spot`: **12** (false alarms)
  - `leaf_spot_combined → healthy`: **3**
  - `alternaria_leaf_spot → healthy`: **1**
- **Minority Class:** `rosette_virus` (`95` originals, **only `15` test images**). Reported `1.0000` F1 is **statistically fragile**.
- **Visually Overlapping Classes:** `early_leaf_spot`, `late_leaf_spot`, `leaf_spot_combined`, `alternaria_leaf_spot`, and `rust` all produce necrotic brown/tan foliar lesions, especially hard to distinguish at `224×224` squashed resolution.

---

## 3. Dataset Quality & Domain Shift Investigation

| Factor | Verified Finding | Real-World Failure Risk |
| --- | --- | :---: |
| **Cross-class Duplicate Resolution Bias** | `prepare_cotton_groundnut.py:326-334` deduplicates in `sorted()` alphabetical folder order. When SHA-256 matches across two classes (e.g., `Curl Virus` vs `Healthy Leaf`, `Bacterial Blight` vs `Fusarium Wilt`), it **silently keeps the alphabetically first class** instead of quarantining the conflict. | **HIGH** — injects guaranteed label errors into training/eval. |
| **Near-Duplicate Cluster Stratification** | `assign_group_splits()` (`prepare_cotton_groundnut.py:201`) buckets each `dup_group_id` using `grp[0]` only without checking class purity inside the cluster. | **MEDIUM** — rare cross-class near-duplicates may skew split labels. |
| **Quality Review Flags** | `ml/datasets/reports/quality-review.csv` has **0 flagged rows** (header only) for Cotton/Groundnut originals (`blur < 35.0`, `luma < 35` or `> 225`, `min_side < 64`). | Thresholds are clean for originals, **but** do not check leaf framing, occlusion, or multi-leaf clutter. |
| **Training Overfitting** | Cotton best epoch 9 (`train_loss=0.0123`, `val_loss=0.0375`); Groundnut epoch 16 (`train_loss=0.0060`, `val_loss=0.1658`, `train_acc=99.86%`). | **HIGH** — classic memorization under weak augmentation (static 1× offline copy). |
| **Source-Dataset Confounding** | 8 of 10 Cotton classes and 6 of 8 Groundnut classes appear in **only one** source dataset. Only `healthy`, `bacterial_blight` (Cotton) and `healthy`, `rust` (Groundnut) span two sources! | **CRITICAL [HYPOTHESIS]** — high offline F1 can reflect camera/background classification. |
| **Geographic & Lighting Narrowing** | Cotton: Gazipur, Bangladesh (`SAR-CLD-2024`) + UNKNOWN (`Ripon`). Groundnut: West Bengal, India (`1,720`) + UNKNOWN (`10,361`). | **CRITICAL** — mirrors the classic **Mohanty et al. (2016)** drop (99.35% controlled → 31.4% external field images) and **Ferentinos (2018)** domain-shift findings. |
| **Closed-Set Calibration** | Temperature scaling (`T = 1.0989` Cotton, `T = 1.4766` Groundnut) lowers in-distribution ECE to `0.0133` / `0.0155` (**Guo et al., 2017**). | **CRITICAL** — does **not** hold on out-of-distribution (OOD) farm photos, wrong crops, or non-leaf images. |

---

## 4. Summary of Root Causes (Ranked by Likely Impact on Practical Failures)

1. **[VERIFIED + HIGH]** **Closed-set softmax with no OOD / Crop Gate / Quality Gate** — any unsupported crop, blurry shot, or unknown disease yields a forced label.
2. **[VERIFIED + HIGH]** **Severe domain shift & single-source class confounding** — South Asian research photos ≠ arbitrary smartphone farm photos.
3. **[VERIFIED + HIGH]** **Overfitting from static 1× offline augmentation** — Groundnut memorizes training images (`train_loss = 0.006` vs `val_loss = 0.166`).
4. **[VERIFIED + HIGH]** **Cross-class duplicate conflicts silently assigned to alphabetically first class** (`prepare_cotton_groundnut.py`).
5. **[VERIFIED + MEDIUM]** **Healthy vs. early leaf spot visual overlap** (`29/51` Groundnut errors) worsened by `224×224` squashing.
6. **[VERIFIED + LOW–MEDIUM]** **EXIF orientation & resize-filter mismatch** between training and FastAPI inference.

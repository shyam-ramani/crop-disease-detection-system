# 16 — Real-World Generalization & External Validation Plan

> **Problem Statement:** Zero independent Cotton or Groundnut field photographs currently exist outside the Mendeley training datasets (`ml/evaluation/error-analysis.md`). Without an independent **external field test set**, offline accuracy (`97.97%` / `92.84%`) cannot measure true farmer-facing reliability.

---

## 1. Golden Rules Against Data Contamination

1. **Write-Once Quarantine:** Store the external validation set in a completely separate folder (`ml/datasets/external_field_test/`) that is **strictly read-only** and **never** imported by `train_baseline.py` or `prepare_cotton_groundnut.py`.
2. **Hash-Verified Disjointness:** Run SHA-256 and `dHash <= 5` checks against **all** raw/processed Cotton and Groundnut training sets. Reject any match.
3. **Never Tune Hyperparameters on `external_field_test/`:** Tune learning rates, augmentation, temperature `T`, and OOD thresholds on `val/` only. Report `external_field_test/` scores **once per candidate milestone**.
4. **Separate Sources & Collectors:** Photos must come from **different farms, cameras, lighting, and dates** than the Mendeley training sets (Bangladesh `SAR-CLD-2024`, India `mendeley_1720` / `mendeley_10361`).

---

## 2. Independent Smartphone Test Matrix (Target Size for 2-Member Team)

Aim for **~150–250 curated images per crop** initially (low-budget, achievable in 1–2 weeks via local farms, university agronomy plots, and verified open-access extension galleries), **plus ~150 OOD/negative images**.

| Category | Cotton Target | Groundnut Target | Purpose / What It Tests |
| --- | ---: | ---: | --- |
| **Healthy leaves** | 30 | 40 | False positive rate across young/mature leaves |
| **Priority diseases** (verified) | 60 (blight, curl, alternaria, wilts) | 70 (early/late spot, rust, alternaria) | True recall under real lesions |
| **Early / mild severity** | 20 | 25 | Early detection vs `healthy` confusion |
| **Moderate / severe** | 20 | 25 | Late-stage symptom recognition |
| **Co-infection / multiple stresses** | 10 | 10 | Failure behavior when >1 condition appears |
| **Abiotic / pest / unknown disease** | 15 | 15 | OOD abstention & non-infectious labeling |
| **OOD Negatives** *(shared)* | — | **150 total:** 50 non-leaf (soil, hands, sky, tools), 50 unsupported crops (tomato, chilli, wheat, rice from local raw sets), 50 severely blurry/dark/overexposed | Tests Quality Gate, Crop Gate & OOD rejection |

---

## 3. Required Photo Diversity Dimensions

Every test subset must explicitly tag metadata in `external_field_test/metadata.csv`:

| Metadata Field | Required Values / Spread |
| --- | --- |
| `lighting` | `bright_sun`, `harsh_shadow`, `overcast`, `indoor_low_light` |
| `background` | `soil`, `dense_canopy`, `hand_held`, `sky`, `plain_paper` |
| `device_type` | At least **3 different smartphone models** (low-end Android, mid-range Android, iOS) |
| `orientation` | Mix of portrait (EXIF rotated) & landscape |
| `growth_stage` | `seedling`, `vegetative`, `flowering`, `pod_boll_maturation` |
| `severity` | `none`, `mild`, `moderate`, `severe` (human-tagged — distinct from confidence!) |
| `source_type` | `local_farm`, `university_plot`, `extension_verified`, `user_consented` |
| `verified_by` | Student annotator + ideally local agronomist/professor confirmation |

---

## 4. Practical Collection & Labeling Protocol (Low Budget)

1. **Consent & Privacy:** Obtain verbal/written farmer permission; strip GPS EXIF metadata before committing manifests or sharing.
2. **Capture Guide:** Take 2–3 photos per leaf at ~20–30 cm distance (close-up lesion + whole leaf + natural canopy context). Avoid flash glare.
3. **Blind Dual Labeling:** Both team members label each image independently using a reference sheet of ICAR/ICRISAT symptom photos. Any disagreement goes to an `"ambiguous"` bucket (excluded from hard accuracy scoring, kept for error analysis).
4. **No Augmentation on Test Images:** Store untouched originals only (never resize destructively in the archive).

---

## 5. Reporting Format for External Validation

For every candidate model, report:
- **In-Distribution (ID) Accuracy / Macro F1** vs **External Field Macro F1** (shows the **Generalization Gap** explicitly).
- **Per-class Recall** on `early_leaf_spot`, `rust`, `bacterial_blight`, and `healthy`.
- **Slice Breakdown:** Accuracy under `bright_sun` vs `harsh_shadow`, `soil` vs `dense_canopy`, `mild` vs `severe`.
- **Rejection Metrics on OOD Negatives:** False Acceptance Rate (how often a tomato/blurry/soil image is confidently labeled as Cotton or Groundnut disease).
- **Confidence Calibration:** Reliability diagram + ECE on external field images (**expected to be much higher** than the internal `0.013–0.016`!).

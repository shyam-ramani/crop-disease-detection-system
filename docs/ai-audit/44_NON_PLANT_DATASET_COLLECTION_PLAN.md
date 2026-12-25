# E5-B2 Non-Plant Dataset Collection & Deduplication Plan

**Date:** 2026-12-21  
**Target Output Directory (Future E5-B2 Execution):** `ml/datasets/raw/non_plant/` & `ml/experiments/e5b2/data/`  
**Status:** Planning Only — Do not download or modify datasets yet.

---

## 1. Directory Structure & Target Counts

```text
ml/datasets/raw/non_plant/
├── soil_ground/      (Target: 200+ images)
├── hands_tools/      (Target: 150+ images)
├── environment/      (Target: 150+ images)
└── other_objects/    (Target: 150+ images)
```

- **Minimum Smoke Floor:** `200` images (`50` per subcategory; ~`100 train / 50 val / 50 test`).
- **Recommended Production-Audit Target:** **`650+` images** across the 4 subcategories, split source-aware:
  - **Train:** `>= 320` (`~80` per subcategory)
  - **Validation:** `>= 165` (`~40+` per subcategory)
  - **Test:** `>= 165` (`~40+` per subcategory)

---

## 2. Source-Aware Allocation & Leakage Prevention

| Subcategory | Train Sources | Val / Test Sources (Isolated) | Leakage Control |
| :--- | :--- | :--- | :--- |
| `soil_ground` | `SoilClass` (`CC BY 4.0`, subset) + Wikimedia `Category:Soil` (`CC0`/`CC BY 4.0`) | `Soil Moisture Dataset` (`CC BY 4.0`, grouped by capture session) + separate Wikimedia authors | Never split `Soil Moisture` time-series intervals across splits; group by `dHash <= 5` |
| `hands_tools` | Wikimedia `Category:Agricultural_tools` & `Agricultural_machines` (`CC0`/`CC BY 4.0`) | Open Images V7 (`Human hand`, `Tool`, CC BY verified) + distinct Wikimedia authors | Group by Wikimedia `Author` / Open Images `AuthorProfileURL` so one photographer stays in one split |
| `environment` | Open Images V7 (`Building`, `Sky`, CC BY verified) | Wikimedia Commons (`CC0`/`CC BY 4.0` sky/buildings/indoor) | Disjoint platforms/authors between `train` and `val`/`test` |
| `other_objects` | Wikimedia Commons (`CC0`/`CC BY 4.0` insects, bark, fruits, flowers) | Open Images V7 (`Insect`, `Flower`, `Fruit`, CC BY verified) | Deduplicate with SHA-256 + `dHash <= 5` against all ID (`cotton`, `groundnut`) and `other_crop_leaf` images |

### Mandatory Manifest Schema (`non_plant_manifest.csv`)
Every downloaded image must record:
`image_id`, `subcategory`, `source_name`, `source_url`, `author`, `license`, `attribution_text`, `sha256`, `dhash_hex`, `width`, `height`, `session_or_author_group`, `split` (`train`/`val`/`test`).

---

## 3. Real Farmer Upload Gap Analysis

The 4 clean `non_plant` subcategories alone **do not** cover all real farmer upload failure modes. Missing negative examples must be tracked separately:

| Missing Negative Case | Natural Real-World vs. Artificial | Where It Should Be Evaluated |
| :--- | :--- | :--- |
| **Blurry non-plant images** | Natural motion-blurred soil/hand uploads (preferred) vs. synthetic blur | Layer 1 (`Quality Gate`) first; residual blur in Layer 2 |
| **Poor-lighting non-plant** | Natural twilight/shadow farm photos vs. synthetic brightness scaling | Layer 1 (`Quality Gate`) + Layer 2 robustness check |
| **Unsupported crop leaves** | Natural Chilli/Wheat/Tomato/PlantDoc field photos (already on disk) | Layer 2 `other_crop_leaf` class (NOT `non_plant`) |
| **Small leaf portion / soil + small leaf** | Natural partial-leaf / wide-shot field photos | Separate **borderline abstention (`uncertain`) stress set** — do not force-label as `non_plant` |
| **Multi-object cluttered scenes** | Natural PlantDoc / Open Images multi-object scenes | Layer 2 abstention & false-acceptance stress test |

*Rule:* Always separate **natural real-world** negative photos from **artificially degraded** copies in all evaluation tables.

---

## 4. License Compliance Checklist

- [ ] Only `CC0` or `CC BY 4.0` (verified per dataset AND per image for Open Images V7 / Wikimedia Commons).
- [ ] Zero `NC` (Non-Commercial), `ND` (NoDerivatives), `SA` (ShareAlike), or research-only datasets (`MIT Indoor`, `11k Hands`, `Oxford 102`, `IP102`, `Fruits 360`).
- [ ] `ATTRIBUTIONS_NON_PLANT.md` generated from manifest `author` + `source_url` + `license`.
- [ ] `ml/datasets/raw/non_plant/` covered by `.gitignore` (`ml/datasets/raw/`).

---

## 5. GO / NO-GO Recommendation for Dataset Preparation

**Recommendation: GO for Curating Approved `non_plant` Sources**

- **GO** to implement a reproducible download + license-verification + deduplication script for **Mendeley `SoilClass` + `Soil Moisture` (`CC BY 4.0`)**, **Wikimedia Commons (`CC0` / `CC BY 4.0` API filter)**, and **Open Images V7 (per-image CC BY verified subset)** targeting `650+` clean images (`>= 320 train / >= 165 val / >= 165 test`).
- **NO-GO** for using `MIT Indoor`, `11k Hands`, `Oxford 102 Flowers`, `IP102`, or `Fruits 360`.

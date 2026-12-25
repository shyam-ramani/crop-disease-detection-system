# E6.4 — Field Dataset Quality Audit

**Date:** 2026-12-25  
**Scope:** Quality, leakage, duplicate, and environmental-coverage audit of available evaluation datasets (`n = 0` private unseen-farm photos; public `test` splits audited as supplementary evidence).

---

## 1. Genuinely Independent Field Dataset

- **Field images collected from unseen farms:** **`0`** (audit status: **PENDING COLLECTION**).
- **Duplicate / leakage status:** Not applicable until field collection begins; must enforce SHA-256 + perceptual dHash + farm-level `pseudonymous_farm_id` grouping.

---

## 2. Public Test Dataset Quality & Leakage Audit

| Dataset (`test` split) | Images | Corrupt / Unreadable | Exact / Near-Dup Leakage Across Splits | Key Quality / Balance Findings |
| :--- | :---: | :---: | :--- | :--- |
| `e1_cotton` (`test`) | 486 | 0 | 0 (`dup_group_id` enforced) | Minority class `leaf_variegation` small; mixed `mendeley_sar_cld_2024` + `mendeley_cotton_ripon` |
| `e1_groundnut` (`test`) | 715 | 0 | 0 (`dup_group_id` enforced) | `rosette_virus` smallest (`15` test); `groundnut_mendeley_10361` raw images vs `groundnut_mendeley_1720` |
| `e5b2_gate` (`test`) | 3,164 | 0 | 0 (`author_group` & `dup_group_id` enforced) | `non_plant` `soil_ground` in `test` has only **`n = 10`** (Wikimedia only; 180 Mendeley SoilClass kept in `train` only to prevent session leakage) |
| `gate_stress_manifest.csv` | 1 | 0 | Isolated | `np_00446` (`blurry_candidate`, low Laplacian variance) kept out of normal training/test |
| `e5/data/poor_quality/ood_test` | Synthetic | 0 | Isolated from train/val | Gaussian-blurred & synthetic low/high-light stress images derived from `test` |

# AI Reliability V2 Audit & Experiment Summary

**Date:** 2026-12-25  
**Current Readiness Status:** **`INTERNAL TESTING ONLY`**  
**V2 Feature Flags:** `ENABLE_V2_RELIABILITY_PIPELINE=false`, `ENABLE_AI_RELIABILITY_V2=false` (OFF by default)

---

> **Update 2026-12-26:** V1 and V2 were compared on the same photos, with benchmarks and a staging decision, in
> [89_AI_SERVICE_PRODUCTION_READINESS.md](../ai-audit/89_AI_SERVICE_PRODUCTION_READINESS.md).

## 1. Experiment Progression (`E1`–`E5-B8.1`)

| Stage | Objective | Dataset / Model | Key Metrics | Decision & Limitations |
| :--- | :--- | :--- | :--- | :--- |
| **E1** | Clean EXIF + `Resize(256)->CenterCrop(224)` + conflict quarantine + baseline augmentation | Cotton (`486` test) & Groundnut (`715` test), EfficientNet-B0 | Cotton F1 `0.9676`, Groundnut F1 `0.9375` | **Adopted** as clean baseline (`docs/ai-audit/18`–`20`). |
| **E2** | Stronger medical augmentation (`RandomResizedCrop`, `ColorJitter`) | E1 manifests, EfficientNet-B0 | Underperformed E1 overall | **Rejected** (`docs/ai-audit/21`–`23`). |
| **E3-A / E3-B** | Label smoothing (`0.05`) vs. discriminative LR | E1 manifests, EfficientNet-B0 | **E3-A Cotton F1 `0.9713`** (selected); E3-B underperformed | **E3-A frozen for Cotton** (`T=0.6496`). Groundnut Early Leaf Spot FN increased under E3-A (`24`–`27`). |
| **E4** | Focal Loss (`gamma=2.0`, class weights) for Groundnut | Groundnut E1 manifest, EfficientNet-B0 | **Groundnut F1 `0.9420`** | **E4 frozen for Groundnut** (`T=0.8007`); `early_leaf_spot` recall remains weakest (`0.8364` post-gate). |
| **E5-A / E5-B1** | Combined Energy_T + Mahalanobis OOD (`w=0.5`, `diag_0.01`) + 224×224 float64 Laplacian blur/luma gate | 5-fold Group-Stratified CV + `poor_quality` | Cotton AUROC `0.9633`, Groundnut AUROC `0.9688` | **Frozen** (`docs/ai-audit/30`–`38`). Zero unknown-disease images available. |
| **E5-B2 / B5** | 4-class MobileNetV3-Small Crop/Leaf Gate (`T=1.6212`, `tau_margin=0.30`) + SHA-256 exported bundle | `gate_manifest.csv` (`15,850` rows incl. `651` `non_plant`) | Test coverage `95.47%` Cotton (Sel Acc `0.9720`), `91.19%` Groundnut (Sel Acc `0.9371`) | **Frozen** (`docs/ai-audit/49`–`65`). `soil_ground` `test` has only `n=6`. |
| **E5-B6 / B7 / B8.1** | FastAPI `/v2/predict/{crop}` + path containment + Express `predictDiseaseV2()` + shared circuit breaker + React UI | Live stack (`React + Express + FastAPI + PostgreSQL`) + stub | All live accepted, `422` rejection, `502` malformed, `503` circuit breaker & V1 regression verified | **Verified** (`docs/ai-audit/66`–`88`). Requires `requires_expert_review: true` on all rejections; `severity: null` in V2. |

---

## 2. Critical Limitations (Why Not Production-Ready)
1. **Zero independent unseen-farm photographs (`n = 0`):** All accuracies reflect public Mendeley/PlantDoc/Wikimedia test splits, not unseen farms.
2. **Zero unknown-disease samples (`n = 0`):** Post-gate OOD rejection of novel Cotton/Groundnut diseases is unverified.
3. **Human agricultural expert review pending (`0 / 20`):** Blinded review manifest prepared (`docs/ai-audit/e6-field-validation/blinded_expert_review_cases.csv`), awaiting qualified plant pathologists.
4. **Calibration ≠ Ground Truth:** High temperature-scaled confidence does not guarantee correctness on unseen field domains.

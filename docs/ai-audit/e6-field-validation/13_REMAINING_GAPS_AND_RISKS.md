# E6.13 — Remaining Gaps & Risks Register

**Date:** 2026-12-25

| ID | Gap / Risk | Severity | Current Evidence | Mitigation / Next Action |
| :- | :--- | :---: | :--- | :--- |
| G1 | **Zero unseen-farm field photographs** | **CRITICAL** | `n = 0` private/external farm photos; all evaluation relies on public datasets. | Execute field collection protocol (`03_INDEPENDENT_DATASET_PROVENANCE.md`) across `5–10` independent farms. |
| G2 | **Zero unknown Cotton/Groundnut disease samples** | **CRITICAL** | `n = 0` unknown-disease images; OOD rejection on novel Cotton/Groundnut diseases is unverified. | Collect `>= 30` novel disease/pest/abiotic stress samples per crop and measure post-gate OOD recall. |
| G3 | **Agricultural expert review pending** | **HIGH** | `0 / 20` blinded cases reviewed; recommendation templates lack formal agronomist sign-off. | Distribute `blinded_expert_review_cases.csv` to KVK / university plant pathologists. |
| G4 | **Soil & background `test` underrepresentation** | **HIGH** | `wikimedia_commons:soil_ground` `test` has `n = 6` (`val` `n = 4`); `mendeley_soilclass` (`180`) isolated in `train`. | Collect `>= 100` independent field soil/background photos (dark, red, sandy, wet, dry). |
| G5 | **Groundnut `early_leaf_spot` recall (`0.8364`)** | **MEDIUM** | Weakest supported disease class (`F1 = 0.8558`, `110` accepted of `132`). | Monitor closely during unseen-farm pilot; prioritize field samples for `early_leaf_spot` vs `healthy`. |
| G6 | **Rare classes `< 30` test samples** | **MEDIUM** | Groundnut `rosette_virus` (`15`), Cotton `leaf_variegation` (`18`), `alternaria_leaf_spot` (`23`). | Expand field collection for minority classes. |
| G7 | **Single-process in-memory circuit breaker** | **LOW** | `FastApiAiClient` singleton tracks failures per Node.js process. | Document for single-instance deployment; use shared store if horizontally scaled. |
| G8 | **V2 `severity` is `null` (`Unavailable`)** | **LOW** | Intentional decoupling from confidence; UI displays `Unavailable`. | Coordinate with Member 2 if lesion-area severity estimation is added later. |

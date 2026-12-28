# 09 — Stage 3 Risk Register

**Design Status:** PROPOSAL ONLY — NOT EXECUTED

| ID | Category | Risk Description | Impact | Likelihood | Mitigation Strategy |
|---|---|---|---|---|---|
| **R1** | **Scientific** | **Correlated groundnut folds (`10361 ↔ 1720`, 710 similar pairs)** make groundnut transfer look falsely strong. | High | High | Always report `cotton` (`SAR-CLD ↔ Ripon`) and `groundnut` (`10361 ↔ 1720`) **separately per source**; never let groundnut mask cotton collapse. |
| **R2** | **Data** | **Unverified publisher labels** for `cotton/bacterial_blight` may actually differ botanically between `Ripon` and `SAR-CLD`. | Critical | Medium | Complete `S3-E4a` blind agricultural expert review of sampled images before concluding the failure is purely algorithmic. |
| **R3** | **Data** | **Missing unseen-test coverage (8/16 classes)** and **missing `val` (4/16 classes)** prevent full-model evaluation. | High | Certain | Never report unannotated 16-class macro F1; document missing classes explicitly on every result table. |
| **R4** | **Technical** | **Segmentation mask errors** in `E2b`/`E2c` clip marginal blight lesions or leave leaf borders visible. | Medium | High | Manually inspect ≥ 50 random masks per source before training `E2b`/`E2c`; report mask quality explicitly. |
| **R5** | **Technical** | **System RAM exhaustion** (5.86 GB total; previously triggered `ABORT_LOW_RAM`). | High | High | Enforce `≥ 1.50 GB` pre-flight check, `< 0.30 GB` watchdog, fresh Python process per run, `num_workers=0`, `cache_gb=0`. |
| **R6** | **Operational** | **OS sleep mid-run** inflates wall-clock timings and interrupts long `D2` runs (observed in Stage 2 `X3-A_D2_seed43`). | Low | Medium | Keep laptop plugged in with sleep disabled during approved runs; log active epoch time separately from wall time. |
| **R7** | **Scientific** | **Locked-test contamination** via repeated inspection or hyperparameter tuning. | Critical | Low | Keep `locked_test_manifest.csv` unread in Stage 3 code; enforce `locked_test_touched: false` in every `metrics.json`. |
| **R8** | **Scientific** | **Over-interpreting synthetic perturbations** (`E3a`) as proof of real-world field generalization. | Medium | Medium | Report synthetic perturbation results in a strictly separate section from real cross-collection evaluations. |
| **R9** | **Governance** | **Licence conflicts (`Ripon`, `1720`)** block commercial/farmer-facing deployment regardless of Stage 3 accuracy. | High | Certain | Treat all Stage 3 work strictly as **research-only** (`commercial_use: NOT_APPROVED`). |

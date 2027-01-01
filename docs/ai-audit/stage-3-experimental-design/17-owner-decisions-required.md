# 17 — Owner Decisions Required Before Stage 3 Execution

**Date:** 2026-12-28  
**Project Owner:** Shyam Ramani  
**Status:** **PENDING — NO EXECUTION AUTHORIZED**

Please decide each item below explicitly before any Stage 3 script or training run is executed:

| ID | Decision Required | Options | Impact |
|---|---|---|---|
| **OD-1** | **Initial execution wave** | **(A)** Wave 0 only (`S3-E1b` source-ID probe, ~15 min)<br>**(B)** Wave 0 + `S3-E5a` (`D1` first, then `D2`)<br>**(C)** Pause all training until `S3-E4a` expert review finishes | Controls immediate compute spend (~15 min vs ~8–10 hrs vs 0 hrs). |
| **OD-2** | **Augmentation ablation granularity (`S3-E2a`)** | **(A)** Run separated single-factor `S3-E2a-geom` + `S3-E2a-photo` first<br>**(B)** Run bundled `S3-E2a-full` first as a fast screen (bundle confound disclosed) | Scientific isolation vs compute efficiency. |
| **OD-3** | **Statistical seed budget** | **(A)** Keep `n=3` seeds (MDE: `D1 ≥ +0.071`, `D2 ≥ +0.092`)<br>**(B)** Escalate promising P0 winners to `n=5` seeds later | Precision of confidence intervals vs runtime. |
| **OD-4** | **Leaf-segmentation tool for `S3-E2b`/`E2c`** | **(A)** Defer `E2b`/`E2c` until after `E1b` + `E5a` + `E1a` + `E2a`<br>**(B)** Specify an approved lightweight segmentation tool & mask QC reviewer | Gate for causal background/foreground testing. |
| **OD-5** | **Agronomic / practical success thresholds** | Provide target minimum recall / max FN rate for `cotton/bacterial_blight` *(or keep **undefined** until external agricultural expert is engaged)* | Separates statistical screening from farmer-facing targets. |
| **OD-6** | **Agricultural expert engagement (`S3-E4a`)** | Name/timeline for qualified agronomist/plant pathologist to review sampled `Ripon` vs `SAR-CLD` `bacterial_blight` and `groundnut` `early_leaf_spot ↔ healthy` | Required to resolve **H3** and satisfy **G4**. |
| **OD-7** | **Gujarat field data & licence resolution** | Confirm timeline for (a) Gujarat field photo collection and (b) Ripon/1720 licence clarification + ImageNet commercial-use decision | Does not block research-only G1–G3; **blocks G4 and G5**. |

---

## Sign-Off Block *(Intentionally Blank)*
- **Project Owner:** *(Shyam Ramani — pending)*
- **Decisions (OD-1 … OD-7):** *(blank)*
- **Authorized Wave / Run IDs:** *(blank)*
- **Date:** *(blank)*

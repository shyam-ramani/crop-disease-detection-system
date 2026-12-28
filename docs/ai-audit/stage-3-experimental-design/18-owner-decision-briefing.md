# 18 — Owner Decision Briefing (OD-1 through OD-7)

**Date:** 2026-12-28  
**Prepared for:** Shyam Ramani (Project Owner)  
**Basis:** [14-corrective-action-closure-report.md](14-corrective-action-closure-report.md), [15-revised-experimental-matrix.md](15-revised-experimental-matrix.md), [16-revised-stage-3-execution-prerequisites.md](16-revised-stage-3-execution-prerequisites.md), [17-owner-decisions-required.md](17-owner-decisions-required.md)  
**Documents `01`–`17` modified:** **NO**  
**Sign-off filled / decisions made on owner's behalf:** **NO**  
**Execution status:** **NOT AUTHORIZED**

---

## OD-1 — Initial Stage 3 Execution Wave

1. **Exact decision question:** Which initial Stage 3 execution scope (if any) do you authorize: Wave 0 only, Wave 0 + Wave 1, or Pause?
2. **Why this decision matters:** Determines immediate GTX 1650 compute commitment, diagnostic-first discipline, and whether source-ID separability is measured *before* spending 7.5–9.5 hours on backbone ablations.
3. **Available options:**
   - **(A)** Wave 0 only (`S3-E1b` source-ID linear probe on frozen Stage 2 embeddings + `S3-E4a` expert-review protocol preparation).
   - **(B)** Wave 0 + Wave 1 (`S3-E1b` + `S3-E4a` + `S3-E5a` fine-tuning depth/LR ablation on `D1`/`D2`).
   - **(C)** Pause all Stage 3 compute until `S3-E4a` expert review finishes.
4. **Technical consequences:** (A) fits only 6 small linear probes (~12–20 min total, `< 10 MB` disk) using a strict `train`/`val` probe split; (B) adds up to 18 full EfficientNet-B0 training runs (~7.5–9.5 hrs, ~565 MB disk saving `last.pt` + `best_val_loss.pt`); (C) uses zero compute now and delays testing H5.
5. **Scientific risks:** (A) proves linear source *decodability*, not causal reliance; (B) risks spending hours on `S3-E5a` before confirming whether publisher `bacterial_blight` labels are even botanically consistent; (C) delays progress if expert review takes weeks.
6. **Compute & data implications:** All options keep `locked_test_manifest.csv` **strictly untouched**. (A) needs `≥ 1.20 GB` free RAM; (B) needs `≥ 1.50 GB` free RAM, sleep disabled, and strict `D2` cotton-only `val` interpretation.
7. **Recommended default option:** **(A) Wave 0 only** *(decision remains yours)*.
8. **Why preferable:** Highest information gain per minute; immediately tests H1 source-encoding without risking hours of GPU time or premature tuning.
9. **What remains uncertain:** Whether `S3-E1b` alone will cleanly separate H1 from H3/H5 without `S3-E5a` and `S3-E4a`.
10. **Authorizes any experiment?** **YES, only for the explicitly named wave** once signed off by you — nothing is authorized today.

---

## OD-2 — Augmentation Ablation Granularity (`S3-E2a`)

1. **Exact decision question:** Should augmentation ablations run single-factor (`geom` vs `photo` vs `blur`) or as a bundled screen (`S3-E2a-full`) first?
2. **Why this decision matters:** Balances scientific attribution (knowing *which* transform breaks shortcuts) against GTX 1650 runtime.
3. **Available options:** **(A)** Separated single-factor (`S3-E2a-geom`, `S3-E2a-photo`, optionally `blur`); **(B)** Bundled `S3-E2a-full` as a fast screen first.
4. **Technical consequences:** (A) cleanly isolates geometric vs photometric shortcuts (`+20%` CPU transform cost for `photo`); (B) halves initial runtime but cannot attribute gains to any single transform.
5. **Scientific risks:** (A) costs more compute if neither works; (B) produces bundle-confounded evidence that still requires follow-up single-factor runs if it succeeds.
6. **Compute & data implications:** (A) `geom`+`photo` at 2 seeds = 8 runs (~4.1–5.0 hrs, ~250 MB); (B) `full` at 3 seeds = 6 runs (~2.6–3.2 hrs, ~190 MB).
7. **Recommended default option:** **(A) Separated `geom` + `photo`** *(if Wave 2 is later reached)*.
8. **Why preferable:** Prevents confounding and directly maps to H1 (color/lighting) vs H2 (framing/crop).
9. **What remains uncertain:** Whether any single transform alone is enough without combining geometry + color jitter.
10. **Authorizes any experiment?** **NO** — defines future Wave 2 design only.

---

## OD-3 — Statistical Seed Budget

1. **Exact decision question:** Keep `n=3` seeds for P0 comparisons or expand promising winners to `n=5` seeds?
2. **Why this decision matters:** With `n=3` (`df=4`), minimum detectable difference is large (`D1 ≥ +0.0713`, `D2 ≥ +0.0916`).
3. **Available options:** **(A)** `n=3` seeds throughout; **(B)** `n=3` for screening, escalating *only* promising P0 winners to `n=5`.
4. **Technical consequences:** (A) matches Stage 2 directly; (B) tightens 95% CIs on winners only without wasting compute on failed ablations.
5. **Scientific risks:** (A) risks false negatives on moderate `+0.04–0.06` gains; (B) adds ~60–110 min per escalated variant.
6. **Compute & data implications:** Same data (`split_v1`); adding 2 seeds adds ~1.5–1.8 hrs on `D1`+`D2` per variant.
7. **Recommended default option:** **(B) Screen with `n=3`, escalate promising winners to `n=5`**.
8. **Why preferable:** Respects the GTX 1650 budget while fixing low statistical power on real candidates.
9. **What remains uncertain:** True seed variance of new recipes (e.g., `S3-E1a` or `S3-E5a` may differ from `X3-A`).
10. **Authorizes any experiment?** **NO** — statistical protocol parameter only.

---

## OD-4 — Leaf-Segmentation Tool for `S3-E2b` / `S3-E2c`

1. **Exact decision question:** Defer mask-based background/foreground diagnostics until after Wave 0–2, or select a specific local segmentation tool now?
2. **Why this decision matters:** `S3-E2b` (background-only) and `S3-E2c` (foreground-only) are the most direct causal tests of H2, but unvalidated masks can clip lesions or create silhouette shortcuts.
3. **Available options:** **(A)** Defer until after `E1b` + `E5a` + `E1a` + `E2a`; **(B)** Approve a specific lightweight local segmentation tool + manual QC reviewer (`≥ 50 masks/source`).
4. **Technical consequences:** (A) keeps immediate scope lean inside `5.86 GB` RAM; (B) adds a prerequisite mask-generation & QC phase before `E2b` can run.
5. **Scientific risks:** Deferring leaves H2 (background shortcut) untested directly; rushing an unvalidated tool risks garbage-in/garbage-out conclusions.
6. **Compute & data implications:** Requires `~100–200 MB` disk for masks + non-silhouette fill verification (inpaint / mean+noise).
7. **Recommended default option:** **(A) Defer until Wave 0–1 evidence is reviewed**.
8. **Why preferable:** Avoids premature tool installation/RAM risk before checking `S3-E1b` and `S3-E5a`.
9. **What remains uncertain:** Which lightweight segmentation method runs cleanly in `5.86 GB` RAM without clipping blight lesions.
10. **Authorizes any experiment?** **NO**.

---

## OD-5 — Agronomic / Practical Success Thresholds

1. **Exact decision question:** Set explicit minimum `cotton/bacterial_blight` recall and max FN targets now, or keep them **undefined** pending expert input?
2. **Why this decision matters:** Separates *statistical* screening (MDE) from *real-world farmer safety* (**G4/G5**).
3. **Available options:** **(A)** Keep agronomic thresholds **undefined** until expert consultation; **(B)** Record preliminary owner target clearly marked `NOT_EXPERT_VERIFIED`.
4. **Technical consequences:** (A) prevents arbitrary unvalidated numbers from leaking into gates; (B) gives a provisional reference only.
5. **Scientific risks:** Setting arbitrary thresholds without agronomy input creates false confidence or impossible bars.
6. **Compute & data implications:** Zero compute cost.
7. **Recommended default option:** **(A) Keep undefined until agricultural expert input**.
8. **Why preferable:** Scientifically honest and aligned with C1.
9. **What remains uncertain:** Acceptable clinical miss rate for Cotton Bacterial Blight in Gujarat smallholder fields.
10. **Authorizes any experiment?** **NO**.

---

## OD-6 — External Agricultural Expert Engagement (`S3-E4a`)

1. **Exact decision question:** Identify who can perform blind review of sampled `Ripon` vs `SAR-CLD` `bacterial_blight` and `groundnut` `early_leaf_spot ↔ healthy` images, and on what timeline?
2. **Why this decision matters:** Without expert review, **H3** (symptom/label mismatch) cannot be separated from algorithmic shortcutting, and **G4** cannot pass.
3. **Available options:** **(A)** Assign a qualified agronomist/plant pathologist on a defined timeline; **(B)** Proceed with G1/G2 technical diagnostics first while flagging all labels as `PUBLISHER_UNVERIFIED`.
4. **Technical consequences:** (A) unlocks true label-reliability evidence; (B) limits all conclusions to publisher-label consistency.
5. **Scientific risks:** Relying on `TEAM_AGREED` non-expert labels can falsely validate or reject a model.
6. **Compute & data implications:** Zero GPU cost; small offline review package (`< 20 MB`, outside Git, no locked-test images).
7. **Recommended default option:** **(A) Engage expert in parallel with Wave 0**.
8. **Why preferable:** Expert review takes calendar time and does not consume GPU resources.
9. **What remains uncertain:** Availability and turnaround of an external expert.
10. **Authorizes any experiment?** **NO** — data/label governance action.

---

## OD-7 — Gujarat Field Data & Licence Resolution

1. **Exact decision question:** Define the timeline/plan for (a) independent Gujarat field photo collection (+ 3rd cotton source) and (b) `Ripon`/`1720` licence clarification + ImageNet commercial-use decision?
2. **Why this decision matters:** **G4 (field validation)** and **G5 (production consideration)** are permanently blocked without these, regardless of Stage 3 accuracy.
3. **Available options:** **(A)** Run research-only Stage 3 (`G1–G3`) in parallel with licence clarification emails and Gujarat collection planning; **(B)** Pause all Stage 3 work until licences and field data are finalized.
4. **Technical consequences:** (A) advances scientific understanding under `commercial_use: NOT_APPROVED`; (B) halts all technical progress until legal/field dependencies close.
5. **Scientific risks:** Even a successful Stage 3 on `split_v1` **cannot** claim Gujarat field readiness or commercial legality.
6. **Compute & data implications:** Zero cloud/upload cost; strictly protects `locked_test_manifest.csv` and preserves existing provenance.
7. **Recommended default option:** **(A) Parallel research-only track (`G1–G3`) while pursuing licences & Gujarat data**.
8. **Why preferable:** Keeps progress honest without weakening legal or field-validation gates.
9. **What remains uncertain:** Author response times for `Ripon` (`CC BY-NC 4.0`) and `1720` (`CC BY-NC-ND 4.0`), and field-collection logistics.
10. **Authorizes any experiment?** **NO** — strategic/governance decision only.

# X3 Final Governance Decisions — Preparation Package

**Project:** `C:\Users\Lenovo\smart-crop-health` (active development on `C:` only)  
**Prepared:** 28 December 2026  
**Source governance report:** [X3_TRAINING_GOVERNANCE.md](X3_TRAINING_GOVERNANCE.md) (28 December 2026) and [x3.json](../../ml/cloud/governance/x3.json)  
**Status:** **PREPARATION ONLY — TRAINING CLOSED, X3 LOCKED, PRODUCTION BLOCKED**

> [!IMPORTANT]
> This document prepares all unresolved X3 governance decisions for explicit review and sign-off by the Project Lead (**Shyam Ramani**). It does **not** approve any threshold, licence waiver, workflow rule change, dataset exclusion, or model promotion. No training was started, no locked list or plan was modified, no emails were sent, no external datasets were downloaded, and no production/backend/frontend/inference files were changed.

---

## 1. Confirmed Decisions

The following decisions are already confirmed and recorded as fixed inputs:

| Topic | Confirmed Decision | Current Code / Record Location |
|---|---|---|
| Project Lead | **Shyam Ramani** | Pending insertion into `approvers.json` (template currently has empty `name`) |
| Member 1 role | Member 1 (Shyam Ramani) | Same-person check impact documented in Section 4 |
| Member 2 | **ramit7707** (GitHub) | [approvers.json](../../ml/cloud/templates/approvers.json) (`reviewer`, `data_reviewer`) |
| X3 training status | **Research-only under conditional approval** (`CONDITIONALLY_APPROVED_RESEARCH_ONLY`) | [plan.json](../../ml/experiments/v3_shared_x3/configs/plan.json), [x3.json](../../ml/cloud/governance/x3.json) |
| Intended training hardware | Local **NVIDIA GTX 1650** on this machine | [x3_source.json](../../ml/cloud/templates/x3_source.json), [x3_job_options.json](../../ml/cloud/templates/x3_job_options.json) |
| Cloud / uploads | **No cloud GPU rental; no dataset uploads** | `provider: "project"` in `x3_source.json` |
| External downloads | **No external dataset downloads** during this task | Confirmed |
| Blind photo review | Both members independently perform blind photo reviews (`ml/experiments/v3_shared_x3/review.py`) | [review.py](../../ml/experiments/v3_shared_x3/review.py) (unchanged) |
| Meaning of `TEAM_AGREED` | **`TEAM_AGREED` is NOT expert verification** (neither member is an external agricultural expert) | [X3_TRAINING_GOVERNANCE.md](X3_TRAINING_GOVERNANCE.md) |
| Disagreement handling | Disagreements remain **`UNRESOLVED`** | [review.py](../../ml/experiments/v3_shared_x3/review.py) |
| Existing artifacts | Existing **V1 / V2 / X0 / X1 / X2** artifacts remain unchanged | `ml/models/`, `ml/v3_candidate/` |
| Production model | Current production V1 models remain unchanged; **production use of X3 is blocked** | [model_registry.json](../../ai-service/model_registry.json) |

---

## 2. Pending Project Lead Decisions (Summary Checklist)

Every item below requires an explicit decision by **Shyam Ramani** before X3 can move toward training or evaluation:

| ID | Decision Area | Question Requiring Project Lead Decision | Current State |
|---|---|---|---|
| **D1** | Licence resolution (Ripon Cotton & Groundnut 1720) | Choose path: (1) send author clarification drafts and wait for written reply, (2) obtain legal/university research-use decision, or (3) authorize a new fallback X3 plan excluding both collections. | **OPEN** |
| **D2** | ImageNet pretrained weights | Confirm research-only acceptance of ImageNet start weights and record that commercial use remains **NOT_APPROVED** / unresolved unless cleared separately. | **OPEN** |
| **D3** | `approvers.json` identity entry | Confirm exact `name` (e.g., `Shyam Ramani`) and whether Member 1 and Project Lead are the same person (impacts Section 4 workflow). | **OPEN** |
| **D4** | Two-member approval workflow | Choose **Option A** (preserve current rules; identify a third person/role) or **Option B** (approve a documented two-member research workflow change). | **OPEN** |
| **D5** | Evaluation gate thresholds (all 9 X3 metrics) | Approve specific `threshold` values, including the missing `summary.unseen_lowest_class_recall` limit, and sign `agreed_by` + `agreed_on` in `gates.json`. | **OPEN** |
| **D6** | `unknown-diseases` V1 baseline discrepancy | Confirm which V1 cotton unknown-disease false-acceptance figure governs (`0.8154` for V1 EfficientNet-B0 in `summary.csv` vs `0.8308` recorded in `x3.json`, which matches unused ResNet18 in `summary.csv`). | **OPEN** |
| **D7** | Plan unlock (`plan.json` status) | Only after D1–D6 are closed and preconditions verified on real storage (`D:\SmartCropHealth_MLOps`): explicitly change `status` in `ml/experiments/v3_shared_x3/configs/plan.json` to `APPROVED`. | **BLOCKED** |
| **D8** | Production compatibility & service integration | Approve future roadmap (Section 5) with Member 2 (`ramit7707`) separately; production remains blocked until all 7 gates, licences, Gujarat field data, and expert validation are satisfied. | **BLOCKED** |

---

## 3. Task 1 — Licence Resolution Preparation

### 3.1 Preserved Provenance Evidence & Exact Licence Conflicts

All existing provenance evidence in the repository is preserved untouched. The automated provenance module ([provenance.py](../../ml/pipeline/provenance.py)) flags any source with conflicting licence statements as `LICENSE_CONFLICT` (`severity: "review"`), and `commercial_use` is hardcoded to `"NOT_APPROVED"` across dataset and candidate records.

| Property | Ripon Cotton (`mendeley_cotton_ripon`) | Groundnut 1720 / Sasmal (`groundnut_mendeley_1720`) |
|---|---|---|
| **DOI / Version** | `10.17632/t9hgvk2h9p.1` (Mendeley Data v1) | `10.17632/x6x5jkk873.1` (Mendeley Data v1; note v2 URL `.../x6x5jkk873/2` also cited in [02_RESEARCH_SOURCE_REGISTER.md](../agricultural-intelligence/02_RESEARCH_SOURCE_REGISTER.md)) |
| **Dataset URL** | https://data.mendeley.com/datasets/t9hgvk2h9p/1 | https://data.mendeley.com/datasets/x6x5jkk873/1 |
| **Authors (from repo audit)** | Ripon, Gani, Niha, Rahat, Toufiq, Maisha, Ahmed (2025) ([03_DATASET_AUDIT.md](../ai-audit/03_DATASET_AUDIT.md)) | Sasmal, Das, Dhal, Saheb, Abu Khurma ([03_DATASET_AUDIT.md](../ai-audit/03_DATASET_AUDIT.md)) |
| **Origin / Geography** | Bangladesh (exact site unknown) | West Bengal, India |
| **Dataset page licence** | **CC BY 4.0** | **CC BY 4.0** |
| **Conflicting licence statement** | **CC BY-NC 4.0** (article / mirror holding apparently identical photos) | **CC BY-NC-ND 4.0** (associated article / university record: https://digibug.ugr.es/handle/10481/93961) |
| **Exact conflict question** | Does the **Non-Commercial (NC)** restriction in the article/mirror govern the Mendeley dataset photos, or does the Mendeley **CC BY 4.0** licence govern? | (1) Does the article's **NC-ND** licence cover the dataset photos, or only the article text? (2) If **NoDerivatives (ND)** applies to the photos, do **resized images** or **trained neural network weights** constitute derivative works? |
| **Repo source status** | `UNRESOLVED` / `LICENSE_CONFLICT` ([data_sources.py](../../ml/v3_candidate/data_sources.py)) | `UNRESOLVED` / `LICENSE_CONFLICT` ([data_sources.py](../../ml/v3_candidate/data_sources.py)) |
| **Photos in X3 `train_val_manifest.csv`** | **590** (`train`: 495, `val`: 95; plus `familiar_test`: 121, `review_first`: 52, `not_used`: 610) | **888** (`train`: 888, `val`: 0; plus `decision_first`: 432, `unknown_test`: 95, `not_used`: 305) |
| **Role in current X3 folds** | `D1` and `full`: **training**; `D2`: **dev_test** | `D2` and `full`: **training**; `D1`: **dev_test** |
| **Impact on current 21 runs** | Every run uses Ripon for training (`D1`, `full`) or dev testing (`D2`). | Every run uses 1720 for training (`D2`, `full`) or dev testing (`D1`). |

> [!WARNING]
> **Other sources (no conflict, but no legal review recorded):** `mendeley_sar_cld_2024` (`10.17632/b3jy2p6k8w.2`) and `groundnut_mendeley_10361` (`10.17632/22p2vcbxfk.3`) state **CC BY 4.0** consistently on both dataset record and article (`LICENSE_STATED_NOT_REVIEWED`), without formal legal sign-off. The data review step (`ml.cloud review-data`) can technically accept a `LICENSE_CONFLICT`, **but for X3 it must NOT do so** until one of the three resolution paths is completed and recorded. This document is not legal advice.

### 3.2 Author Clarification Email Drafts (DO NOT SEND)

> **Status:** Draft only. **No emails have been sent.** Before sending, verify the current corresponding author email address directly from the Mendeley Data record or associated publication.

#### Draft 1 — Ripon Cotton (`10.17632/t9hgvk2h9p.1`)

```text
Subject: Licence clarification request for Cotton Leaf Disease dataset (DOI: 10.17632/t9hgvk2h9p.1)

Dear [Corresponding Author Name / Ripon et al.],

We are conducting an academic/research project on crop leaf disease detection ("Smart Crop Health") and are evaluating whether your Mendeley Data dataset:

  Title: [Verify exact title from dataset page]
  DOI / Version: 10.17632/t9hgvk2h9p.1 (Mendeley Data v1)
  URL: https://data.mendeley.com/datasets/t9hgvk2h9p/1

can be used under its stated terms.

On the Mendeley Data record page, the dataset is listed under CC BY 4.0. However, an associated article / mirror listing apparently containing the same images states CC BY-NC 4.0.

Could you please clarify in writing:
1. Which licence governs the image files in Mendeley Data version 1 (10.17632/t9hgvk2h9p.1): CC BY 4.0 or CC BY-NC 4.0?
2. Does the stated licence permit training machine learning models for non-commercial research use (with attribution)?
3. Does it permit potential future commercial or farmer-facing deployment of trained model weights (with attribution)?
4. Are there any updated versions, errata, or duplicate/conflicting label notices we should cite?

We have not uploaded or redistributed your dataset externally and will retain your written response with our project provenance records.

Thank you for your time and for sharing this resource.

Sincerely,
Shyam Ramani
Project Lead — Smart Crop Health
[Contact Email / Institution]
```

#### Draft 2 — Groundnut 1720 / Sasmal (`10.17632/x6x5jkk873.1` / check v2 `x6x5jkk873/2`)

```text
Subject: Licence clarification request for Groundnut Leaf Disease dataset (DOI: 10.17632/x6x5jkk873.1)

Dear [Corresponding Author Name / Sasmal et al.],

We are conducting an academic/research project on crop leaf disease detection ("Smart Crop Health") and are reviewing the licensing terms for your Mendeley Data groundnut leaf dataset:

  Title: [Verify exact title from dataset page]
  DOI / Version: 10.17632/x6x5jkk873.1 (Mendeley Data v1; we also note v2 at https://data.mendeley.com/datasets/x6x5jkk873/2)
  URL: https://data.mendeley.com/datasets/x6x5jkk873/1

On the Mendeley Data record page, the dataset is listed under CC BY 4.0. However, the associated article / university repository record (https://digibug.ugr.es/handle/10481/93961) states CC BY-NC-ND 4.0.

Could you please clarify in writing:
1. Which licence governs the image files in Mendeley Data version 1 (10.17632/x6x5jkk873.1) — and version 2 if different: CC BY 4.0 or CC BY-NC-ND 4.0?
2. Does the CC BY-NC-ND 4.0 notice apply solely to the published article text, or also to the underlying dataset images?
3. If the ND (NoDerivatives) restriction applies to the images, do you consider resizing/preprocessing photos or training machine learning model weights to be permitted uses for non-commercial research?
4. Does the licence permit potential future commercial or farmer-facing deployment of trained model weights (with attribution)?

We have not uploaded or redistributed your dataset externally and will retain your written response with our project provenance records.

Thank you for your time and for sharing this resource.

Sincerely,
Shyam Ramani
Project Lead — Smart Crop Health
[Contact Email / Institution]
```

### 3.3 Fallback X3 Plan Proposal (Excluding Both Ripon Cotton & Groundnut 1720)

> **Status:** Proposal only. The current X3 plan (`ml/experiments/v3_shared_x3/configs/plan.json`), `class_map.json`, `manifest_hashes.json`, and all locked CSV manifests remain **unchanged**.

If neither written author clearance nor a legal/university research-use waiver is obtained, a **new plan** (e.g., `v3_shared_x3_clean` / separate experiment directory so historical X3 records stay untouched) would exclude both `mendeley_cotton_ripon` and `groundnut_mendeley_1720`.

#### Remaining training & tuning sources (exact counts from [split_summary.json](../../ml/experiments/v3_shared_x3/data/split_summary.json)):

- **Cotton:** `mendeley_sar_cld_2024` only (`train`: 1,082; `val`: 476; `familiar_test`: 554)
- **Groundnut:** `groundnut_mendeley_10361` only (`train`: 1,855; `val`: 393; `familiar_test`: 441)
- **Total remaining `train` + `val`:** **3,806 photos** (`train`: 2,937; `val`: 869), down from 5,284 (**−1,478 photos / −28.0%**).

#### Exact class-level impact if Ripon & 1720 are removed:

| Class | Remaining `train` | Remaining `val` | Status Under Fallback |
|---|---:|---:|---|
| `cotton/alternaria_leaf_spot` | 0 *(was 87 Ripon)* | 0 *(was 12 Ripon)* | **LOST — removed from model** |
| `cotton/fusarium_wilt` | 0 *(was 174 Ripon)* | 0 *(was 37 Ripon)* | **LOST — removed from model** |
| `cotton/verticillium_wilt` | 0 *(was 115 Ripon)* | 0 *(was 20 Ripon)* | **LOST — removed from model** |
| `cotton/bacterial_blight` | 201 *(SAR-CLD)* | 0 *(was 17 Ripon)* | Survives (`train` only; **loses all `val` photos**) |
| `cotton/curl_virus` | 156 | 26 | Unchanged |
| `cotton/healthy` | 111 *(lost 11 Ripon)* | 118 *(lost 9 Ripon)* | Survives |
| `cotton/herbicide_growth_damage` | 280 | 0 | Unchanged (still no `val`) |
| `cotton/leaf_hopper_jassids` | 74 | 148 | Unchanged |
| `cotton/leaf_reddening` | 163 | 184 | Unchanged |
| `cotton/leaf_variegation` | 97 | 0 | Unchanged (still no `val`) |
| `groundnut/alternaria_leaf_spot` | 0 *(was 436 1720)* | 0 | **LOST — removed from model** |
| `groundnut/early_leaf_spot` | 530 | 117 | Unchanged |
| `groundnut/healthy` | 422 *(lost 332 1720)* | 151 | Survives |
| `groundnut/late_leaf_spot` | 484 | 97 | Unchanged |
| `groundnut/nutrition_deficiency` | 193 | 28 | Unchanged |
| `groundnut/rust` | 226 *(lost 120 1720)* | 0 | Survives (still no `val`) |

**Net class count:** **12 of 16 classes remain** (7 cotton, 5 groundnut). **4 classes are completely eliminated** (`cotton/alternaria_leaf_spot`, `cotton/fusarium_wilt`, `cotton/verticillium_wilt`, `groundnut/alternaria_leaf_spot`).

#### Which folds, manifests, and experiment configurations require regeneration:

1. **Class map (`class_map.json`):** Must be regenerated from 16 classes to **12 classes** (new output indices 0–11).
2. **Manifests & hashes (`train_val_manifest.csv`, `locked_test_manifest.csv`, `left_out_manifest.csv`, `split_summary.json`, `manifest_hashes.json`):**
   - Remove all Ripon and 1720 rows from `train_val_manifest.csv` and `familiar_test`.
   - Remove `groundnut_mendeley_1720 | rosette_virus` (95 photos) from `unknown_test` and `decision_first` (432 combined leaf spot photos) from `left_out_manifest.csv` if strictly excluding 1720 everywhere.
   - Re-evaluate `unseen_test`: `cotton/alternaria_leaf_spot` (18 photos in `6hm6pc3y43`) is no longer a trained class and would either shift to `unknown_test` or be dropped from the known-class unseen evaluation.
   - Recompute all SHA-256 hashes in a new `manifest_hashes.json`.
3. **Development folds (`D1`, `D2`):** **Cannot exist as currently defined.**
   - `D1` previously left out `(SAR-CLD, 1720)` and trained on `(Ripon, 10361)`. Excluding Ripon & 1720 leaves zero cotton training data in `D1`.
   - `D2` previously left out `(Ripon, 10361)` and trained on `(SAR-CLD, 1720)`. Excluding Ripon & 1720 leaves zero groundnut training data in `D2`.
   - **Consequence:** Cross-collection development folds **collapse completely** unless new clean CC BY 4.0 datasets are approved and ingested later, or development folds are replaced with **within-collection held-out camera-day/run splits** (SAR-CLD camera days; 10361 file-number runs). Note that within-collection splits cannot measure cross-collection generalization.
4. **Experiment configurations (all 21 runs):**
   - All **21 trainings** (`X3-A`, `X3-F` [2 seeds], `X3-B`, `X3-C`, `X3-D`, `X3-E` × `{D1, D2, full}`) reference the locked plan and folds.
   - **All 21 configurations would need regeneration** (new `plan.json` with a new plan ID, new output count = 12, updated `choice_rule` / `score` because the four `dev_test` classes lose their cross-collection folds, updated `preprocessing`/`recipe` bindings in `ml/cloud/x3.py`, and new registered dataset IDs).
5. **Evaluation gates & V1 comparison:**
   - Comparisons against V1 must be restricted strictly to the **12 remaining shared classes** on unseen collections (and for `unseen_test`, only **6 classes** remain evaluable across both crops: `cotton/bacterial_blight`, `cotton/curl_virus`, `cotton/healthy`, `groundnut/early_leaf_spot`, `groundnut/healthy`, `groundnut/late_leaf_spot`, `groundnut/rust` → 7 classes actually: 3 cotton + 4 groundnut).

### 3.4 ImageNet Pretrained-Weight Commercial-Use Question

- X3 initializes `efficientnet_b0` from **ImageNet pretrained weights** already cached locally (`init_weights: "imagenet, already on this computer"` in [plan.json](../../ml/experiments/v3_shared_x3/configs/plan.json)).
- **Status:** **Unresolved for commercial use** (separate from the Ripon/1720 dataset conflicts).
- **Legal/policy note:** ImageNet's Terms of Access restrict access/use to **non-commercial research and educational purposes**, and it remains legally debated/unconfirmed whether distributing or commercially serving models initialized from `torchvision` ImageNet-1k weights triggers those terms.
- **Required governance posture:**
  - Keep `commercial_use: "NOT_APPROVED"` for all X3 candidates initialized from ImageNet weights.
  - For **commercial or public farmer-facing deployment**, either obtain formal legal clearance covering ImageNet-initialized weights or plan a future clean-weight alternative (e.g., training from scratch or using weights with verified permissive commercial licences).

---

## 4. Task 2 — Evaluation Gate Decisions

### 4.1 Schema Note: Three Separate Gate Files

Before approving numbers, note there are two templates and one governance record in the repo:

- [ml/cloud/governance/x3.json](../../ml/cloud/governance/x3.json) — machine-readable X3 governance record containing V1 measured values, proposed research non-regression limits, and X3 plan targets.
- [ml/cloud/templates/gates.json](../../ml/cloud/templates/gates.json) — **active X3 gate template** checked by [ml/cloud/evaluate.py](../../ml/cloud/evaluate.py) (`NEEDED` has exactly these 9 metrics). Currently all `threshold` values are `null`, and `agreed_by` / `agreed_on` are `""`.
- [ml/pipeline/templates/gates.json](../../ml/pipeline/templates/gates.json) — **general Phase-8 pipeline template** (uses different metric keys like `test.macro_f1`, `extra.other_or_unknown_plants.accepted_share`, `cost.median_ms`; also all `null`).

> [!IMPORTANT]
> The X3 pipeline (`ml.cloud.evaluate.check_gates`) **refuses** candidate creation if any of the 9 metrics in `ml/cloud/templates/gates.json` lacks `threshold`, `agreed_by`, or `agreed_on`. None of these fields have been filled in or approved by this document.

### 4.2 Verified V1 Baseline Measurements

Sources checked:
- [ml/cloud/governance/x3.json](../../ml/cloud/governance/x3.json) (weaker-crop rule; predictions from `docs/ai-audit/model-improvement/metrics/predictions.csv`, 846 cotton + 456 groundnut unseen-collection photos; locked X3 tests **not** opened).
- [docs/ai-audit/model-improvement/metrics/summary.csv](../../docs/ai-audit/model-improvement/metrics/summary.csv) and [per_class.csv](../../docs/ai-audit/model-improvement/metrics/per_class.csv).

**V1 per-class recall on unseen collections (`per_class.csv`, V1 only):**
- Cotton — `CoSEV` (all 288 photos): `curl_virus` = **0.1554** (n=148), `healthy` = **0.5000** (n=140).
- Cotton — `6hm6pc3y43` (58 photos): `alternaria_leaf_spot` = **0.0000** (n=18; 0 found, 16 accepted wrong), `bacterial_blight` = **0.0000** (n=22; 0 found, 20 accepted wrong), `healthy` = **0.9444** (n=18).
- Cotton — `Zenodo 17011709` (500 photos): `healthy` = **0.9220** (n=500).
- Groundnut — `Kenya` (all 456 photos): `early_leaf_spot` = **0.2435** (n=115), `healthy` = **0.5091** (n=165), `late_leaf_spot` = **0.0227** (n=88), `rust` = **0.6364** (n=88).

> [!CAUTION]
> **Evidence Discrepancy Flagged (D6):**
> In `ml/cloud/governance/x3.json`, `unknown-diseases` (`summary.unknown_accepted`) lists `v1_measured: 0.8308` (*"Cotton 0.8308 (65 photos), groundnut 0.5086 (116)"*).
> However, in `docs/ai-audit/model-improvement/metrics/summary.csv`:
> - Line 31 — `V1` (EfficientNet-B0) cotton unknown disease: **53/65 = `0.8154`**
> - Line 35 — `ResNet18 (unused)` cotton unknown disease: **54/65 = `0.8308`**
> - Line 85 — `V1` groundnut unknown disease: **58/116 = `0.5000`**
> The Project Lead should confirm whether `x3.json` intended a different confidence/decision rule from `predictions.csv` (accepted ≥ 0.70) or accidentally pulled the ResNet18 value (`0.8308`), before locking `unknown-diseases` in `gates.json`.

### 4.3 Proposed Research Non-Regression Thresholds vs Farmer-Facing Targets

**Proposed values are strictly separated from approved values.** All `Approved Threshold`, `agreed_by`, and `agreed_on` columns are intentionally blank.

| Gate | `id` & Metric (`ml/cloud/templates/gates.json`) | Rule | V1 Measured (`x3.json`) | **Proposed** Research Non-Regression Limit | Farmer-Facing Target (`plan.json`) | Approved Threshold | `agreed_by` | `agreed_on` | Evidence & Insufficient-Evidence Flags |
|---|---|---|---:|---:|---:|---|---|---|---|
| **3** | `overall-against-v1`<br>`baselines.V1.unseen_macro_f1_difference` | `at_least` | n/a (paired diff) | **0.03** | *(none set)* | *(blank)* | *(blank)* | *(blank)* | Minimum difference the X3 plan treats as real improvement over V1 on identical unseen photos. **Flag:** Paired V1-vs-X3 comparison can only run on the **8 classes** with unseen photos. |
| **3** | `overall-new-collections`<br>`summary.unseen_macro_f1` | `at_least` | **0.2731**<br>*(cotton 0.2731, groundnut 0.3912)* | **0.2731** | **0.85** | *(blank)* | *(blank)* | *(blank)* | Non-regression against V1 weaker crop (cotton n=846, groundnut n=456). **Insufficient evidence for 0.85 target:** 8 of 16 classes have **0 unseen photos**; small n (18–22) gives wide CI (~63–95% at 85%). Marked `NOT_ESTABLISHED` in [02_DATASET_AND_SPLIT_AUDIT.md](../ai-audit/model-improvement/v3-shared/02_DATASET_AND_SPLIT_AUDIT.md). |
| **3** | `overall-wrong-names`<br>`baselines.V1.more_wrong_names_at_most` | `at_most` | n/a *(V1 raw wrong accepted: cotton 21.0%, groundnut 16.5%)* | **0.0** | *(none set)* | *(blank)* | *(blank)* | *(blank)* | Upper end of 95% cluster-bootstrapped CI must be ≤ 0 (no more wrong accepted names than V1). **Flag:** Depends on cluster independence; Ripon blocks are weak. |
| **4** | `class-against-v1`<br>`baselines.V1.lowest_class_recall_difference` | `at_least` | n/a (paired diff) | **0.0** | *(none set)* | *(blank)* | *(blank)* | *(blank)* | No evaluated class may drop below V1 recall on identical photos. **Flag:** Only evaluates classes with unseen photos (8 of 16). With n=18, 1 photo shifts recall by ~5.6 pp. |
| **4** | `class-weakest`<br>`summary.unseen_lowest_class_recall` | `at_least` | **0.0000**<br>*(0/18 alternaria, 0/22 blight)* | **NO PROPOSAL**<br>*(Project Lead must set a value)* | *(none set)* | *(blank)* | *(blank)* | *(blank)* | **Insufficient evidence / degenerate baseline:** V1 finds 0% of `alternaria_leaf_spot` (n=18) and `bacterial_blight` (n=22) on `6hm6pc3y43`, giving no useful floor. Pipeline requires a non-null number. Project Lead options: e.g. `0.0` (research-only unblock, accepting zero floor) vs a positive floor such as `0.20`–`0.50` (research minimum) vs farmer-facing floor (requires new field data first). |
| **6** | `calibration`<br>`summary.unseen_ece` | `at_most` | **0.2081**<br>*(cotton 0.1914, groundnut 0.2081)* | **0.2081** | *(none set)* | *(blank)* | *(blank)* | *(blank)* | Non-regression against weaker crop ECE on unseen collections. **Flag:** V1 ECE is already poor (~0.21; `summary.csv` CoSEV = 0.4717, `6hm6pc3y43` = 0.6277). No farmer-facing ECE target is set in `plan.json`. |
| **6** | `sure-names`<br>`summary.high_confidence_precision` | `at_least` | **0.7627**<br>*(421/552 accepted ≥ 0.90 right)* | **0.7627** | **0.95** | *(blank)* | *(blank)* | *(blank)* | Precision of names accepted with confidence ≥ 0.90. **Flag:** Measurable only on the 8 unseen-test classes; no expert-confirmed labels; publisher labels only. |
| **6** | `unknown-diseases`<br>`summary.unknown_accepted` | `at_most` | **0.8308** *(x3.json)*<br>*(see D6: `summary.csv` shows **0.8154** for V1 cotton, **0.5000** for groundnut)* | **0.8308**<br>*(pending D6 check)* | **0.05** | *(blank)* | *(blank)* | *(blank)* | Share of unknown diseases wrongly given a disease name. **Severe safety gap:** V1 accepts >81% of unknown cotton diseases. Even passing non-regression is unsafe for farmers. **Flag:** Only 5 unknown conditions tested; 95 of 340 unknown photos are `groundnut/rosette_virus` from 1720 (same source as training, must report separately). |
| **6** | `wrong-crop`<br>`summary.wrong_crop_accepted` | `at_most` | **0.5920**<br>*(asked as cotton 0.5920, groundnut 0.3782)* | **0.5920** | **0.02** | *(blank)* | *(blank)* | *(blank)* | Share of wrong-crop photos (cotton ↔ groundnut) accepted. **Flag:** V1 baseline came from similar but not identical photos; final X3 test evaluates both models on the same photos. Other-crop testing covers only tomato, chilli, wheat, and PlantDoc. |

### 4.4 Key Summary of Insufficient-Evidence Flags

1. **Unseen-collection coverage:** 8 of 16 classes have **0 unseen test photos**; 3 classes have **0 val AND 0 unseen photos** (`herbicide_growth_damage`, `groundnut/alternaria_leaf_spot`, `leaf_hopper_jassids` has val only).
2. **Sample size:** `cotton/alternaria_leaf_spot` (n=18) and `cotton/bacterial_blight` (n=22) swing by ~4.5–5.6 percentage points per single photo.
3. **Collection independence:** `6hm6pc3y43` and `Zenodo 17011709` share 1 identical file and 20 very similar pairs, so they count as **one** independent cotton source, not two.
4. **No expert labels:** All measurements use publisher labels. `TEAM_AGREED` from blind review does not replace agricultural expert verification.
5. **No Gujarat field data:** Zero photos from Gujarat farmer fields exist in the unseen test set.
6. **Freshness:** All four unseen collections were already evaluated on earlier models (V1/V2/X0–X2) before the X3 plan was written.

---

## 5. Task 3 — Two-Member Approval Workflow Analysis

### 5.1 Exact Current Implementation

Every enforcement rule inspected directly in the repository:

| Control | Enforced Role | Separation-of-Duties Check (`not_the_same_as`) | Exact Code Location |
|---|---|---|---|
| **Candidate starter (`started_by`)** | Free-text non-empty string in candidate JSON; no role lookup at creation | Recorded in `candidate.json` and propagated to `entry.json` | [ml/cloud/registry.py](../../ml/cloud/registry.py#L78-L104) |
| **Dataset submission (`submitted_by`)** | Free-text non-empty string passed to `register-x3` | Stored in dataset `record.json` | [ml/cloud/data.py](../../ml/cloud/data.py#L31-L61), [L74-L93](../../ml/cloud/data.py#L74-L93) |
| **Data review (`review-data`)** | `data_reviewer` | `not_the_same_as=record["submitted_by"]` | [ml/pipeline/validation.py](../../ml/pipeline/validation.py#L239-L245) |
| **Training permission (`permit`)** | `release_approver` | `not_the_same_as=c["started_by"]` | [ml/cloud/registry.py](../../ml/cloud/registry.py#L136-L151) |
| **Technical review (`decide` → `reviews`)** | `reviewer` (all 8 review domains in `REVIEWS`: `dataset_provenance`, `licence_status`, `data_leakage`, `evaluation`, `per_class_performance`, `calibration`, `error_analysis`, `model_compatibility`) | `not_the_same_as=started_by` | [ml/pipeline/approval.py](../../ml/pipeline/approval.py#L10-L19), [L64-L69](../../ml/pipeline/approval.py#L64-L69) |
| **Final candidate approval (`decide`)** | `release_approver` (also requires all 8 reviews `ACCEPTED`, all gates `PASS`, and `service_compatibility.compatible == True`) | `not_the_same_as=started_by` | [ml/pipeline/approval.py](../../ml/pipeline/approval.py#L51-L75), [ml/cloud/registry.py](../../ml/cloud/registry.py#L195-L206) |
| **Candidate rejection (`reject`)** | `release_approver` | None (`not_the_same_as` is not passed) | [ml/cloud/registry.py](../../ml/cloud/registry.py#L209-L213) |
| **Deployment / rollback recording** | `release_manager` (also verifies checkpoint SHA-256 is actually live in `ai-service/model_registry.json`) | None | [ml/cloud/registry.py](../../ml/cloud/registry.py#L216-L240) |

**Current `approvers.json` template roles ([approvers.json](../../ml/cloud/templates/approvers.json)):**
- `project-lead` (`name`: `""` — placeholder for **Shyam Ramani**): `["release_approver"]`
- `member-2` (`name`: `"ramit7707 (GitHub)"`): `["reviewer", "data_reviewer"]`
- **No one** holds `release_manager` (deployment is blocked).

> [!NOTE]
> `ml/pipeline/approval.py` explicitly notes: *"a local file cannot prove who is typing. Member 2's login system must do that before this is used by several people."* Also note `not_the_same_as` matches case-insensitively against both `person["id"]` and `person["name"]`.

### 5.2 Why Two People Deadlock on Final Approval Today

With only two people (**Shyam Ramani** = `release_approver`, **ramit7707** = `reviewer` + `data_reviewer`):

| Who sets `started_by` | `permit` by Project Lead (`release_approver`) | Technical Review by Member 2 (`reviewer`) | Final `decide` (`APPROVED`) by Project Lead (`release_approver`) |
|---|---|---|---|
| **Project Lead (Shyam Ramani)** | **REFUSED** (`same_person`) | Possible | **REFUSED** (`same_person`) |
| **Member 2 (ramit7707)** | Possible | **REFUSED** (`same_person`) | Possible |
| **A third person** | Possible | Possible | Possible |

### 5.3 Workflow Option A — Preserve Current Separation-of-Duties Policy

- **Rule changes required:** **None.** All code in `approval.py`, `validation.py`, and `registry.py` stays untouched.
- **Minimum additional role required:** **One third distinct person** (not named or invented here) who performs **candidate submission / starting** (`submitted_by` and `started_by`), leaving:
  - **Shyam Ramani** (`project-lead`): `release_approver` (permits training; grants final approval).
  - **ramit7707** (`member-2`): `reviewer` and `data_reviewer` (reviews data & all 8 technical/governance review items).
  - **Third person** *(to be named by Project Lead if Option A is chosen)*: operator/starter only (no entry required in `approvers.json` unless also granted `release_manager` later).
- **Deployment role:** `release_manager` remains unassigned while production is blocked; when production is ever unblocked, it should be assigned separately from `release_approver` if full separation is desired.
- **Pros:** Strongest audit integrity; zero code changes; zero self-review of any kind; satisfies every existing test.
- **Cons / Trade-offs:** **Blocked** until a real third person exists who is willing and able to act as operator/starter; adds coordination overhead for a two-member academic/research team.

### 5.4 Workflow Option B — Two-Member Research Workflow (Member 2 Starts, Project Lead Permits)

> **Status:** Proposal only. **No code or approval rules have been changed.**

- **How it operates for research training (no code change needed for Steps 1–7):**
  - `submitted_by` / `started_by`: **ramit7707** (`member-2`)
  - `data_reviewer`: **Shyam Ramani** *(requires adding `"data_reviewer"` to `project-lead` in `approvers.json`, OR keeping `submitted_by` = Shyam Ramani and `data_reviewer` = ramit7707)*
  - `permit` (`release_approver`): **Shyam Ramani** (`project-lead`) — allowed because `started_by != project-lead`.
- **How independent technical review & final approval would work (requires an explicit rule decision):**
  - Because `started_by` = `member-2`, the current `approval.py` blocks `member-2` from acting as `reviewer` during final `decide`.
  - Under Option B, for **research-only candidates** (`commercial_use == "NOT_APPROVED"`, `service_compatibility.compatible == False` / non-deployable), a **new, separately named role or review scope** would be required:
    1. **Member 2** submits/starts the candidate and executes the training run on the GTX 1650 (under Project Lead's written permit).
    2. **Shyam Ramani** independently reviews the data, evaluation, calibration, error analysis, and model artifacts — ensuring **neither person approves their own work**.
       - *Variant B1:* Grant `reviewer` + `data_reviewer` to `project-lead` **only for** a `RESEARCH_APPROVED` state (never production `APPROVED`), while explicitly prohibiting the same person from being `started_by` and `release_approver`.
       - *Variant B2:* Keep `decide` / `APPROVED` **closed** for the two-member team and stop X3 strictly at `CANDIDATE_READY` (research evaluation complete, **no final `APPROVED` state recorded** until a third reviewer joins).
- **Conflicts & Trade-offs:**
  - **Conflict 1 (Variant B1):** A single person (**Shyam Ramani**) would hold `data_reviewer` + `reviewer` + `release_approver`, reducing three-person separation of duties to **two-person separation** (operator vs reviewer/approver).
  - **Conflict 2 (Code & tests):** Variant B1 requires editing `ml/pipeline/approval.py` and/or `ml/cloud/registry.py` and adding a dedicated research-only state or explicit dual-hat flag — whereas Variant B2 preserves all existing code unchanged.
  - **Conflict 3 (Local file trust):** Because `approvers.json` is not backed by login authentication, either option relies on team honesty and git/record hygiene.
  - **Key safeguard:** Regardless of Option B variant, `production` deployment stays **hard-blocked** by `service_compatibility` and unassigned `release_manager`.

---

## 6. Task 4 — Production Compatibility Plan (Future Integration Only)

> **Status:** Architecture plan only. **No changes were made** to `ai-service/`, backend, frontend, or `ml/inference/`. All backend/service changes require **Member 2 (`ramit7707`) explicit approval**.

### 6.1 Current Blockers in Production Code

Verified directly in [model_manager.py](../../ai-service/app/services/model_manager.py), [model_registry.json](../../ai-service/model_registry.json), [predictor.py](../../ml/inference/predictor.py), and [ml/cloud/registry.py](../../ml/cloud/registry.py#L165-L174):

| # | Area | Current Production Behavior (V1) | X3 Requirement / Conflict |
|---|---|---|---|
| 1 | **Model topology** | `ModelManager` loads **two separate models**, one per crop (`cotton_efficientnet_b0`, `groundnut_efficientnet_b0`). | X3 is **one shared EfficientNet-B0** with **16 outputs** (10 cotton + 6 groundnut). |
| 2 | **Preprocessing** | `CropDiseasePredictor` uses `preprocessing: null` (direct `Resize((224,224))`) or optional `CenterCrop(224)`. | X3 uses **`x3_pre_1`**: EXIF transpose → RGB → short side 256 bilinear → JPEG q92 round-trip → squash 224×224 bilinear → `/255` → ImageNet norm → NCHW float32. |
| 3 | **Class mapping** | Groundnut has **8 classes** (includes `leaf_spot_combined` and `rosette_virus`). | X3 groundnut has **6 classes** (`leaf_spot_combined` excluded for overlap; `rosette_virus` excluded as disputed label). |
| 4 | **Unknown disease rejection** | Temperature scaling + single confidence threshold (`0.70`); V1 accepts **>81%** of unknown cotton diseases. | No proven open-set / unknown-disease rejection mechanism meets the ≤ 0.05 target. |
| 5 | **Wrong-crop rejection** | None in single-crop classifier; V1 accepts **59.2%** of groundnut leaves asked as cotton. | No proven wrong-crop rejection mechanism meets the ≤ 0.02 target. |
| 6 | **Service registry guard** | `service_compatibility()` in `ml/cloud/registry.py` returns `compatible: False` for X3. | Blocks `APPROVED` state until service compatibility is genuinely implemented and verified. |

### 6.2 Planned Future Integration Architecture

1. **Shared X3 Model Loading (backward-compatible adapter)**
   - Extend `ai-service/model_registry.json` (in a future reviewed change) with an explicit `schema_version` / `model_type: "shared_multi_crop"` entry referencing a single checkpoint + SHA-256 checksum, **keeping V1 single-crop entries intact** as rollback targets.
   - Add a `SharedCropDiseasePredictor` (or adapter implementing the same `predict(image, crop)` interface as `CropDiseasePredictor`) loaded once by `ModelManager` under the existing `_load_lock`, refusing any checkpoint whose SHA-256, `classes`, or `preparation` metadata fails verification.
   - Verify `prepared["id"] == "x3_pre_1"` and `prepared["fingerprint"] == x3.fingerprint()` at startup (matching [ml/cloud/evaluate.py](../../ml/cloud/evaluate.py#L46-L56)) to detect Pillow/NumPy version drift.

2. **Crop-Aware Class Mapping & Output Slicing**
   - Follow the `Joint` output-slicing contract already defined in [ml/cloud/evaluate.py](../../ml/cloud/evaluate.py#L33-L43): cotton outputs occupy indices `0..9`, groundnut outputs occupy `10..15`.
   - Slice logits strictly by the user/system-selected crop **before** temperature scaling and softmax (or apply calibrated joint-softmax scoring if evaluated as such — must match evaluation exactly).
   - **API/UI contract decision required with Member 2:** Document explicitly that `groundnut/leaf_spot_combined` and `groundnut/rosette_virus` are **not** predicted by X3; downstream advisory/knowledge mappings must handle the 6-class groundnut list cleanly without silent remapping.

3. **X3 Preprocessing Parity (`x3_pre_1`)**
   - Import and call a **single shared preprocessing function** (`ml.cloud.x3.for_model` or a extracted lightweight dependency shared between `ml/cloud/` and `ai-service/`) rather than re-implementing transforms in `ai-service/`.
   - Pin `Pillow` and `NumPy` versions across training and serving environments; store `x3_pre_1` fingerprint in the model registry entry and verify at service startup.

4. **Unknown Disease Rejection**
   - Do **not** rely on raw softmax confidence alone.
   - Before production use, integrate and validate a dedicated rejection policy (calibrated temperature + tuned energy/confidence thresholds fitted strictly on `val`, and/or a separate validated novelty detector) targeting `unknown_accepted ≤ 0.05`.
   - Surface uncertain/unknown predictions through the existing safety status path (review/unknown, never a confident disease name or treatment recommendation).

5. **Wrong-Crop Rejection**
   - Integrate an independent crop-identity / OOD gate ahead of or alongside disease classification (note existing shadow work in `ai-service/app/services/crop_identity_shadow.py`), **or** evaluate joint-logit crop-share margins strictly on `val` against the `wrong_crop_accepted ≤ 0.02` target.
   - Refuse or flag mismatch (`selected_crop != predicted_crop`) without emitting a disease label.

6. **Required Compatibility Tests (Before `service_compatibility` Can Ever Return `True`)**
   - **Registry integrity test:** Tampered checkpoint SHA-256, mismatched class order, or wrong `x3_pre_1` fingerprint refuses to load.
   - **Preprocessing parity test:** Byte-for-byte / exact `np.array_equal` match between `x3.for_training(..., "none")` and the service loader across EXIF-rotated JPEG, PNG, and WebP fixtures.
   - **Logit & probability parity test:** Serving adapter output matches `ml.cloud.evaluate.Joint` within floating-point tolerance (`1e-5`) on golden test images.
   - **Crop-slicing isolation test:** Cotton requests never return groundnut labels and vice versa.
   - **API contract regression test:** Existing backend contract tests pass with the 6-class groundnut list and explicit rejection statuses (`unknown_disease`, `wrong_crop`, `low_confidence`).
   - **Rollback test:** Switching `model_registry.json` back to frozen V1 entries restores exact V1 behavior without downtime.

---

## 7. Exact Remaining Blockers

X3 training and production remain **closed** until these exact blockers are resolved:

| # | Blocker | Blocks Training? | Blocks Evaluation / Approval? | Blocks Production? |
|---|---|---:|---:|---:|
| 1 | **Licence conflicts unresolved** — Ripon Cotton (`CC BY 4.0` vs `CC BY-NC 4.0`) and Groundnut 1720 (`CC BY 4.0` vs `CC BY-NC-ND 4.0`) | **YES** | **YES** | **YES** |
| 2 | **ImageNet pretrained-weight commercial-use status** unresolved | No *(research only)* | Partial (`commercial_use: NOT_APPROVED`) | **YES** |
| 3 | **Approvers not finalized** — `project-lead` name empty in `approvers.json` | **YES** | **YES** | **YES** |
| 4 | **Two-member workflow decision pending** (Option A vs Option B) | Conditional | **YES** *(blocks `APPROVED`)* | **YES** |
| 5 | **Evaluation gates not agreed** — all 9 `threshold`, `agreed_by`, `agreed_on` fields empty; `class-weakest` has no proposal; `unknown-diseases` V1 discrepancy (D6) open | **YES** | **YES** | **YES** |
| 6 | **X3 plan locked** — `status` in `ml/experiments/v3_shared_x3/configs/plan.json` is `CONDITIONALLY_APPROVED_RESEARCH_ONLY` | **YES** | **YES** | **YES** |
| 7 | **Real-storage preflight checks not yet re-run** on `D:\SmartCropHealth_MLOps` (prior checks used throwaway storage) | **YES** | **YES** | **YES** |
| 8 | **Blind two-member photo review (96 photos)** not yet completed (`TEAM_AGREED` / `UNRESOLVED`) | No | **YES** *(before opening locked tests)* | **YES** |
| 9 | **Inference service incompatibility** (shared model, `x3_pre_1`, 6-class groundnut) & `release_manager` unassigned | No | **YES** *(blocks `APPROVED`)* | **YES** |
| 10 | **No proven unknown-disease or wrong-crop rejection**, insufficient unseen-class data (8/16 missing), **no Gujarat field photos**, and **no external agricultural expert verification** | No | No *(for research report)* | **YES** |

---

*Prepared without modifying any dataset, model, lock file, plan, approval rule, backend/frontend/inference service, or `D:` project copy. No training, downloads, uploads, emails, cloud provisioning, or Git mutations were performed.*

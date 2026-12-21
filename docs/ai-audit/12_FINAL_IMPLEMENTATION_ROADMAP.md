# 12 — Final Implementation Roadmap (Two-Member Student Team)

> Designed for a **practical, low-budget, two-member team** using free/open-source tools, existing hardware, and incremental value delivery.

## Overview

```mermaid
flowchart LR
    P1["Phase 1: Verify Baseline"] --> P2["Phase 2: Data & Quality"]
    P2 --> P3["Phase 3: Stronger Baselines"]
    P3 --> P4["Phase 4: Reliability & OOD"]
    P4 --> P5["Phase 5: Expand Crops"]
    P5 --> P6["Phase 6: Knowledge Base"]
    P6 --> P7["Phase 7: MLOps & Deploy"]
    P7 --> P8["Phase 8: Field Pilot"]
```

---

### Phase 1: Understand & Verify Existing Models
- **Objective:** Establish a verified, runnable baseline end-to-end (frontend + backend + PostgreSQL + FastAPI).
- **Tasks:** Restore `npm ci` in `backend/` and `frontend/`; copy `backend/.env.example` → `backend/.env`; run all backend/frontend tests and live Cotton & Groundnut requests; pin `ml/requirements.txt`; inspect high-confidence errors visually with Grad-CAM.
- **Required Datasets:** Existing processed Cotton & Groundnut sets (`ml/datasets/processed/`).
- **Tools:** PyTorch, `pytorch-grad-cam`, Vitest, Node.js, FastAPI, PostgreSQL.
- **Deliverables:** Green test suite, verified live E2E screenshots, Grad-CAM sanity report, pinned `ml/requirements.txt`.
- **Evaluation Criteria:** All unit/integration tests pass; live inference returns real FastAPI JSON saved to PostgreSQL.
- **Dependencies:** None.
- **Difficulty:** Low | **Risks:** Missing local PostgreSQL or GPU drivers.

### Phase 2: Dataset Collection & Quality Validation
- **Objective:** Eliminate upstream noise and build an **independent external field test set**.
- **Tasks:** Collect 100–200 independent smartphone field photos each for Cotton and Groundnut (with consent); clean `wheat_mendeley_nitrogen_leaf_rust` (1 leak) and `chilli_mendeley` (originals only); audit `rosette_virus` & `leaf_reddening` labels with Cleanlab / manual review; remove redundant `chilli_preexisting_loose`.
- **Required Datasets:** Independent collected field photos + local CC BY 4.0 Wheat/Chilli/Cotton/Groundnut datasets.
- **Tools:** `cleanlab`, Pillow, `imagehash` / SHA-256 scripts, DVC.
- **Deliverables:** Frozen external `field_test/` sets (never used in training), cleaned Wheat & Chilli `metadata.csv`, DVC-tracked manifests.
- **Evaluation Criteria:** Zero exact/near-dup leaks across splits; every class verified for label accuracy.
- **Dependencies:** Phase 1.
- **Difficulty:** Medium | **Risks:** Hard to obtain verified labels without an agronomist partner.

### Phase 3: Baseline Model Training & Evaluation (Improved Recipe)
- **Objective:** Reduce overfitting and improve real-world generalization of Cotton & Groundnut models.
- **Tasks:** Add online augmentations (`RandomResizedCrop`, `ColorJitter`, `RandAugment`, random blur/JPEG noise); replace direct squash resize with aspect-preserving crop/resize; add label smoothing (`0.05–0.1`), AMP, multi-seed logging, and MLflow tracking; re-fit temperature scaling on `val/`.
- **Required Datasets:** Cleaned Cotton & Groundnut + frozen external `field_test/`.
- **Tools:** PyTorch, `torchvision`, `timm`, MLflow.
- **Deliverables:** `v1.1.0` checkpoints logged in MLflow with reproducible configs and external field accuracy benchmark.
- **Evaluation Criteria:** Equal or better internal Macro F1 **plus** measurable gain in external `field_test/` Macro F1 and lower ECE.
- **Dependencies:** Phase 2.
- **Difficulty:** Medium | **Risks:** Over-aggressive augmentation distorting tiny early-stage disease lesions.

### Phase 4: Improve Generalization & Real-World Reliability
- **Objective:** Stop hallucinated diagnoses on unsupported crops, non-leaf images, blurry photos, and unknown diseases.
- **Tasks:** Implement FastAPI **Image Quality Gate** (blur/brightness/min-size); train lightweight **Crop/Leaf Gate** (`MobileNetV3-Small` or `EfficientNet-B0`) covering supported crops + `non_leaf_other`; add energy/Mahalanobis **OOD detector**; update frontend UI to show clear `"Retake photo"` and `"Unsupported crop"` states.
- **Required Datasets:** Supported crop training sets + ImageNet/COCO non-leaf negatives + synthetic blur samples.
- **Tools:** OpenCV (Laplacian variance), PyTorch, scikit-learn.
- **Deliverables:** 3-stage guardrail pipeline in `ai-service/` + OOD evaluation report (AUROC, FPR@95%TPR).
- **Evaluation Criteria:** Rejects >90% of non-leaf/unsupported-crop/severely blurred images without rejecting valid clear leaves.
- **Dependencies:** Phase 3.
- **Difficulty:** Medium–High | **Risks:** False rejections of noisy but valid farmer photos (tune thresholds empirically).

### Phase 5: Add New Crops & Disease Classes
- **Objective:** Expand systematically beyond Cotton and Groundnut.
- **Tasks:**
  - **Wave 1 (data already on disk):** Wheat (`wheat_mendeley_*`) & Chilli (`chilli_mendeley` originals).
  - **Wave 2 (public CC BY 4.0 field sets):** Rice (Paddy Doctor), Mango (MangoLeafBD), Banana (BananaLSD), Sugarcane.
  - **Wave 3 (multi-task consolidation):** Prototype a shared `ConvNeXt-Tiny` / `EfficientNetV2-S` backbone with per-crop disease heads once ≥ 6 crops are ready.
- **Required Datasets:** See `06_GLOBAL_DATASET_RESEARCH.md`.
- **Tools:** PyTorch, `timm`, MLflow, DVC.
- **Deliverables:** Versioned models + updated Crop Gate + backend crop allowlist driven by FastAPI `GET /models`.
- **Evaluation Criteria:** Macro F1 ≥ 0.85 on clean held-out field data per crop before enabling in UI.
- **Dependencies:** Phase 4.
- **Difficulty:** High | **Risks:** Inconsistent disease taxonomies and class imbalance across datasets.

### Phase 6: Agricultural Recommendation Improvements
- **Objective:** Replace hardcoded generic strings with a credible, disease-specific, source-cited knowledge base.
- **Tasks:** Add `disease_knowledge_base` Prisma model; seed **non-chemical cultural practices and monitoring steps** keyed by `(crop, disease_class)` citing ICAR/ICRISAT/university bulletins; decouple `severity` from `confidence`; default `isVerified` to `false` until reviewed by an agronomist. **Do not invent pesticide doses.**
- **Required Datasets:** Verified extension bulletins (ICAR, ICRISAT, university guides).
- **Tools:** Prisma, PostgreSQL, backend API.
- **Deliverables:** Seeded DB table, admin review endpoint, updated frontend recommendation cards showing source links.
- **Evaluation Criteria:** 100% of active disease classes map to biologically accurate, source-cited guidance (fungal vs bacterial vs viral vs pest vs abiotic).
- **Dependencies:** Phase 1 (can run in parallel with Phases 2–5).
- **Difficulty:** Low–Medium | **Risks:** Agronomist review bottleneck.

### Phase 7: MLOps & Production Deployment
- **Objective:** Make training, deployment, rollback, and monitoring repeatable and safe.
- **Tasks:** Export served models to **ONNX Runtime** (remove `weights_only=False`); add model manifest JSON with dataset hash + git commit; add `docker-compose.yml` running `frontend`, `backend`, `postgres`, `ai-service`; add `/ready` health check and `x-request-id` forwarding; add SQL/dashboard monitoring for `low_confidence` rate, latency, and class drift.
- **Required Datasets:** None.
- **Tools:** Docker, ONNX Runtime, MLflow, DVC, GitHub Actions CI.
- **Deliverables:** One-command containerized deployment, automated CI checks, rollback runbook.
- **Evaluation Criteria:** Reproducible cold start with `docker compose up`; model rollback tested in < 2 minutes.
- **Dependencies:** Phases 3–4.
- **Difficulty:** Medium | **Risks:** Cloud hosting costs (mitigate with free/low-cost CPU tiers + ONNX).

### Phase 8: Real-World Farmer Testing & Feedback Loop
- **Objective:** Close the loop with real farmers to continuously improve accuracy.
- **Tasks:** Add `prediction_feedback` table & simple UI (`"Was this helpful? Correct label if known"`); pilot with 10–30 local farmers/agronomy students; collect misclassified field images (with explicit consent); run quarterly review + retraining cycle using verified feedback samples.
- **Required Datasets:** Opt-in, anonymized farmer feedback photos.
- **Tools:** PostgreSQL, existing React app, MLflow, DVC.
- **Deliverables:** Pilot evaluation report (real-world accuracy, top failure modes), `v2.0` retraining dataset.
- **Evaluation Criteria:** Real-world precision/recall measured directly from field feedback; documented privacy/consent flow.
- **Dependencies:** Phases 4, 6, 7.
- **Difficulty:** Medium | **Risks:** Low user participation or incorrect self-reported labels (require expert validation before adding to train set).

# 11 — Comprehensive Gap Analysis

| Area | Current State | Target Production State | Severity |
| --- | --- | --- | :---: |
| **Unseen Field Validation** | 0 independent Cotton/Groundnut field photos outside Mendeley datasets. | Curated independent external test set (≥ 100–200 field photos/crop from multiple regions & smartphones). | **CRITICAL** |
| **OOD / Unknown / Non-Leaf Rejection** | Closed-set softmax forces a label on any image. | 3-stage guardrail: Quality Gate → Crop/Leaf Gate → OOD Score + Abstention. | **CRITICAL** |
| **Agricultural Recommendations** | Hardcoded generic strings marked `isVerified: true`. | Disease-specific, source-cited DB knowledge base reviewed by agronomist; `isVerified` defaults to `false`. | **CRITICAL** |
| **Severity Estimation** | Derived from confidence (`>= 0.90` → `HIGH`), which is clinically invalid. | Decouple confidence from severity; mark severity `NOT_ASSESSED` or add lesion-area / user-input severity. | **HIGH** |
| **Training Regularization** | Static 1× offline augmentation only; Groundnut shows `train_loss=0.006` vs `val_loss=0.166`. | Online `RandomResizedCrop`, `ColorJitter`, `RandAugment`, label smoothing, MixUp/CutMix, AMP. | **HIGH** |
| **Aspect Ratio Preprocessing** | Direct `Resize((224, 224))` distorts non-square phone photos. | `Resize(256)` → `CenterCrop(224)` or aspect-preserving pad/letterbox. | **MEDIUM** |
| **Upstream Label Noise** | 254 exact duplicates removed, including cross-class conflicts (`Healthy` == `Curl Virus`). Non-duplicate noise unchecked. | Manual audit of high-loss training samples (Confident Learning / Cleanlab) + agronomist review. | **HIGH** |
| **Class Balance / Rare Classes** | Groundnut `rosette_virus` has only `95` originals (`15` test). Cotton `leaf_variegation` has `116`. | Collect additional verified samples or use multi-crop shared backbone + oversampling. | **MEDIUM** |
| **Crop Coverage** | Only Cotton & Groundnut served (2 of 15 target crops). | Phased expansion: Tier 1 (Wheat, Chilli) → Tier 2 (Rice, Mango, Banana, Sugarcane) → Tier 3/4. | **MEDIUM** |
| **Model Security & Versioning** | `torch.load(..., weights_only=False)`; version hardcoded as `"1.0.0"`. | ONNX / `safetensors` export + manifest containing SHA-256, dataset version, git commit, metrics. | **MEDIUM** |
| **Feedback Loop & Monitoring** | No farmer/agronomist correction UI, no drift monitoring. | `prediction_feedback` table + weekly drift/low-confidence dashboard query. | **MEDIUM** |
| **Environment / Dependency Hygiene** | `backend/node_modules` & `frontend/node_modules` incomplete in workspace; no `backend/.env`. | Lockfile-clean `npm ci` + `ml/requirements.txt` + `docker-compose.yml` running all 4 services. | **HIGH** |

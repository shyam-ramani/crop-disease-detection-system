# Model Card — Tomato Leaf Disease Classifier (Isolated Research Candidate)

- **Model Name:** `tomato_leaf_disease` *(isolated from Cotton & Groundnut production models)*
- **Version:** `0.1.0-research` *(NOT trained yet — blocked on free RAM `< 1.2 GB`)*
- **Intended Use:** Research evaluation of 8-class tomato leaf disease classification from RGB leaf photographs. **Not approved for production deployment or farmer-facing treatment decisions.**
- **Supported Classes (8, from PlantDoc CC BY 4.0):**
  1. `bacterial_spot`
  2. `early_blight`
  3. `healthy`
  4. `late_blight`
  5. `leaf_mold`
  6. `mosaic_virus`
  7. `septoria_leaf_spot`
  8. `yellow_leaf_curl_virus`
- **Candidate Architectures (all weights cached locally):** `efficientnet_b0`, `resnet18`, `mobilenet_v3_small`.
- **Preprocessing:** EXIF-transpose → RGB → `Resize(256)` → `CenterCrop(224)` → `ToTensor` → ImageNet normalize (`mean=[0.485,0.456,0.406]`, `std=[0.229,0.224,0.225]`).
- **Output Contract (compatible with existing prediction interface, kept isolated):**
  ```json
  {
    "crop": "tomato",
    "predicted_class": "early_blight",
    "confidence": 0.84,
    "status": "confident | uncertain_needs_expert_review",
    "temperature": 1.0,
    "model_version": "0.1.0-research",
    "top_3": []
  }
  ```
- **Training Status:** **NOT STARTED** — stopped safely due to low free RAM (`0.32–0.35 GB` free / `5.86 GB` total; launch gate requires `≥ 1.20 GB`).

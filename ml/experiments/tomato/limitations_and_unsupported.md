# Tomato Model — Limitations & Unsupported Diseases

1. **Unsupported / Research-Needed Diseases (NOT in the 8-class PlantDoc baseline):**
   - *Fungal:* Target Spot, Powdery Mildew, Gray Mold, Anthracnose, Fusarium Wilt, Damping Off.
   - *Bacterial:* Bacterial Speck, Bacterial Wilt, Bacterial Canker.
   - *Viral:* Tomato Spotted Wilt Virus (TSWV).
   - *Pest:* Spider Mites (only `2` local PlantDoc images), Leaf Miner (`65` local images in `mendeley_tomato_khan` on plain-paper backgrounds — kept separate for research-only), Whitefly damage.
2. **Dataset & Label Limitations:**
   - All labels are **unverified publisher labels** (`PUBLISHER_UNVERIFIED`); no external agricultural expert has confirmed them.
   - Zero verified Gujarat tomato field photos exist in the local dataset.
   - `mendeley_tomato_real_world` (`10.17632/rnbsw72zb5.1`) is **binary only (`Healthy`/`Diseased`)** and cannot validate per-disease accuracy.
   - `PlantDoc` is small (~720 usable images across 8 classes), so per-class test support (`6–11` images/class) produces wide statistical uncertainty.
3. **Reliability & Safety Requirements:**
   - Closed-set softmax will force unknown diseases, non-tomato leaves, blurry photos, and multi-disease leaves into one of the 8 known classes unless gated by calibrated confidence + OOD/crop rejection (`uncertain / needs_expert_review`).
   - Disease prediction must remain strictly separated from treatment recommendations.

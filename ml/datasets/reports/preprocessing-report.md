# Preprocessing Report — Cotton & Groundnut

- **Target Resolution:** `224x224` RGB (`Image.Resampling.LANCZOS`, JPEG quality=95)
- **Normalization:** Stored as `[0, 255]` RGB uint8; apply standard `[0, 1]` + ImageNet mean/std normalization in PyTorch DataLoader.
- **Training-Only Augmentation:** 1x moderate symptom-preserving copy (`_aug1.jpg`) per `train/` image (random horizontal flip p=0.5, ±12° rotation, ±8% brightness/contrast). `val/` and `test/` contain **0** augmented images.

## Cotton
- Raw inspected: `3510` | Exact dups excluded: `229` | Deduplicated originals: `3281` | Total processed (with train aug): `5577`

## Groundnut
- Raw inspected: `4778` | Exact dups excluded: `25` | Deduplicated originals: `4753` | Total processed (with train aug): `8081`


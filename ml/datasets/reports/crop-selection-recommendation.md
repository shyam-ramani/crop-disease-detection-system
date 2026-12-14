# Crop Selection Recommendation for Initial AI Training

## Recommended Top Two Crops: **1. Cotton** and **2. Groundnut**

### 1. Cotton (`mendeley_sar_cld_2024/Original_Dataset` + `mendeley_cotton_ripon/Cotton_Original_Dataset`)
- **Usable Original Images:** `3,510` clean, un-augmented original images (`2,137` at `800x800` JPG + `1,373` at `700x700` PNG), `0` corrupted, `0` quality flags.
- **Disease & Stress Diversity:** Covers bacterial (`Bacterial Blight`), viral (`Curl Virus`), fungal (`Alternaria Leaf Spot`, `Fusarium Wilt`, `Verticillium Wilt`), pest (`Leaf Hopper Jassids`), abiotic stress (`Herbicide Growth Damage`), and `Healthy Leaf`.
- **Leakage & License Safety:** Original images are cleanly separated from augmented folders (`7,000` and `4,963`), and both datasets have verified **CC BY 4.0** licenses.

### 2. Groundnut (`groundnut_mendeley_1720` + `groundnut_mendeley_10361/Raw_Data`)
- **Usable Original Images:** `4,778` clean original field images (`1,720` at `4624x3472` from West Bengal + `3,058` at `1200x800`), `0` corrupted, `0` cross-split leaks.
- **Disease & Stress Diversity:** Covers `Early/Late Leaf Spot`, `Alternaria Leaf Spot`, `Rust`, `Rosette` virus, `Nutrition Deficiency` (abiotic stress), and `Healthy`.
- **Leakage & License Safety:** `Groundnut_Leaf_dataset` (`10,360` augmented) is cleanly isolated from `Raw_Data`, and both datasets have verified **CC BY 4.0** licenses.

### Why Wheat, Chilli, and Tomato Are Secondary / Later Stages
- **Wheat (`1,866` images):** Very clean and strong **3rd crop** (ready immediately after removing 1 exact `test`/`val` leak in `WheatLeafRust`), but smaller sample count than Cotton and Groundnut.
- **Chilli:** Requires excluding `chilli_preexisting_loose`, `cropped_resized/augment`, and resolving `chilli_kaggle` train/test leakage & license ambiguity.
- **Tomato:** Requires either cropping YOLO bounding boxes from `mendeley_tomato_real_world` or sourcing a clean multi-class Tomato field dataset.

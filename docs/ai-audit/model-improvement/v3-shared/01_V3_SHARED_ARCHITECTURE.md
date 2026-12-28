# V3 shared disease model (X3): architecture

For: the Project Lead and Member 2. Date: 27 December 2026.

**Status: proposal. Nothing is trained. V1 stays the only model that answers farmers.**

> 1. One EfficientNet-B0 for cotton and groundnut, with one output layer of 16 classes.
> 2. Every class carries its crop, for example `cotton/healthy` and `groundnut/healthy`.
> 3. Three label problems are kept out of training until you decide.
> 4. V3 has no proven way to reject wrong crops or unknown diseases. That stays separate work.

## The model

| Part | Choice | Why |
|---|---|---|
| Feature extractor | EfficientNet-B0, one for both crops | Fits the GTX 1650. Trained before in 7 to 9 minutes with about 0.8 GB of graphics memory |
| Start weights | ImageNet, already on this computer | No download |
| Output layer | One layer, 16 outputs, one probability distribution | Asked for in the plan |
| Larger network | Not proposed | ResNet18 failed on new collections in the same way, so size is not the shown problem |
| Name | `v3_shared_x3` | Cannot be confused with X0, X1, X2, V1 or V2 |

## The classes

The full map, with the class names of each publisher, is in [class_map.json](../../../../ml/experiments/v3_shared_x3/data/class_map.json).

| Output | Class | Kind | Training photos | Collections in training |
|---|---|---|---|---|
| 0 | cotton/alternaria_leaf_spot | disease or damage | 87 | 1 |
| 1 | cotton/bacterial_blight | disease or damage | 309 | 2 |
| 2 | cotton/curl_virus | disease or damage | 156 | 1 |
| 3 | cotton/fusarium_wilt | disease or damage | 174 | 1 |
| 4 | cotton/healthy | healthy | 122 | 2 |
| 5 | cotton/herbicide_growth_damage | disease or damage | 280 | 1 |
| 6 | cotton/leaf_hopper_jassids | disease or damage | 74 | 1 |
| 7 | cotton/leaf_reddening | disease or damage | 163 | 1 |
| 8 | cotton/leaf_variegation | disease or damage | 97 | 1 |
| 9 | cotton/verticillium_wilt | disease or damage | 115 | 1 |
| 10 | groundnut/alternaria_leaf_spot | disease or damage | 436 | 1 |
| 11 | groundnut/early_leaf_spot | disease or damage | 530 | 1 |
| 12 | groundnut/healthy | healthy | 754 | 2 |
| 13 | groundnut/late_leaf_spot | disease or damage | 484 | 1 |
| 14 | groundnut/nutrition_deficiency | disease or damage | 193 | 1 |
| 15 | groundnut/rust | disease or damage | 346 | 2 |

Every identifier occurs once. A test checks this.

**Twelve of the 16 classes come from one collection only.** For these, the model can learn the camera or the table instead of the disease. No setting in this plan can remove that risk.

## Labels kept out of training

| Label | Problem | Proposal |
|---|---|---|
| Groundnut leaf spot, combined (432 photos) | It means early or late leaf spot. A photo could have two right answers | Leave out of X3 |
| Groundnut rosette virus | The label is disputed | Leave out. Use only as an unknown disease |
| The same photo with two labels (68 photos) | At least one label is wrong | Leave out until the review is finished |

## The picture steps

Training, evaluation and any later service must use one function.

1. Turn the photo upright by its EXIF orientation.
2. Convert to RGB.
3. Shorter side to 256 pixels, bilinear.
4. Save as JPEG quality 92 and read it back.
5. Squash to 224 x 224, bilinear. The aspect ratio is not kept.
6. Divide by 255. Then use the ImageNet mean and spread.
7. Channels first, 32-bit numbers.

Before the first evaluation, a test must show that training and inference give equal numbers for the same photo. This test does not exist yet, because it needs the X3 training code. The settings are stored in each checkpoint.

## What stays separate

- V2 stays in shadow mode. It cannot block or change V1.
- Crop identity is measured on its own. A crop share from the X3 output layer is not a crop check.
- Unknown disease rejection is measured on its own. The 16 outputs contain no "unknown" class.
- An output for leaves of other crops is possible later. It needs its own approval, because it changes the data and the output layer together.

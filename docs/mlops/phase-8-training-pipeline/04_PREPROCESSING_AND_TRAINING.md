# Phase 8 — Photo preparation and training

For: the AI team. Date: 26 December 2026.

**Key point: training writes only into the folder of its own run. It cannot reach the V1 or V2 files. No disease model was trained in this
phase.**

## Photo preparation

Order: open, turn by camera data, RGB, resize, normalise. The settings are saved with each run and each model.

| Method | Used by | Settings |
| --- | --- | --- |
| `squash` | V1 | 224 × 224 |
| `center_crop` | V2, default for new runs | Short side 256, centre 224 × 224 |

Tests compare both methods, number by number, with the old training code. The handoff check compares them with the live loader.

Random changes are used for training only: mirror (50 %) and rotation up to 10 degrees. This is the V2 recipe. Colours are not changed, because colour is
a sign of disease. Tuning and test photos are never changed at random.

## Training settings

All settings are in the run plan ([example](../../../ml/pipeline/templates/run-plan.json)). A misspelled setting stops the run.

| Setting | Default | Reason |
| --- | --- | --- |
| Design | `efficientnet_b0` | V1 and V2. `resnet18` is possible, but **the service cannot load it** |
| Starting weights | `imagenet` | Same as V1 and V2. Also possible: `none` |
| Epochs | 4 for the last layer, then up to 12 | V1 recipe |
| Learning rate | 0.001, then 0.0002 | V1 recipe |
| Optimiser, plan | AdamW, weight decay 0.0001, cosine | V1 recipe |
| Early stopping | After 4 epochs without progress | V1 recipe |
| Photos at a time | 32 | Fits on the 4 GB graphics card |
| Loss | Cross-entropy; `focal` is possible | V1; V2 groundnut used focal |
| Class weights | Inverse square root | V1 recipe |
| Seed | 42 | Project habit |
| Time limit | 240 minutes | Engineering default |

**These values worked before. Nobody has shown that they are the best ones.**

Starting weights are never downloaded. The program takes the file that is already on the computer and checks its checksum. If it is missing, the
run stops.

## What a run saves

- Loss, accuracy and macro F1 for each epoch, for training and tuning photos.
- The model of the best epoch, chosen by macro F1 on the tuning photos.
- Start, end, duration, reason for stopping, graphics card or processor, library versions.
- Class weights, photo numbers, starting weights, Git commit, and whether there were unsaved code changes.
- Checksum of the file, and checksum of the numbers in the model.

## Same settings, same model?

| Check, with artificial pictures | Result |
| --- | --- |
| Two runs on the processor | Same model, bit by bit |
| Two runs on the GTX 1650, both designs, 224 × 224 | Same model, bit by bit |
| Interrupted after epoch 1 or 2, then continued | Same model as without a stop |

**Limit:** this holds for one computer with the same library versions. Other hardware may give slightly different numbers.

## Failure

| Event | What happens |
| --- | --- |
| Program stopped or power cut | The next start continues after the last complete epoch |
| Error, for example too little memory | The stage is `FAILED`, with the full error text. It runs again only on request |
| Loss is not a number | The run stops |
| A photo changed after registration | The run stops before training |
| A class of the project's list has no photos | The run stops before training |

# V3: training experiments

For: Member 1, the project lead and reviewers. Date: 27 December 2026.

**Three models were trained on this computer in 23 minutes. X2, with two more sources, is the candidate. The rule for this choice was written down before the first result.**

## 1. Experiments

| | X0 | X1 | X2 |
| --- | --- | --- | --- |
| Sources | The four of V1, and other crops | The same | The same, with Kenya and CoSEV |
| Picture changes in training | Light: flip, small turn | Strong: cuts, flips, turns, light, colour, blur | Strong |
| Photos for learning / tuning | 7,037 / 1,489 | 7,037 / 1,489 | 7,477 / 1,603|
| Best round of 12 | 12 | 12 | 10|
| Macro F1 on the shared tuning photos | 0.9694 | 0.9527 | 0.9625|
| Minutes | 6.7 | 8.6 | 7.8|
| Peak graphics memory | 814 MB | 813 MB | 813 MB|

Chosen: **X2**. The rule was: X2, unless it is more than 0.02 worse than X1 on the shared tuning photos. X0 has the highest tuning score, but
the rule only compared X1 and X2. X0 was planned as a reference. On the outside photos X0 and X1 were measured too, and the numbers are in the evaluation.

## 2. Set-up

| Item | Value |
| --- | --- |
| Model | One EfficientNet-B0 for both crops: 10 cotton classes, 7 groundnut classes, 1 class "other crop" |
| Start | ImageNet weights already on this computer, `efficientnet_b0_rwightman-7f5810bc.pth` |
| Steps | 3 rounds for the head only, then up to 9 for the upper layers. Stop after 3 rounds without progress |
| Learning rate | 0.001, then 0.0002, falling as a cosine. AdamW, weight decay 0.0001 |
| Imbalance | Rare classes and small sources are drawn more often |
| Batch, seed, loader | 32, 42, 4 threads and no extra processes |
| Input | Shorter side to 256, JPEG quality 92, then 224 x 224 |
| Computer | NVIDIA GeForce GTX 1650, Python 3.12.10, torch 2.6.0+cu124 |

Full records with checksums: [X0](../../ml/v3_candidate/results/training_X0.json), [X1](../../ml/v3_candidate/results/training_X1.json),
[X2](../../ml/v3_candidate/results/training_X2.json). Plan: [plan.json](../../ml/v3_candidate/configs/plan.json).

## 3. What went wrong on the way

| Problem | What was done |
| --- | --- |
| Half precision gave invalid numbers on the GTX 1650 | The run stopped itself. Full precision is used |
| The first run was 5 times slower than needed, because of the memory layout of the pictures | Stopped and fixed. The first round gave the same numbers again |
| **The first evaluation gave V3 pictures that were reduced in one step, not in the two steps of its training** | Found because the tuning score did not match the training log (0.88 and 0.96 for X2). The input step was fixed on tuning photos. Weights, plan and rules stayed the same. The [first run](../../ml/v3_candidate/results/evaluation_run1_input_mismatch.json) is kept |

The test photos were therefore measured twice. The second run was not chosen for its better numbers: it is the only one with the right input.

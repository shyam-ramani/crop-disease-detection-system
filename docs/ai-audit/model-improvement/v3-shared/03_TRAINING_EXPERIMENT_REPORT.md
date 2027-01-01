# V3 shared disease model (X3): training experiments

For: the Project Lead and Member 2. Date: 27 December 2026.

**Status: `NOT_RUN`. This is the plan that needs approval. There are no results.**

> 1. Six experiments. Each changes one thing against the baseline X3-A.
> 2. The choice between them uses collections that were left out of training, never the locked tests.
> 3. A difference counts only if it is larger than the chance variation between three equal runs.
> 4. Expected time: about 1.5 hours on the graphics card. Free disk space must first rise from 2.4 GB to at least 6 GB.

The binding version is [plan.json](../../../../ml/experiments/v3_shared_x3/configs/plan.json).

## Experiments, in this order

| Run | One change | Question |
|---|---|---|
| X3-A | None. Every photo once per epoch, light picture changes | How good is the plain shared model? |
| X3-F | Two more seeds of A | How much do results move by chance? |
| X3-B | Balanced sampling by class and collection | Does balance help? |
| X3-C | Strong picture changes, as in X1 | Do they help on new collections? |
| X3-D | Fine-tuning rate 0.00005 instead of 0.0002 | Does slower learning keep more general knowledge? |
| X3-E | Only the last three blocks are trained | Does it learn less about the shooting place? |

X3-F moves up to second place. Without it, we could not tell a real gain from luck.

## Settings that stay the same

| Setting | Value |
|---|---|
| Model | EfficientNet-B0, ImageNet start, 16 outputs |
| Epochs | 3 for the output layer, then 9 for the network |
| Learning rate | 0.001, then 0.0002, with a cosine schedule |
| Optimizer | AdamW, weight decay 0.0001 |
| Batch size | 32 |
| Mixed precision | Off. It gave invalid numbers on this card before |
| Checkpoint | Always the last epoch. No epoch is picked, because four classes have no val photos |

## How the choice is made

1. Each experiment is trained three times: on fold D1, on fold D2 and on the full training list.
2. The new-collection score is the average recall of the four comparable classes in both folds.
3. X3-A stays the choice unless another run beats the average of the three A runs by at least 0.03 and by more than their spread.
4. The winner must not lose more than 0.02 macro F1 on val.
5. The winner is trained with two more seeds.
6. The choice is written to a file. Only then does the loader open the locked tests, once, for the winner and X3-A.

**It is possible that no experiment wins.** Then the result is that these settings do not solve the problem, and that new data is needed.

## Before training can start

| Needed | State |
|---|---|
| Approval of this plan | Open |
| At least 6 GB of free disk space | Open. 2.4 GB are free |
| Training code for X3, with a test for equal picture steps | Not written yet |
| Decision on the combined leaf spot class | Open. Proposal: leave it out |
| Review by both members | Not needed for training. Needed before the locked tests |

## Results

None. The reports 04 (comparison of V1 and V3), 05 (unknown diseases and wrong crops) and 06 (readiness) will be written from measured results. They do not exist yet.

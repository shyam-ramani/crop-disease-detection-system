# Phase 8 — Known limitations

For: the project team. Date: 26 December 2026.

**The most important limit: the pipeline makes work repeatable and visible. It cannot make weak data strong. There are still no photos from
Gujarat fields.**

## Decisions that people must make first

| # | Open point | Effect now | Who |
| --- | --- | --- | --- |
| 1 | Nobody is named as reviewer or approver | No dataset point and no model can be accepted | Project lead |
| 2 | No limit is agreed | Every model is blocked at approval | Project lead, experts |
| 3 | Licence conflicts for two of the four main sources | Both research datasets stay at `REQUIRES_REVIEW` | Authors, lawyer |
| 4 | 30 cotton photos have two different labels | They are not used. The right label is unknown | Expert |

## Data

- No dataset has farm, field or plant codes. Results say nothing about new farms.
- The similarity check finds many photos of the same leaf, but not all. Its value 0.92 was chosen by looking at pairs.
- Most classes come from one source only. The model may learn the source.
- The blur measure of the earlier audit is weak for small or bright photos. It gives warnings only.
- Wrong disease names, photos without a leaf and people in photos are not found.

## Training and results

- **No disease model was trained with the pipeline.** The process was tested with artificial pictures only.
- "Same settings, same model" was shown on one computer.
- The comparison finds photos that V1 or V2 learned from only by exact checksum.
- With the present photos, a comparison with V1 will be `SUBSET_ONLY`. A full one needs new photos.
- V2 is compared as a disease classifier only. Its three other checks are not part of the pipeline. A new classifier inside V2 would also need
  new values for its unknown-photo check.
- Time is measured on the processor of the test computer. Peak memory during training is not measured.
- The knowledge base and its texts are not touched by a new model.

## Program

- One computer, one run at a time on the 4 GB graphics card.
- A local file cannot prove who approved. See the [approval page](07_MODEL_REGISTRY_AND_APPROVAL.md).
- Someone who can write to the workspace can delete it. Backups are not automatic.
- Old attempts are never deleted. Watch the disk: 14 GB were free.
- The service loads EfficientNet-B0 only. A ResNet18 candidate cannot be approved.
- The pipeline knows cotton and groundnut only, because the live model list does.
- If the computer stops exactly between saving a decision and saving the run, the model list is right and the run still shows
  `APPROVAL_PENDING`. **The model list counts.**
- Object storage, queue and remote workers are a design only.

## Values without scientific proof

All defaults are engineering choices or older project habits: 70/15/15, seed 42, 5 bits, 0.92, blur 35, 20 photos, confidence 0.70 and 0.90,
10 ECE steps, all training settings. None of them may be called a scientific limit.

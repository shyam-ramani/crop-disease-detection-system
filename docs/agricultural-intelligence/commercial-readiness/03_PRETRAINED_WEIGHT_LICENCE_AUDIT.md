# 03. Starting weights and their licences

For the project lead and a legal adviser. 26 December 2026. This page is not legal advice.

> **No starting weights are cleared for commercial use.** Every model in this project began with weights that learned from ImageNet. The people who published them say that ImageNet's terms may matter, and advise checking.

"Starting weights" are a ready-made network that has already learned to see. The project then teaches it crop diseases.

## The three files

| File | Used by | Who trained it | Hash starts with |
| --- | --- | --- | --- |
| `efficientnet_b0_rwightman-7f5810bc.pth` | V1, V2 disease models, E1 to E4, E7 | Ross Wightman's `timm` project. [torchvision's code](https://github.com/pytorch/vision/blob/main/torchvision/models/efficientnet.py) says that the weights were ported from there | `7f5810bc` |
| `mobilenet_v3_small-047dcff4.pth` | V2 crop check | torchvision | `047dcff4` |
| `resnet18-f37072fd.pth` | Old V1 comparison models | torchvision | `f37072fd` |

**Verified:** the files on this computer match the hash in their official names, and the trained models still contain them. See the [lineage audit](02_V1_V2_TRAINING_LINEAGE_AUDIT.md#the-imagenet-weights-are-still-inside).

## What the sources say

| Source | Statement | Did we read the original? | Confidence |
| --- | --- | --- | --- |
| [torchvision notice](https://github.com/pytorch/vision#pre-trained-model-license) | The models "may have their own licenses or terms and conditions derived from the dataset used for training. It is your responsibility to determine whether you have permission to use the models for your use case." | Yes | High |
| [timm notice](https://github.com/huggingface/pytorch-image-models#licenses) | "ImageNet was released for non-commercial research purposes only." On his own models: "one should assume that the original dataset license applies to the weights. It's best to seek legal advice if you intend to use the pretrained weights in a commercial product." | Yes | High |
| [ImageNet access agreement](https://image-net.org/accessagreement) | **Not read. The page did not open** in several attempts on 26 December 2026 | **No** | None |
| torchvision code licence | BSD 3-Clause. It covers the code. The notice above treats models separately | Yes | High |

- The timm notice matters most. It comes from the author of the weights that **V1 and the V2 disease models** use.
- An earlier project page quotes a search extract of the ImageNet agreement. **An extract is not evidence**, and this audit does not rely on it.
- **Pending requirement:** a complete, dated copy of the ImageNet agreement, taken from the original site.

## Legal questions

| # | Question | Who |
| --- | --- | --- |
| W1 | Do ImageNet's terms bind someone who never downloaded ImageNet, only weights trained on it? | Lawyer |
| W2 | Do they carry over to a model that was fine-tuned from those weights? | Lawyer |
| W3 | Does the BSD licence give any right to the weights themselves? | Lawyer |
| W4 | Does it matter that ImageNet's own photos belong to many other people? | Lawyer |
| W5 | Is the answer different for a free service, a trial and a sale? | Lawyer |

## Options for a future commercial model

No option is chosen, and none was tested.

| Option | Advantage | Disadvantage | Needed first |
| --- | --- | --- | --- |
| **A. Written legal clearance** of the present weights | Keeps the present method | The answer may be no, or may leave risk | Lawyer's written opinion on W1 to W5 |
| **B. Other weights** with clear commercial terms for both the weights **and** their training data | Keeps most of the accuracy benefit | A clear weight licence alone is not enough. We have not found or checked a candidate | Full audit of the candidate |
| **C. Train from random numbers** | No outside weights | Needs far more photos, and accuracy may drop | Many approved photos |
| **D. First train on approved, unlabelled plant photos**, then on diseases | Lineage stays under our control | Needs many approved photos and computing time | Approved photos |

**Suggested order (assumption):** ask the lawyer about A first, because it is the cheapest to answer, and search for B at the same time.

## Rule until this is answered

A commercial training run may start only from random numbers, or from weights on an approved list. **That list is empty today.** Weights from V1, V2 or any experiment may never be on it.

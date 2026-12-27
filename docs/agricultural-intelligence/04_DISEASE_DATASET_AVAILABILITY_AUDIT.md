# 04. Disease dataset availability audit

**Result:** of the 23 diseases our models do not cover, only groundnut web blotch had enough photos to train an experiment. Web blotch is not reported from India. The other 22 are blocked by missing data.

"Verified labels" means a plant pathologist confirmed the label. No dataset we hold documents that, so no row says yes.

## Coverage matrix

| Crop | Disease | Knowledge base | Dataset available | Verified labels | Training status | Evaluation |
| --- | --- | --- | --- | --- | --- | --- |
| Cotton | Bacterial blight | Complete | Yes, 435 photos | Publisher's label only | In V1 and V2 | Public photos only; no Gujarat test |
| Cotton | Alternaria leaf spot | Complete | Yes, 158 photos | Publisher's label only | In V1 and V2 | Public photos only; no Gujarat test |
| Cotton | Cotton leaf curl disease | Complete | Yes, 426 photos | Publisher's label only | In V1 and V2 | Public photos only; no Gujarat test |
| Cotton | Fusarium wilt | Complete | Yes, 316 photos | Publisher's label only | In V1 and V2 | Public photos only; no Gujarat test |
| Cotton | Verticillium wilt | Complete | Yes, 291 photos | Publisher's label only | In V1 and V2 | Public photos only; no Gujarat test |
| Cotton | Leaf reddening | Complete | Yes, 578 photos | Publisher's label only | In V1 and V2 | Public photos only; no Gujarat test |
| Cotton | Leafhopper (jassid) injury | Complete | Yes, 225 photos | Publisher's label only | In V1 and V2 | Public photos only; no Gujarat test |
| Cotton | Herbicide injury | Complete | Yes, 280 photos | Publisher's label only | In V1 and V2 | Public photos only; no Gujarat test |
| Cotton | Leaf variegation | Partial | Yes, 116 photos | Label is not a diagnosis | In V1 and V2 | Public photos only; no Gujarat test |
| Cotton | Grey mildew | Complete | 25 usable photos (AgML 6hm6pc3y43) | Publisher's label only | BLOCKED_INSUFFICIENT_DATA | Not possible |
| Cotton | Cercospora leaf spot | Complete | 40 usable photos (AgML 6hm6pc3y43) | Publisher's label only | BLOCKED_INSUFFICIENT_DATA | Not possible |
| Cotton | Myrothecium leaf spot | Complete | None found | None | BLOCKED_INSUFFICIENT_DATA | Not possible |
| Cotton | Target spot | Complete | About 40 originals listed in Mendeley 6b2wxbs9cv; not downloaded | None | BLOCKED_INSUFFICIENT_DATA | Not possible |
| Cotton | Cotton rust | Complete | None found | None | BLOCKED_INSUFFICIENT_DATA | Not possible |
| Cotton | Anthracnose | Complete | None found | None | BLOCKED_INSUFFICIENT_DATA | Not possible |
| Cotton | Root rot | Complete | None found | None | BLOCKED_INSUFFICIENT_DATA | Not possible |
| Cotton | Fungal boll rot | Complete | About 40 originals listed in Mendeley 6b2wxbs9cv; not downloaded | None | BLOCKED_INSUFFICIENT_DATA | Not possible |
| Cotton | Internal boll rot | Complete | None found | None | BLOCKED_INSUFFICIENT_DATA | Not possible |
| Cotton | Tobacco streak virus disease | Complete | None found | None | BLOCKED_INSUFFICIENT_DATA | Not possible |
| Cotton | Parawilt | Complete | None found | None | BLOCKED_INSUFFICIENT_DATA | Not possible |
| Cotton | Root-knot and reniform nematodes | Complete | None found | None | BLOCKED_INSUFFICIENT_DATA | Not possible |
| Groundnut | Early leaf spot | Complete | Yes, 885 photos | Publisher's label only | In V1 and V2 | Public photos only; no Gujarat test |
| Groundnut | Late leaf spot | Complete | Yes, 689 photos | Publisher's label only | In V1 and V2 | Public photos only; no Gujarat test |
| Groundnut | Rust | Complete | Yes, 346 photos | Publisher's label only | In V1 and V2 | Public photos only; no Gujarat test |
| Groundnut | Alternaria leaf spot and blight | Complete | Yes, 448 photos | Publisher's label only | In V1 and V2 | Public photos only; no Gujarat test |
| Groundnut | Groundnut rosette | Partial | Yes, 95 photos | Disputed | In V1 and V2 | Public photos only; no Gujarat test |
| Groundnut | Peanut bud necrosis disease | Complete | None found | None | BLOCKED_INSUFFICIENT_DATA | Not possible |
| Groundnut | Peanut stem necrosis disease | Complete | None found | None | BLOCKED_INSUFFICIENT_DATA | Not possible |
| Groundnut | Peanut clump disease | Complete | None found | None | BLOCKED_INSUFFICIENT_DATA | Not possible |
| Groundnut | Peanut mottle | Partial | None found | None | BLOCKED_INSUFFICIENT_DATA | Not possible |
| Groundnut | Collar rot | Complete | None found | None | BLOCKED_INSUFFICIENT_DATA | Not possible |
| Groundnut | Stem rot | Complete | None found | None | BLOCKED_INSUFFICIENT_DATA | Not possible |
| Groundnut | Dry root rot | Complete | None found | None | BLOCKED_INSUFFICIENT_DATA | Not possible |
| Groundnut | Aflatoxin risk (yellow mould) | Complete | None found | None | BLOCKED_INSUFFICIENT_DATA | Not possible |
| Groundnut | Iron deficiency (lime-induced chlorosis) | Complete | Yes, 329 photos | Broad: nutrient not named | In V1 and V2 | Public photos only; no Gujarat test |
| Groundnut | Web blotch | Complete | 116 usable photos (Kenya) | Publisher's label only | Experimental model trained | Failed on Indian photos |
| Groundnut | Pepper spot and leaf scorch | Partial | None found | None | BLOCKED_INSUFFICIENT_DATA | Not possible |
| Groundnut | Root-knot nematode | Complete | None found | None | BLOCKED_INSUFFICIENT_DATA | Not possible |

"Complete" means the entry covers cause, symptoms, early signs, development or spread, conditions, crop stage, prevention and management. It does not mean expert approved.

## Datasets examined for new diseases

| Dataset | Licence | Where | What we found | Decision |
| --- | --- | --- | --- | --- |
| [Zenodo 17053222](https://doi.org/10.5281/zenodo.17053222), groundnut | CC BY 4.0 | Kenya | 630 files; 616 usable after removing 10 copies and 4 photos with conflicting labels. Web blotch 116, rosette 41 | Web blotch trained as an experiment. Rosette blocked |
| [Mendeley 6hm6pc3y43](https://doi.org/10.17632/6hm6pc3y43.2), cotton, through the [Hugging Face mirror](https://huggingface.co/datasets/Project-AgML/cotton_disease_classification) | CC BY 4.0 | Not stated; one photo has usable GPS, in central India | 132 files; 123 usable. Cercospora 40, grey mildew 25 | Blocked: too few. The mirror's page mentions "synthetic representations", so ask the authors before any use |
| [Mendeley 6b2wxbs9cv](https://data.mendeley.com/datasets/6b2wxbs9cv/2), cotton | CC BY 4.0 | Not stated | 7,779 files, but only about 40 original photos per disease; the rest are altered copies. Its test folder overlaps its training folder | Blocked: too few originals. See document 11 |

We found no open photo dataset for the remaining diseases in the matrix. That means we did not find one, not that none exists.

## Datasets behind the current models

| Dataset | Used for | Where | Licence on the dataset page |
| --- | --- | --- | --- |
| [t9hgvk2h9p](https://data.mendeley.com/datasets/t9hgvk2h9p/1) (Ripon) | Cotton | Bangladesh | CC BY 4.0, but a mirror says CC BY-NC 4.0 |
| [b3jy2p6k8w](https://data.mendeley.com/datasets/b3jy2p6k8w/2) (SAR-CLD-2024) | Cotton | Bangladesh | CC BY 4.0 |
| [22p2vcbxfk](https://data.mendeley.com/datasets/22p2vcbxfk/3) | Groundnut | Karnataka | CC BY 4.0 |
| [x6x5jkk873](https://data.mendeley.com/datasets/x6x5jkk873/2) | Groundnut | West Bengal | CC BY 4.0; see the conflict in document 02 |

## What to collect

These are project targets, not published standards. For each new disease:

- **Enough to try training:** 100 photos from at least 60 different plants. This is the minimum our training script accepts.
- **Enough to trust a result:** 300 or more plants from at least 10 farms in 3 districts, with 2 or more farms kept only for testing.
- Several growth stages, mild to severe, more than one phone, and natural backgrounds.
- Healthy leaves and look-alike diseases **from the same farms**. Otherwise the model can learn the farm instead of the disease.
- A label from a plant pathologist, with a second opinion on at least 1 in 5. Viral diseases and wilts need a laboratory test.

**Collect first**, because sources rate them important for Gujarat and a photo can show them: groundnut bud necrosis, cotton grey mildew, cotton target spot, groundnut stem rot and collar rot. Root and wilt diseases need photos of the root or cut stem, so a leaf model will not help much.

### How to collect

Use the [Gujarat field collection package](field-collection/README.md). It has the instructions, the table template and the labelling guide for experts.

# 01. Dataset inventory for commercial use

For the project lead, the institution and a legal adviser. 26 December 2026. This page is not legal advice.

> **No dataset is approved for commercial use.** We audited 16 image datasets. Five have licence statements that disagree. None has had a legal review, and none comes from Gujarat fields.

## How to read this page

| Label | Meaning |
| --- | --- |
| **Verified** | We read the original page or file, or measured it ourselves, on 26 December 2026 |
| **From the repository** | A record in this project says so. We did not check the outside source again |
| **Source says** | A third party states it. We could not confirm that it is true |
| **Assumption** | Our working view, without proof |
| **Legal question** | Only a lawyer or the rights holder can answer |

"Verified" means that we saw the statement. **It does not mean that the statement is legally correct.** An uploader can state a licence for photos that they do not fully own.

**Status today** uses the [acceptance policy](04_COMMERCIAL_DATA_ACCEPTANCE_POLICY.md). "Quarantined" means that the data must stay out of any commercial work until its questions are answered. It may still be used for research as before.

## Disease datasets used in V1 and V2

| | Cotton SAR-CLD-2024 | Groundnut leaf images | Cotton leaf images (Ripon) | Groundnut leaf dataset (Sasmal) |
| --- | --- | --- | --- | --- |
| Original page | [b3jy2p6k8w, version 2](https://doi.org/10.17632/b3jy2p6k8w.2) | [22p2vcbxfk, version 3](https://doi.org/10.17632/22p2vcbxfk.3) | [t9hgvk2h9p, version 1](https://data.mendeley.com/datasets/t9hgvk2h9p/1) | [x6x5jkk873, version 2](https://data.mendeley.com/datasets/x6x5jkk873/2); the project used version 1 |
| Authors | Bishshash, Nirob, Shikder, Sarower | Aishwarya M P (Manvikar), Padmanabha Reddy | Ripon and six others | Sasmal, Das, Dhal, Saheb, Abu Khurma |
| Publisher | Mendeley Data | Mendeley Data | Mendeley Data | Mendeley Data |
| Photo origin (source says) | Bangladesh | Karnataka, India | Bangladesh | West Bengal, India |
| Licence on the dataset record | CC BY 4.0 | CC BY 4.0 | CC BY 4.0 | CC BY 4.0, both versions |
| Licence of the authors' article | [CC BY 4.0](https://doi.org/10.1016/j.dib.2024.110913) | [CC BY 4.0](https://pmc.ncbi.nlm.nih.gov/articles/PMC10293989/) | [**CC BY-NC 4.0**](https://pmc.ncbi.nlm.nih.gov/articles/PMC12557508/) | [**CC BY-NC-ND 4.0**](https://pmc.ncbi.nlm.nih.gov/articles/PMC11327543/) |
| Statements agree? | Yes | Yes | **No** | **No** |
| Read at the original source? | Yes | Yes | Yes | Yes |
| Commercial permission | Stated by the licence; not confirmed by a lawyer | Same | **Unresolved** | **Unresolved** |
| Confidence in our reading | High | High | High that they disagree | High that they disagree |
| Status today | Quarantined: legal review missing | Quarantined: legal review missing | **Quarantined: conflict** | **Quarantined: conflict** |

NC means non-commercial use only. ND means that changed versions may not be shared.

### Cotton t9hgvk2h9p

- **Verified:** the dataset record and the [DataCite](https://api.datacite.org/dois/10.17632/t9hgvk2h9p.1) record both say CC BY 4.0. The authors' article in *Data in Brief* ([10.1016/j.dib.2025.112142](https://doi.org/10.1016/j.dib.2025.112142)) says CC BY-NC 4.0.
- **Source says:** a [copy on Hugging Face](https://huggingface.co/datasets/Project-AgML/cotton_leaf_disease_classification) also says non-commercial. It is a third party's copy, not the authors' page.
- **Legal question:** does the article's licence cover only the article, or the photos too? Which statement wins?
- **Needed:** a written answer from the authors. We did not contact them.

### Groundnut x6x5jkk873

- **Verified:** both dataset versions say CC BY 4.0. The article ([10.1016/j.dib.2024.110763](https://doi.org/10.1016/j.dib.2024.110763)) says CC BY-NC-ND 4.0, which is stricter: no commercial use, and no sharing of changed versions.
- **Legal question:** the same as above. Also: are resized photos, altered copies or a trained model "changed versions"?
- **Needed:** a written answer from the authors, naming version 1. We did not contact them.

## Other datasets used in the V2 crop check

The crop check decides whether a photo shows cotton, groundnut, another plant or no plant.

| Dataset | Authors | Dataset licence (verified) | Other statements | Photos in its training | Status today |
| --- | --- | --- | --- | --- | --- |
| [Chilli, tf9dtfz9m6 version 2](https://data.mendeley.com/datasets/tf9dtfz9m6/2) | Aishwarya M P, Padmanabha Reddy | CC BY 4.0 | **Conflict:** [article](https://pmc.ncbi.nlm.nih.gov/articles/PMC11170091/) says CC BY-NC 4.0. It cites version 3, whose licence we could not read | 1,352 | **Quarantined: conflict** |
| [Tomato, rnbsw72zb5 version 1](https://data.mendeley.com/datasets/rnbsw72zb5/1) | Oni, Prama | CC BY 4.0 | **Conflict:** [article](https://pmc.ncbi.nlm.nih.gov/articles/PMC11835585/) says CC BY-NC 4.0 | 720 | **Quarantined: conflict** |
| [PlantDoc](https://github.com/pratikkayal/PlantDoc-Dataset) | Singh, Jain, Jain, Kayal, Kumawat, Batra | CC BY 4.0 | [Its paper](https://arxiv.org/abs/1911.10317) says the photos were "internet scraped". Other people may own them | 1,648 | **Quarantined: owners unknown** |
| [Tomato, rv3kxfv47y version 1](https://data.mendeley.com/datasets/rv3kxfv47y/1) | Khan and five others | CC BY 4.0 | No article found | 74 | Quarantined: legal review missing |
| [Wheat, wgd66f8n6h version 1](https://data.mendeley.com/datasets/wgd66f8n6h/1) | Hawi Getachew | CC BY 4.0 | No article by the author found | 284 | Quarantined: legal review missing |
| [Wheat, th422bg4yd version 1](https://data.mendeley.com/datasets/th422bg4yd/1) | Arya, Singh | CC BY 4.0 | No article found | 431 | Quarantined: legal review missing |
| [Soil, 6mx34nshm4 version 1](https://data.mendeley.com/datasets/6mx34nshm4/1) | Dhal, Das, Chakraborty, Pan | CC BY 4.0 | No article found | 180 | Quarantined: legal review missing |
| Wikimedia Commons, 471 photos | 293 named authors | From the repository: 278 CC0, 193 CC BY 4.0 | We did not open each photo's page again. A public licence does not clear people, logos or private places in a photo | 145 | Quarantined: each photo needs a check |

The two chilli and tomato conflicts are **new findings** of this audit. The project's [older licence report](../../../ml/datasets/reports/license-audit.md) checked only the dataset pages.

## Datasets not used in V1 or V2

| Dataset | Use in the project | Licence evidence | Status today |
| --- | --- | --- | --- |
| [Groundnut, Zenodo 17053222](https://doi.org/10.5281/zenodo.17053222), University of Nairobi, Kenya | Trained the blocked web blotch experiment | **Mixed:** its DataCite record lists CC BY 4.0 **and** "Copyright (C) 2025, The University of Nairobi", with an "in copyright" notice. The Zenodo page refused our request | **Quarantined: conflict** |
| [Cotton, 6hm6pc3y43 version 2](https://data.mendeley.com/datasets/6hm6pc3y43/2), Bhagya Patil | Examined and blocked | CC BY 4.0. A copy elsewhere mentions synthetic pictures | Quarantined: origin unclear |
| [Cotton, 6b2wxbs9cv version 2](https://data.mendeley.com/datasets/6b2wxbs9cv/2), Azeem Ayaz | Never downloaded | CC BY 4.0 | Not submitted |
| [Chilli, Kaggle](https://www.kaggle.com/datasets/ravindubandara3002/chilli-plant-diseases-dataset) (ravindubandara3002) | On disk, never trained on | Page says CC0. No licence file, and no proof that the uploader owns the photos | Quarantined: origin unclear |

**ImageNet** is not on disk as photos. The starting weights learned from it. See the [weights audit](03_PRETRAINED_WEIGHT_LICENCE_AUDIT.md).

**Gujarat field photos: none exist.** The project has a draft form and checking tools, but no approval to collect.

## What the licences ask for

This is our reading of the licence texts, not legal advice.

| Licence | Credit | Commercial use | Sharing changed versions | Passing it on |
| --- | --- | --- | --- | --- |
| [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode.en) | Name the authors, link to the source and licence, and say what was changed | Allowed | Allowed | Allowed. No added restrictions, and no hint that the authors endorse us |
| [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/legalcode.en) | Same | **Not allowed** | Non-commercial only | Non-commercial only |
| [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/legalcode.en) | Same | **Not allowed** | **Not allowed** | Unchanged and non-commercial only |
| [CC0](https://creativecommons.org/publicdomain/zero/1.0/legalcode.en) | Not required | Allowed | Allowed | Allowed |

CC BY 4.0 does not license privacy, publicity or similar personal rights. Some leaf photos show hands. A person must check for faces, names and other identifying details.

**Credit is incomplete today (from the repository).** Authors are named in internal reports, but there is no single credit file that could go with a product.

## What would be left

If all five conflicted sources and PlantDoc stayed out, these photos from the [de-duplicated training lists](../../../ml/experiments/e1/data) would remain:

| Crop | Classes that remain | Classes with **no** photos left |
| --- | --- | --- |
| Cotton | 7 of 10, about 2,130 photos from SAR-CLD-2024 | Alternaria leaf spot, fusarium wilt, verticillium wilt |
| Groundnut | 5 of 8, about 3,060 photos from 22p2vcbxfk | Alternaria leaf spot, combined leaf spot, rosette virus |

These are candidates for review, not approved data. They come from one dataset per crop, and neither comes from Gujarat.

## Open questions

| # | Question | Who answers | Confidence today |
| --- | --- | --- | --- |
| D1 | Which licence governs the photos in the four datasets where the article is stricter? | Authors, then a lawyer | Unresolved |
| D2 | Does University of Nairobi allow commercial use of Zenodo 17053222? | The university, then a lawyer | Unresolved |
| D3 | Can PlantDoc's authors license photos taken from the web? | Lawyer | Unresolved |
| D4 | Did the growers or landowners agree to the public photos? No dataset page that we read settles this | Authors | Unresolved |
| D5 | What is the licence of chilli version 3? | Read the original page | Unresolved |
| D6 | Is each Wikimedia licence still stated, and is the photo free of other rights? | Member 1, then a lawyer | Not checked |
| D7 | Are the uploaders of 6hm6pc3y43 and the Kaggle set the real owners? | Uploaders | Unresolved |
| D8 | Is a dated copy kept of every licence page? Today only our notes exist in the repository | Data keeper | **Missing** |

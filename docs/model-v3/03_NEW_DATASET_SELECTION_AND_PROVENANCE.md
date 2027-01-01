# V3: new sources and their origin

For: Member 1, the project lead and reviewers. Date: 27 December 2026.

**Two new cotton downloads were taken, 437 MB in total, plus 53 MB of test photos without a crop leaf. One was used for training, one only for a test. V3 is for research only, because some licence questions are open.**

## 1. Sources in V3

| Source | Crop | Where | Licence as published | State | Use in V3 |
| --- | --- | --- | --- | --- | --- |
| [SAR-CLD](https://doi.org/10.17632/b3jy2p6k8w.2) | Cotton | Bangladesh | CC BY 4.0 | Record and article agree | Training, tuning, test |
| [Ripon](https://doi.org/10.17632/t9hgvk2h9p.1) | Cotton | Bangladesh | Record CC BY 4.0, article CC BY-NC | **Unresolved** | Training, tuning, test (research) |
| [10361](https://doi.org/10.17632/22p2vcbxfk.3) | Groundnut | Karnataka | CC BY 4.0 | Record and article agree | Training, tuning, test |
| [1720](https://doi.org/10.17632/x6x5jkk873.1) | Groundnut | West Bengal | Record CC BY 4.0, article CC BY-NC-ND | **Unresolved** | Training, tuning, test (research) |
| [Kenya](https://doi.org/10.5281/zenodo.17053222) | Groundnut | Kenya | CC BY 4.0 | As published | X2 training, tuning, holdout |
| [6hm6pc3y43](https://doi.org/10.17632/6hm6pc3y43.2) | Cotton | Not stated | CC BY 4.0 | As published | Test only |
| [CoSEV](https://doi.org/10.17632/y7544ghy3y.1), **new** | Cotton | Southern Punjab, Pakistan | CC BY 4.0 | As published. Taken from a cleaned copy on Hugging Face | X2 training, tuning, holdout |
| [Zenodo 17011709](https://doi.org/10.5281/zenodo.17011709), **new** | Cotton | Stated: Southern Punjab | CC BY 4.0 | **Origin unclear.** File names look like an older Kaggle set | Test only |
| Chilli, tomato, PlantDoc, wheat | Other crops | Mixed | CC BY 4.0 | As published. PlantDoc holds photos from websites | Class "other crop", and tests |
| Wikimedia Commons | No crop leaf | Mixed | CC0, CC BY and similar, per photo | Listed with author in the old project list | Test only |

The starting weights of the network were trained on ImageNet. Its terms are also unresolved for commercial use.
Nobody contacted an author. No document here says that any use is legal.

## 2. Downloads

| File | Size | Check |
| --- | ---: | --- |
| `Cotton_Crop_Dataset.zip` (Zenodo) | 250.0 MB | MD5 as published. Read inside the ZIP, never unpacked |
| CoSEV clean copy | 187.2 MB | SHA-256 recorded. Its 485 photos were unpacked once, each checksum was right, and the container was then removed |
| 134 photos from Wikimedia Commons | about 53 MB | 113 are the same files as before, 21 were made anew by the website. Stopped when the website slowed the requests |

## 3. Looked at, but not taken

| Source | Reason |
| --- | --- |
| [74jsdxtmx2](https://data.mendeley.com/datasets/74jsdxtmx2/3) cotton with severity, authors in India, 112 MB | **Best next step.** The website asks for a person in a browser. This check was not bypassed |
| nmjxz73z6y and rc39hksfvz, cotton from Sindh | The same browser check |
| 6243z8r6t6, several crops, Tamil Nadu | The same check. Its class names suggest a copy of source 10361 |
| bsr2vzhrzr, Maharashtra, includes groundnut | 5.4 GB, over the 3 GB limit |
| 7m8n4ym4nm, mango and groundnut | About 2.5 GB, mostly software-made copies at 256 pixels |
| 6b2wxbs9cv, cotton | About 40 originals per class. The rest are altered copies |
| Zenodo 22058111 | Mostly from Roboflow, with screenshots. No traceable origin |
| Kaggle-based cotton set on Hugging Face, 2.5 GB | Origin unclear |
| Zenodo 13147130, groundnut in Nigeria | 6.5 GB of whole healthy plants, no disease labels |
| Two more small sets on Hugging Face | No disease classes, or no licence |

**No new open source with groundnut disease photos was found.** That does not prove that none exists.

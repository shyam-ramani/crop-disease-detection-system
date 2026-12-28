# V3: final report

For: Member 1, the project lead and reviewers. Date: 27 December 2026.

**Status: `V3_TRAINED_WITH_EVALUATION_BLOCKERS`**

**V3 gives far fewer wrong names than V1. In places that it does not know, it mostly holds back. It is a good research step, not a model for use.**

| Result, photos named wrongly | V1 | V3 X2 |
| --- | ---: | ---: |
| Familiar sources | 44 of 1,182 | 29 of 1,182 |
| Kenya and Pakistan holdout (other photos of these sources were in X2's training) | 63 of 190 | 6 of 190 |
| Outside cotton source | 37 of 58 | 0 of 58 |
| Unknown disease | 113 of 181 | **50 of 181** |
| Wrong crop chosen | 827 of 1,652 | 0 of 1,652 |
| Leaf of another crop | 359 of 1,200 | 0 of 1,200 |
| No crop leaf | 67 of 268 | 0 of 268 |

| The price: photos named rightly | V1 | V3 X2 |
| --- | ---: | ---: |
| Familiar sources | 1,080 of 1,182 | 976 of 1,182 |
| Kenya and Pakistan holdout | 26 of 190 | 170 of 190 |
| Outside cotton source | 14 of 58 | **1 of 58** |
| Outside healthy cotton leaves | 435 of 500 | **178 of 500** |

Leaves of other crops and photos without a crop leaf were asked twice, as cotton and as groundnut.

## The 16 points

| | Question | Answer |
| --- | --- | --- |
| 1 | Free disk space | About 16 GB before, 12.4 GB after |
| 2 | Downloaded | 490 MB |
| 3 | Existing photos used | 11,044 of the 12,492 used photos were already here |
| 4 | New photos used | 1,448: CoSEV 458, Zenodo 17011709 856 and Wikimedia 134. X2 learned from 163 and was tuned on 27 of them. The rest are test photos |
| 5 | Missing diseases | None added. Bud necrosis, stem rot, collar rot, grey mildew and target spot are the most important gaps |
| 6 | Licences | Two sources and the starting weights are unresolved. Research only |
| 7 | Hardware | GTX 1650 with 4 GB, 6 GB main memory |
| 8 | Training | Three experiments, 23 minutes. Candidate X2 |
| 9 | V1 and V3 | See above and [the evaluation](06_V1_VS_V3_EVALUATION.md) |
| 10 | Unknown diseases held back | 131 of 181. Cotton 65 of 65, groundnut 66 of 116 |
| 11 | Wrong crop accepted | 0 of 1,652 |
| 12 | Storage and memory | No limit was reached. Half precision does not work on this card |
| 13 | Files | `ml/v3_candidate/`, `docs/model-v3/`, and downloads outside Git. No existing file was changed |
| 14 | Checksums | 52 protected files and 32 backup files are unchanged |
| 15 | Blockers | No Gujarat photos, no expert check, no fresh outside test, open licences |
| 16 | Suitable for further research | Yes. Not for the service, testers or farmers |

## Checks

| Check | Result |
| --- | --- |
| Tests of this module | 12 passed |
| Tests of the shared pipeline, which V3 uses | 177 passed |
| `/predict`, V1, V2, model registry, contracts, Member 2's files | Not changed. The service does not load V3 |
| Commit, push, deployment | None |

## Documents

| Topic | Document |
| --- | --- |
| Computer and storage | [Audit](STORAGE_AND_HARDWARE_AUDIT.md), [use](07_STORAGE_AND_RESOURCE_REPORT.md) |
| Data | [Audit](01_EXISTING_DATASET_AUDIT.md), [gaps](02_DISEASE_COVERAGE_AND_GAPS.md), [sources](03_NEW_DATASET_SELECTION_AND_PROVENANCE.md), [splits](04_DATA_SPLIT_AND_LEAKAGE_AUDIT.md) |
| Model | [Training](05_TRAINING_EXPERIMENTS.md), [evaluation](06_V1_VS_V3_EVALUATION.md), [limits and gate](08_MODEL_LIMITATIONS_AND_RELEASE_GATE.md) |
| Candidate entry | [candidate_registry.json](../../ml/v3_candidate/candidate_registry.json) |

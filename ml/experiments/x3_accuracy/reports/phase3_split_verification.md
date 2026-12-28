# Phase 3 — Leakage-Resistant Split Verification (`split_v1`)

**Generated (UTC):** 2026-12-28T07:30:07+00:00  
**Automated leakage check status:** **PASS**

## 1. Cross-Split Leakage Checks
| Check | Result |
|---|---|
| Exact SHA-256 across active splits | `0 overlaps` |
| Recorded `source_group` across `train`/`val`/`familiar`/`unseen` | `0 overlaps` |
| Training/val sources leaking into `unseen_test` | `0 overlaps` |
| Mirrored/rotated pairs crossing active splits | `0 overlaps` |

## 2. Development Fold Integrity (`D1`, `D2`)
| Fold | Train | Val | Dev Test | Classes w/ Train | SHA Leaks | Source Overlap (train/dev) |
|---|---:|---:|---:|---:|---:|---|
| `D1` | 2,345 | 488 | 882 | 10/16 | 0 | `None` |
| `D2` | 1,969 | 476 | 944 | 10/16 | 0 | `None` |

## 3. Honest Generalization Limitations
- 6hm6pc3y43 and Zenodo 17011709 share 1 identical file and 20 very similar pairs -> treat as ONE independent cotton collection.
- groundnut_mendeley_10361 and groundnut_mendeley_1720 share 710 very similar pairs -> fold D1/D2 groundnut scores are optimistic.
- Ripon has no timestamps or filename gaps; separation uses weak file-number blocks with 20-photo buffers.
- 95 of 340 unknown_test photos are groundnut/rosette_virus from collection 1720 (same source as training); must report separately.
- 8 of 16 classes have zero unseen_test photos; no Gujarat field photos; no expert-verified labels.

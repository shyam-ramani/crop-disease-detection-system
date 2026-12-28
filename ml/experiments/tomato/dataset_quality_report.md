# Tomato Dataset Quality Report

## Source Totals (Local, CC BY 4.0 Verified)
| Source | DOI / Ref | Images | Role |
|---|---|---:|---|
| `plantdoc` | `10.1145/3371158.3371196` | 726 | Primary 8-class real-world leaf classification |
| `mendeley_tomato_khan` | `10.17632/rv3kxfv47y.1` | 106 | External research-only (leaf miner, alternaria) |
| `mendeley_tomato_real_world` | `10.17632/rnbsw72zb5.1` | 1,030 | External binary (`Healthy` vs `Diseased`) eval only |

## Status Breakdown
- `EXTERNAL_BINARY_EVAL_ONLY`: **1,030**
- `INCLUDED`: **704**
- `EXTERNAL_RESEARCH_ONLY`: **65**
- `EXCLUDED_LOW_COUNT_AMBIGUOUS_SPECIES`: **20**
- `EXCLUDED_MULTI_LABEL`: **17**
- `QUARANTINED_NEAR_DUP_CONFLICTING_LABEL`: **14**
- `EXCLUDED_UNSPECIFIED_AND_LOW_COUNT`: **3**
- `QUARANTINED_NEAR_DUP_OF_TEST`: **2**
- `QUARANTINED_EXACT_DUPLICATE`: **2**
- `QUARANTINED_CONFLICTING_LABEL`: **2**
- `EXCLUDED_INSUFFICIENT_SAMPLES`: **2**
- `EXCLUDED_LOW_COUNT`: **1**

## Active 8-Class Split (`split_manifest.csv`)
- **`train`:** **520**
- **`val`:** **116**
- **`test` (untouched PlantDoc test):** **68**
- **Low-res (`min side < 224 px`):** 57
- **Low-blur proxy (`Laplacian var < 50`):** 3
- **SHA-256 leaks across splits:** **0**
- **Group leaks across splits:** **0**

# Phase 8 — Error analysis and comparison with V1 and V2

For: the AI team and reviewers of a model. Date: 26 December 2026.

**Key point: a comparison counts only on photos that the older model did not learn from. On the V2 test set, V1 had already seen 404 of 486
cotton and 619 of 715 groundnut photos.**

## Error analysis

Each run lists:

- the pairs of diseases that are confused, and missed or wrongly named diseases
- the three weakest classes
- wrong answers with 90 % confidence or more. These are the most dangerous ones
- results for each source, phone, background and photo quality. If a fact is not recorded, it says so
- **classes that come from one source only.** There the model may have learned the source instead of the disease. Today this affects 8 of 10
  cotton and 6 of 8 groundnut classes

A photo is named only if its source allows it (`image_references_permitted`). Otherwise the report shows a part of the checksum.

## Fair or not fair

| Result | When | Use |
| --- | --- | --- |
| `COMPATIBLE` | Same classes, and the older model learned from none of the test photos | Full comparison |
| `SUBSET_ONLY` | It learned from some of them | Only the other photos are compared, for information. **Not enough for a limit** |
| `INCOMPATIBLE` | Other classes, or no fair photo left for a class | No comparison |

Both models are measured on exactly the same photos. V1 and V2 always appear separately. The program shows how often only one of them is right.
It never says which one to use.

What this means for the present test sets:

| V1 on the V2 test set | All photos | Fair photos only |
| --- | --- | --- |
| Cotton | macro F1 0.9930 (486) | **0.9594 (82)** |
| Groundnut | macro F1 0.9880 (715) | **0.9702 (96)** |

**Limit:** the check uses exact checksums. A near copy of a V1 training photo is not found. Only new photos from other farms solve this fully.

## Limits a model must meet (gates)

The file [`gates.json`](../../../ml/pipeline/templates/gates.json) names nine limits:

| Limit | Measure |
| --- | --- |
| Average result | Macro F1 |
| Weakest disease | Lowest recall of a class |
| Calibration | ECE |
| Confident errors | Errors among answers above 0.70 |
| Compared with V1, compared with V2 | Difference in macro F1, only if `COMPATIBLE` |
| Other plants, poor photos | Share about which the model is "sure" |
| Time | Milliseconds for one photo |

**Nobody has agreed on a number for any of them. All nine show `NOT_CONFIGURED`.** We did not invent values.

| Status | Meaning | Approval possible? |
| --- | --- | --- |
| `PASS` | An agreed limit is met | Yes, if all others pass too |
| `FAIL` | It is missed | No |
| `NOT_MEASURED` | There is no fair result | No |
| `NOT_CONFIGURED` | Number, name or date of the agreement is missing | No |

The limits are saved in the run plan before training starts. They cannot be changed after the result is known. A new run is needed.

# 07. Summary and decisions

For: the project lead. Date: 27 December 2026.

**Status: investigation finished. No model was trained or changed. Nothing is approved. V1 stays the default, V2 off, V3 research.**

> **V1 is good only in the photo collections it learned from.** In new places about two of three answers have the wrong class, and it cannot recognise a wrong crop or an unknown disease.
> **The cause is mostly the data, not the network.** So the next step is not a larger model. It is correct labels, a fair test and photos from many farms.

## 1. The most important numbers

| | Cotton V1 | Groundnut V1 |
| --- | ---: | ---: |
| Right class, known collections | 480 of 492 (98 %) | 653 of 712 (92 %) |
| **Right class, new collections** | **110 of 346 (32 %)** | **170 of 456 (37 %)** |
| Wrong crop or no leaf still named | 753 of 1,680 (45 %) | 438 of 1,440 (30 %) |
| Unknown disease still named | 53 of 65 | 58 of 116 |
| Gujarat fields | **Not tested** | **Not tested** |

New cotton collections here: Pakistan and 6hm6pc3y43. A further set of 500 **healthy** cotton leaves of unclear origin gave 461 right.

**New in this investigation**

1. **Our cotton test was too easy.** 313 of 319 test photos of the largest collection were taken within 10 seconds of a training photo of the same label.
2. **The models probably recognise the photo collection.** They never once used a class that the photo's collection does not contain.
3. **Alternaria and blight are not mainly confused with each other.** In new places both become "leaf reddening", 38 of 40.
4. **V3 X2 rejects unknown places, not unknown diseases.**

## 2. The ten most serious failures

| # | Failure | Crop | Evidence | Why serious |
| --- | --- | --- | --- | --- |
| 1 | Wrong crop gets a disease name | Both | 1,191 of 3,120 | Wrong treatment |
| 2 | Wrong name in a new place | Cotton | 161 of 346 named wrongly, 73 right | More wrong than right names |
| 3 | Sure and wrong | Cotton | 90 % or more: 16 of 79 right | The user trusts it |
| 4 | Unknown disease gets a known name | Both | 53 of 65, 58 of 116 | No hint that it is unknown |
| 5 | Sick leaf named healthy | Groundnut | 22 of 132 early leaf spot, labels doubtful | No treatment |
| 6 | Blight and Alternaria become reddening | Cotton | 38 of 40 | Two important diseases missed |
| 7 | Late leaf spot not recognised, partly called rust | Groundnut | Kenya: 2 of 88 right, 20 rust | Important disease missed |
| 8 | Small leaf on a busy background | Both | 213 of 556 named wrongly, 1 warning | Normal in a field |
| 9 | Answer changes after a small crop | Both | New places: 17 of 156 and 24 of 92 after 10 % | Confusing, looks like chance |
| 10 | No crop leaf, but a disease name | Both | 33 and 34 of 134 | Undermines trust |

## 3. What is certain, and what is not

| Certain | Not certain |
| --- | --- |
| Too few places in the training | Which part counts: country, phone, light or variety |
| Test photos too close to training photos, cotton | Same for groundnut, no camera times |
| V1 has no crop check and no "unknown" | Whether the models really use the background |
| Confidence fails in new places | How many labels are wrong |
| V3 needs exactly its own input step | Results on any farm in Gujarat |
| | Whether another design would help |

## 4. Recommendation

| Do | Do not |
| --- | --- |
| Keep V1 for internal tests only, with its limits stated openly | Release any of the models to farmers as reliable |
| Correct labels and test first | Train a larger model now |
| Collect from many farms | Lower the limit to get more answers |
| Keep V3 in research | Use the V2 check to block V1 without a new decision |

**The next three experiments** ([details](05_MODEL_IMPROVEMENT_ROADMAP.md#1-the-next-three-experiments)):

| # | What | Training? | Needs |
| --- | --- | --- | --- |
| 1 | Two experts check up to 96 doubtful photos. Split by collection and series, measure again | No | Two experts |
| 2 | Leave one collection out, with and without signs of the collection | **Research only**, 6 to 8 short runs | Approval, about one hour of computer time |
| 3 | First 10 farms for each crop, measuring only | No | Consent, collectors, expert, season |

## 5. Decisions needed

| # | Decision | Recommended |
| --- | --- | --- |
| 1 | Start experiment 1, name two experts and allow sending them the photos | Yes |
| 2 | Allow research training for experiment 2, in a new folder, without any effect on V1, V2 and V3 | Yes, after the new split |
| 3 | Prepare the first farms | Yes, with the crop identity plan |
| 4 | Accept that the present test scores are not used as proof of field quality | Yes |

## 6. Checks

| Check | Result |
| --- | --- |
| Evaluation scripts against the real V1 service and earlier reports | 7 passed |
| ML tests | 976 passed |
| AI service tests | 1,367 passed, 17 skipped. The 15 of them that need Node passed in a second run with Node |
| All existing project files and 52 model files, by checksum | Unchanged |
| Backend and app tests | Not repeated, because no file of theirs changed |

## 7. Other documents

[01 Inventory](01_MODEL_AND_DATASET_INVENTORY.md) · [02 Errors](02_COMPREHENSIVE_ERROR_ANALYSIS.md) · [03 Comparison](03_V1_V2_V3_COMPARISON.md) · [04 Causes](04_ROOT_CAUSE_ANALYSIS.md) · [05 Roadmap](05_MODEL_IMPROVEMENT_ROADMAP.md) · [06 Field protocol](06_FUTURE_VALIDATION_PROTOCOL.md) · [Numbers](metrics) · [Scripts](scripts)

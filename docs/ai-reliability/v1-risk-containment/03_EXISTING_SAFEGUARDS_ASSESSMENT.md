# 03. What the present safeguards can and cannot do

For the AI team and the project lead. 26 December 2026.

> **V1's safeguards work for what they were built for: broken files and uncertain results.** None of them recognises a crop.
>
> **Nothing V1 already calculates can serve as a crop check.** We tested confidence and a comparison of both models on stored results. Both fail in new places.

The [script](calculations/containment_signals.py) prints the numbers of this page marked with ★. It reads stored results, which exist only on the project computer. It runs no model.

## A. File and photo checks

| Reliably prevents | Cannot tell |
| --- | --- |
| Text, PDF, GIF and other formats | If the photo shows cotton |
| Damaged and empty files | If it shows groundnut |
| Files over 10 MB, over 50 million pixels | If it shows a plant at all |
| Under 32 pixels, or extremely long and thin | If a disease is present |
| Upload tricks: false names, false types, extra pictures inside | If the leaf is large enough to judge |

**Quality warnings** catch only strong blur and extreme light. On fair photos of the right crop, they held back 5 of 178 ★. Of the 1,782 wrong photos that V1 was sure about, they caught 78 (4%) ★. **They are not a wrong-photo filter.** They also look only at the middle of the photo ([gap 4](01_V1_INFERENCE_PIPELINE_AUDIT.md#gaps-found-in-this-audit)).

## B. The confidence limit

| | Cotton | Groundnut |
| --- | --- | --- |
| Limit | 0.70 | 0.70 |
| Temperature | 1.0989 | 1.4766 |
| Fitted on | 493 validation photos | Validation photos |
| Calibration error on test photos | 1.3% | 1.6% |
| Test photos | 492 | 712 |
| Wrong labels that pass | 7 of 12 | 41 of 59 |
| Right labels held back | 1.0% | 4.6% |

All these photos come from the same sources as the training photos. **The calibration says nothing about new places or wrong photos.** 0.70 was tested and kept. We found no record that it was derived from the harm that a mistake does.

### Would a higher limit stop wrong photos?

| Limit ★ | Wrong photos named, of 4,302 | Fair photos of the right crop, named, of 178 | New places: names that agree with the label |
| --- | ---: | ---: | ---: |
| **0.70, today** | 1,704 | 162 | 59 |
| 0.80 | 1,278 | 158 | 32 |
| 0.90 | 783 | 150 | 14 |
| 0.95 | 471 | 144 | 12 |
| 0.99 | 129 | 120 | 7 |

**Real sick leaves that still get a name:** ★

| Limit | Cotton, fair, of 72 | Groundnut, fair, of 63 | Groundnut, new place, of 335 |
| --- | ---: | ---: | ---: |
| 0.70 | 67 | 53 | 96 |
| 0.95 | 62 | 44 | 12 |
| 0.99 | 60 | 31 | 1 |

How to read this:

- **A higher limit does reduce wrong names.** On paper, it is the strongest lever we have without training.
- **It hits groundnut and new places hardest.** At 0.95, one in six of the sick groundnut leaves that get a name today would lose it. In the new places, 47 of 59 agreeing names would be gone.
- **It never closes the gap.** Even at 0.99, 129 wrong photos are named.
- **We cannot choose a value honestly now.** All these photos have been used before. A limit picked from this table would look better than it is.

**Decision: do not raise the limit now.** A different limit for "healthy" on groundnut is a [separate open question](../02_CONFIDENCE_GATE_ANALYSIS.md#sick-groundnut-leaves-called-healthy).

### Does confidence tell real from wrong photos? ★

0.5 is guessing, 1.0 is perfect. Range over the four groups of wrong photos.

| | Cotton chosen | Groundnut chosen |
| --- | ---: | ---: |
| Real photos from known sources | 0.93–0.96 | 0.90–0.95 |
| Real photos from new places | 0.76–0.88 | **0.31–0.61** |

In the new place, V1 was often **less** sure about real groundnut than about chilli or cotton sent as groundnut. So low confidence there does not mean "wrong photo".

## C. Top 3 and the gap between classes

| Question | Can the gap answer it? |
| --- | --- |
| Wrong crop? | **No.** All classes belong to one crop, so the crop is never compared |
| Unknown disease? | **No.** The unknown one is missing from the list |
| Real but difficult photo? | Partly. It looks the same as a wrong photo with a small gap |
| Two similar diseases? | **Yes.** In 145 of 151 `AMBIGUOUS` test cases, the right class was among the best two |

- The gap says almost the same as confidence. An accepted label always leads by at least 0.40, so a rule on the gap would add nothing at 0.70. See the [earlier analysis](../02_CONFIDENCE_GATE_ANALYSIS.md#is-another-signal-better).
- The top 3 are useful for a reviewer. **To a farmer, they look like three possible diagnoses.**

### Tempting, but wrong: ask both V1 models ★

Idea: run the cotton and the groundnut model, and doubt the choice if the other one is more confident.

| Photos | Wrong choice noticed | **Right choice wrongly doubted** |
| --- | --- | --- |
| Cotton, known, fair | 78 of 82 | 4 of 82, 5% (1–12) |
| Groundnut, known, fair | 81 of 96 | 15 of 96, 16% (9–25) |
| Cotton, new | 97 of 123 | 26 of 123, 21% (14–29) |
| Groundnut, new | 177 of 616 | **439 of 616, 71% (67–75)** |

It fails in new places, like V2's crop check. It also cannot see a third crop or a photo without a plant. **Do not build this.**

## D. V2's crop check

**Do not use it as a live guard.** It rejected 94 of 123 real cotton photos and 616 of 616 real groundnut photos from new sources. In half of the Kenyan cases it was very sure, so another limit would not help. All details are in the [trial report](../crop-check-guard-trial/05_FINAL_CROP_CHECK_GUARD_TRIAL_REPORT.md). We did not run it again or change it.

## E. The farmer's crop choice

It is **already used**: it selects the model. It is just never questioned.

| It can | It cannot |
| --- | --- |
| Reveal a contradiction with the crop record | Prove what the photo shows |
| Remind the farmer: "Is this a cotton leaf?" | Notice a photo of a weed or a hand |
| Later, give a crop check something to compare with | Replace a crop check |

- **Contradictions are hidden today.** The crop type wins silently over the crop record ([gap 5](01_V1_INFERENCE_PIPELINE_AUDIT.md#gaps-found-in-this-audit)).
- A record of another crop, such as wheat, with crop type "cotton" is accepted too.
- **States:** same, different, no record. "Different" should lead to a question, never to an automatic change. "No record" is normal, because the record is optional.
- How often farmers choose wrongly is unknown.

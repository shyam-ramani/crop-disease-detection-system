# 08. Final report: containing V1's wrong-photo risk

For the project lead, the AI team and Member 2. 26 December 2026. Audit and design only. Nothing in the service, backend or app was changed.

> **Conclusion B: some containment is possible, but a major wrong-photo risk remains.**
>
> If the app showed only accepted labels, 1,704 of our 4,302 wrong photos (40%) would still get a disease name. Today all of them do. No safeguard we have can stop the rest without refusing many real plants.

## The ten questions

| # | Question | Answer |
| --- | --- | --- |
| 1 | What can be contained today without training? | Broken files (done). Uncertain labels, poor photos and contradicting crop choices, with small software changes |
| 2 | What cannot be solved safely? | Other crops, the wrong crop in the photo, photos without a plant, unknown diseases: **whenever V1 is sure and wrong** |
| 3 | Is a present safeguard ready to use? | **Yes, one:** the status that the AI service already sends. Backend and app ignore it |
| 4 | Does the farmer's crop choice help? | A little. It can reveal a contradiction with the crop record. It never proves what the photo shows |
| 5 | What should V1 do when uncertain? | Name no disease, never say "healthy", give no disease advice, ask for one more photo, then point to a person |
| 6 | Which data does a reliable crop check need? | At least 30 new farms for each crop in a locked test, 600 photos of other crops, 600 real non-plants, new phones and districts. See the [plan](../generalizable-crop-check/08_FINAL_GENERALISED_CROP_CHECK_PLAN.md) |
| 7 | Member 1 | Repair the poor-photo answer, add "crop not checked", extend the contract tests |
| 8 | Member 2 | The [handoff](07_MEMBER2_INTEGRATION_HANDOFF.md), first the disease names |
| 9 | What blocks Phase 1? | See below |
| 10 | Can a part be closed alone? | Yes, two parts can be proposed. See below |

## New findings

1. **The app shows a name for every readable photo**, also when the AI service holds it back.
2. **Poor photos slip through.** A blurred groundnut leaf with rust became "Late Leaf Spot" with confidence 0.90. The AI service held it back, but sent no message and no flag that the backend reads. The farmer would get "verified" advice.
3. **A tomato leaf sent as groundnut became "Groundnut - Healthy"**, with verified advice. When groundnut is chosen, 30% of the names on wrong photos are "healthy".
4. **V1's own two models cannot check the crop.** Comparing them would doubt 71% of real groundnut photos from the new place.
5. **The quality check sees only the middle of the photo**, the model sees all of it.
6. **Docker starts with made-up diagnoses** unless a setting is given.

## Facts and assumptions

| Measured or read in the code | Not known |
| --- | --- |
| Shares of named photos in our test sets | The same shares for real farmers |
| Effect of hiding held-back labels on these sets | If farmers understand and follow the messages |
| Price of higher limits on used photos | The right limit for new photos |
| The app ignores the status | How often farmers choose the wrong crop |
| V1 names colour noise with confidence 1.00 | How it treats real soil, people and tools |
| | If a second photo helps |
| | Anything about Gujarat |

## Risks on both sides

| | Name shown wrongly | Real photo gets no name |
| --- | --- | --- |
| Today, in the app | All wrong photos | 0 |
| App shows only accepted labels | 1,704 of 4,302 | 16 of 178 fair photos, 384 of 558 from new places |
| Same, with limit 0.95 | 471 | 34 of 178, and 515 of 558 |
| V2's crop check in front | 64 | 94 of 123 cotton and 616 of 616 groundnut from new places are refused |

The two middle rows show why we do not simply raise the limit. The photos have been used before, so the real result will be worse.

## Recommendation

1. **Approve two small packages:** the repair in the AI service (Member 1), and names only for accepted results (Member 2).
2. **Do not** raise the limit, use V2's crop check, or compare the two models.
3. **Keep V1 for internal tests.** Every tester should read: "The app does not check whether the photo shows your crop."
4. Decide about the [crop check plan](../generalizable-crop-check/08_FINAL_GENERALISED_CROP_CHECK_PLAN.md). It is the only way to the remaining 40%.

This is no recommendation for production, and none to switch on V2.

## Phase 1

**Phase 1 is not complete.**

| Blocker | Who |
| --- | --- |
| Written decision: does V1 stay internal and unprotected, or does Phase 1 wait for a crop check? | Project lead |
| Backend and app show held-back labels | Member 2 |
| Poor photos are not reported clearly | Member 1, after approval |
| Real non-plant photos are missing | Member 1, after approval |
| Uncertain early leaf spot labels, limit for "healthy" on groundnut | Project lead, expert |

| Can be proposed for closing alone | Why |
| --- | --- |
| Reading and checking photo files in the AI service, with MPO | Implemented and tested. Linux is still open |
| Errors, time limits, logs and response checks in the AI service | Implemented and tested |
| **Not:** confidence and decisions | The poor-photo gap is open |
| **Not:** wrong-photo protection | Unsolved |

## Next tasks

- **Member 1:** after approval, repair the poor-photo answer and add `crop_verification: NOT_CHECKED`, tests first. No model, limit or label changes.
- **Member 2:** points 1 to 4 of the [handoff](07_MEMBER2_INTEGRATION_HANDOFF.md).

## Pages

[01 Pipeline](01_V1_INFERENCE_PIPELINE_AUDIT.md) · [02 Failures](02_WRONG_PHOTO_FAILURE_TAXONOMY.md) · [03 Safeguards](03_EXISTING_SAFEGUARDS_ASSESSMENT.md) · [04 Options](04_SOFTWARE_ONLY_CONTAINMENT_OPTIONS.md) · [05 Decision contract](05_PROPOSED_AI_DECISION_CONTRACT.md) · [06 Test plan](06_FUTURE_TEST_MATRIX.md) · [07 Handoff](07_MEMBER2_INTEGRATION_HANDOFF.md) · [Calculations](calculations/containment_signals.py)

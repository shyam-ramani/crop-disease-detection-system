# 04. What can be done without training?

For the project lead, the AI team and Member 2. 26 December 2026. A comparison only. Nothing was built.

> **The best step available is to stop showing labels that the AI service already holds back.** On our wrong photos, the number that end with a name would fall from 4,302 of 4,302 to 1,704.
>
> **The remaining 1,704, or 40%, cannot be stopped safely with what we have.** V1 is sure about them.

## The options

| # | Option | May prevent | Cannot prevent | Risk for real photos | Without training? | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| 6 | **Show no name unless accepted** | Uncertain labels read as a diagnosis | Sure but wrong labels | 16 of 178 fair photos get no name. In new places 384 of 558 | Yes | **Do it** |
| 1a | **Report poor photos clearly** (gap 1) | Blurred or dark photos shown as normal results | Sharp wrong photos | 5 of 178 | Yes | **Do it** |
| 4a | **Question a contradicting crop choice** | Wrong model by mistake | Wrong photo | None, if it only asks | Yes | **Do it** |
| 9 | **Say openly that the crop was not checked** | False trust in "99%" | The wrong name itself | None | Yes | **Do it** |
| 5 | One more photo after an uncertain result | Some poor photos | Same mistake twice. A wrong photo repeated until it passes | Effort for the farmer | Yes | **Do it, at most once** |
| 4b | Ask "Is this a cotton leaf?" with an example | Slips | Careless "yes" | Small | Yes | **Try it**, then measure |
| 7 | Send uncertain cases to a person | Acting on a weak result | – | None | Yes, but there is **no expert** | **Only as text now:** "ask your KVK" |
| 8 | Use knowledge about diseases, such as season or region | Impossible combinations | Wrong crop | Unknown. Could hide a new outbreak | Yes | **Not now.** No reviewed rules exist |
| 1b | Quality check on the whole photo, higher minimum size | More poor photos | Wrong photos | Unknown | Yes, but the limits need new tests | **Later** |
| 2 | Higher confidence limit | Some wrong names | 471 of 1,704 remain at 0.95 | High for groundnut and new places | Yes | **Not now** |
| 3 | Rule on the gap between classes | Nothing extra at 0.70 | – | – | Yes | **No** |
| – | Compare both V1 models | Wrong crop, in known sources | Other crops, new places | Doubts 71% of real groundnut in the new place | Yes | **No** |
| – | V2's crop check | Other crops | – | 76% and 100% in new places | Yes | **No** |
| 10 | New crop check, independently tested | All of A and B, if it works | Unknown diseases | Must be measured | **No** | [Separate plan](../generalizable-crop-check/08_FINAL_GENERALISED_CROP_CHECK_PLAN.md) |

## Evidence, owner and tests

| # | Evidence today | Still needed | Owner | Tests |
| --- | --- | --- | --- | --- |
| 6 | Strong for the effect on our test sets | Do farmers understand the message? | Member 2 | Each status in backend and app, old answers without status, history, dashboard |
| 1a | Reproduced in the [real chain](01_V1_INFERENCE_PIPELINE_AUDIT.md#one-run-through-the-real-chain) | Approval, because the live answer changes | Member 1 | Blurred, dark and bright photo with high confidence, contract test |
| 4a | Read in the code | How often it happens | Member 2 | Same, different, no record, unsupported crop in the record |
| 9 | Follows from the audit | Wording in Gujarati | Member 1: field. Member 2: text | Field present in V1 and V2, never "confirmed" in V1 |
| 5 | None for a benefit | Pairs of photos of one plant | Member 2 | Stops after the second photo, both results saved |
| 4b | None | A small user test | Member 2 | "No" stops the process |
| 7 | None. Nobody is named | A real person and an agreed answer time | Project lead | Never says "sent to an expert" if it was not |
| 8 | None reviewed | Agronomist | Member 1, expert | – |
| 1b | Code only | Real poor photos | Member 1 | Real blurred and dark photos |
| 2 | [Table](03_EXISTING_SAFEGUARDS_ASSESSMENT.md#would-a-higher-limit-stop-wrong-photos) | Fresh photos, limit fixed before the test | Member 1 | Pre-registered test |

## Three points to be careful with

**A second photo is not a proof.** Two photos of the same tomato leaf can both be called groundnut. Never treat "same answer twice" as confirmation. If a farmer may repeat without a limit, one photo will pass sooner or later.

**Diagnosis confidence is not photo confidence.** "99%" means: *if* this is a cotton leaf of a kind that V1 knows, then this class fits far better than the others. The screen should not suggest more.

**Hiding names has a price.** In new places, 384 of 558 real photos would end without a name. But of the 174 names that V1 does show there, only 59 agree with the publisher. For the unsure rest, no name is the more honest answer.

## Recommended package

| Order | Step | Owner | Needs |
| --- | --- | --- | --- |
| 1 | Fill the gap for poor photos and add "crop not checked" | Member 1 | Approval for a small change in the AI service |
| 2 | Show no name, no "healthy", no top 3 and no disease advice unless accepted | Member 2 | Approval |
| 3 | Question a contradicting crop choice | Member 2 | Approval |
| 4 | One more photo, then a person | Member 2 | Wording |

**Even with all four, V1 is not protected against wrong photos.** It must stay in internal tests.

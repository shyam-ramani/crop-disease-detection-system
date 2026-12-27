# Disease classification audit

For the project team and expert reviewers. 26 December 2026. Knowledge base version 1.2.0.

| Question | Answer |
| --- | --- |
| Is grey mildew under the right crop? | Yes. It was already under cotton everywhere in our data. **No correction to the data was needed** |
| Must a model class change? | No. Neither V1 nor V2 has a grey mildew class |
| Can bud necrosis be confirmed from a photo? | No. The tools now also demand a laboratory report on the same plant |

No expert has approved these findings.

## Grey mildew

**Decision by the project lead:** grey mildew belongs to cotton. We checked this against sources.

| Source | What it says |
| --- | --- |
| [Alabama Extension, 2024](https://aces.edu/wp-content/uploads/2024/09/ANR-3101_AreolateMildewOfCotton_091624L.pdf) | *Ramularia* species that cause it are limited to *Gossypium*, the cotton genus |
| CICR (Central Institute for Cotton Research), TNAU (Tamil Nadu Agricultural University) and Navsari Agricultural University pages in our [source list](../../../ml/knowledge_base/sources/sources.json) | Describe it on cotton |

The Alabama guide states the limit; it does not report a test on other plants. We found no source that records this disease on groundnut.

**Likely reason for the mix-up.** ICRISAT's [groundnut disease guide](https://oar.icrisat.org/1227/4/IBE36_Full_screen%20%282%29.pdf) lists a **different** disease, powdery mildew (*Oidium arachidis*), on groundnut in India and Israel. It has large spots covered with fungal growth on the upper leaf surface.

### Every place we checked

| Place | Grey mildew is listed under | Change |
| --- | --- | --- |
| Knowledge base entry `COTTON_GREY_MILDEW`, its file and `index.json` | Cotton | None |
| Coverage audit, dataset audit, source register, evidence matrix, expert queue | Cotton | None |
| Both expert trackers and the labelling guide | Cotton | None |
| Missing-disease experiment (`e7`) | Cotton. Training is blocked, with 25 photos only | None |
| V1 and V2 class lists, AI service, backend, frontend | Not present | None |
| [Collection plan](../field-collection/GUJARAT_FIELD_COLLECTION_PLAN.md) | Cotton, with a note about the earlier request | Note rewritten; powdery mildew explained |

"Groundnut grey mildew" appeared only in the Phase 2 request, and in our notes that corrected it.

### Migration and mapping

- **No migration is needed.** No class was renamed, removed or remapped, and model files are unchanged.
- If a later model learns grey mildew, add it as a new cotton class in a new model version. Never reuse an old class.
- The field tools refuse `COTTON_GREY_MILDEW` on a groundnut photo. A test covers this.

### Still open

| Question | For |
| --- | --- |
| Which scientific name should we use: *Ramularia areola* or the newer *Ramulariopsis* names? (question 24) | Plant pathologist |
| Does groundnut powdery mildew occur in Gujarat, and should it have its own entry? | Groundnut pathologist |

We did not add a powdery mildew entry. We have one source, and an expert should first say whether it matters here. Until then, record it as an unknown case.

## Groundnut bud necrosis

**Decision by the project lead:** a confirmed diagnosis needs a laboratory. ICRISAT's guide agrees. It says most virus diseases need laboratory tests, and that this virus and tomato spotted wilt virus "produce similar symptoms". Peanut stem necrosis also looks similar.

| Term | Who can use it | Evidence |
| --- | --- | --- |
| **Suspected** | A collector or an expert | Symptoms in a photo or in the field |
| **Laboratory-confirmed** | The data keeper, from a signed report | A complete sample record and a report that names this disease, for the same plant and visit |
| **Unresolved** | An expert | Negative, unclear or conflicting result |

### How the tools enforce it

| Rule | New in Phase 3? |
| --- | --- |
| A bud necrosis label cannot be `confirmed` without a laboratory result | No |
| A laboratory result is refused without a report on the same plant and visit | **Yes** |
| A report does not count if a handover is missing, the sample was damaged, or the test's controls are not reported as passed | **Yes** |
| Two different laboratory results on one plant block the label until someone decides | **Yes** |
| An expert's label from photos ends as `awaiting_laboratory`, never as confirmed | No |

### Effect on the models

- No model class is called bud necrosis. The groundnut class `rosette_virus` may contain it, so that class keeps its safe message and `EXPERT_VERIFICATION_REQUIRED`.
- A model result is never laboratory confirmation. No model output was changed in this phase.

The requirements for samples are in the [laboratory page](LABORATORY_COLLABORATION_REQUIREMENTS.md).

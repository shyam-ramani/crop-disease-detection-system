# 07. Missing permissions and legal questions

For the project lead, the institution and a legal adviser. 26 December 2026.

> **This page does not say that any document meets the law.** All Phase 3 forms are drafts. Nobody has been asked for permission, and nobody has given it.

## Are the five uses still separate?

We read the latest Phase 3 documents. **Yes, wherever a person is asked to choose.**

| Use | [Farmer form](../field-collection/FARMER_CONSENT_FORM.md) | [Photographer](../field-collection/COLLECTOR_AGREEMENT.md) | [Expert, Form 1](../expert-validation/REVIEWER_FORMS.md) | [Laboratory](../phase-3-approvals/LABORATORY_COLLABORATION_REQUIREMENTS.md) |
| --- | --- | --- | --- | --- |
| 1. Taking part in research | Box 1 | Separate box | Separate box | Stated separately |
| 2. Training a research model | Box 2 | Separate box | Separate box | Stated separately |
| 3. Developing a product | Box 3 | Separate box | Separate box | Stated separately |
| 4. Selling a product | Box 4 | Separate box | Separate box | Stated separately |
| 5. Publishing | Box 5 | Separate box | Separate box | Stated separately |

The farmer form asks the same five questions in English and Gujarati. The Gujarati text still needs a check by a fluent speaker.

## Gaps found in the Phase 3 documents

We did not change these documents. These are proposals for the project lead.

| # | Gap | Why it matters | Proposed action | Who |
| --- | --- | --- | --- | --- |
| P1 | The field data checker stores the farmer's commercial permission. It has **no field** for the photographer's, expert's, laboratory's or institution's | An expert may refuse sale, and the program would not notice | Add separate fields before any commercial use. Until then, check by hand | Member 1 |
| P2 | The farmer form links the boxes: 3, 4 and 5 need box 2 | A farmer may want to allow publishing, but not training | Ask the institution and lawyer whether this is acceptable | Institution, lawyer |
| P3 | Box 5 leaves the licence blank. If the licence is CC BY, anyone may use the photos commercially, even if the farmer refused boxes 3 and 4 | The answers could contradict each other | Lawyer to choose the licence. Explain this effect to the farmer | Lawyer |
| P4 | Box 1 covers "testing the tool". It does not say whether testing a **commercial** version is included | A test may be product development | State that box 1 covers research versions only | Lawyer |
| P5 | The [permissions page](../phase-3-approvals/COMMERCIAL_USE_AND_PERMISSIONS.md) needs an update. It says 2 of 4 disease datasets are unclear. That is still right, but chilli and tomato photos in the crop check are unclear too | The unclear share of the crop check is 39%, not 19%, before counting PlantDoc | Update the page after the project lead agrees | Member 1 |
| P6 | The same page quotes a search extract of the ImageNet agreement | An extract is not evidence | Replace it when the original has been read | Member 1 |
| P7 | The form asks for consent to a product that does not exist yet | It may not be specific enough | Lawyer to decide; perhaps ask again later | Lawyer |

## Permissions that we would need

| From | Research | Product development | Sale | Publication | Today |
| --- | --- | --- | --- | --- | --- |
| Farmers | Boxes 1, 2 | Box 3 | Box 4 | Box 5 | Not asked; form is a draft |
| Photographers | Written | Written | Written | Written | Not asked |
| Experts, and perhaps their employers | Written | Written | Written | Written | Not asked |
| Laboratories | Contract | Contract | Contract | Contract | Not asked |
| Institution | Approval | New approval | New approval | Approval | Not asked |
| Dataset owners | Licence, with credit | Clear licence or a written yes | Same | Same | Five datasets in conflict |
| Owners of photos inside PlantDoc | Lawyer | Lawyer | Lawyer | Lawyer | Unknown owners |
| Owners of starting weights and ImageNet | Terms to be read | Lawyer | Lawyer | Lawyer | Unclear |
| Team members | Agreement | Agreement | Agreement | Agreement | None recorded |
| Owners of cited texts | Lawyer | Lawyer | Lawyer | Lawyer | Not checked |
| App users | Terms | Terms and consent | Terms and consent | Separate consent | Not started |

## Clauses that need approval

Nobody has approved these clauses. The [permissions page](../phase-3-approvals/COMMERCIAL_USE_AND_PERMISSIONS.md#clauses-that-need-approval) has the full list.

| Clause | Institution | Lawyer |
| --- | --- | --- |
| "It may become a product or service that is sold" | Yes | Yes |
| Boxes 3 and 4, on developing and selling | Yes | Yes |
| Box 5 and the publishing licence | Yes | Yes |
| What the farmer, expert or photographer receives | Yes | Yes |
| No sale of photos without a new agreement | Yes | Yes |
| Deletion period, and how long signed forms are kept | Yes | Yes |
| A finished model cannot forget | | Yes |
| Labels and laboratory results count as "plant details" | | Yes |
| Who owns photos, labels and models | Yes | Yes |
| Use of the institution's name | Yes | |

## Questions for a lawyer

These add to the 24 questions on the [data protection page](../phase-3-approvals/DATA_PROTECTION_REQUIREMENTS.md#questions-for-a-lawyer). The weights questions W1 to W5 are in the [weights audit](03_PRETRAINED_WEIGHT_LICENCE_AUDIT.md#legal-questions).

| # | Question | Blocks |
| --- | --- | --- |
| L1 | When the dataset page says CC BY and the article says non-commercial, which one governs the photos? | V1, V2 and four datasets |
| L2 | May we rely on CC BY 4.0 if the uploader was wrong about their rights? | Every public dataset |
| L3 | Is training a model a use that needs a licence at all, in India and in other places of sale? | Everything |
| L4 | Is a trained model an adapted version of its photos? Must it carry credit? | Product and credits |
| L5 | Does "no changes" (ND) forbid resizing, altered copies or training? | x6x5jkk873 |
| L6 | Is a free app, a pilot with a company, or a funded project "commercial"? | Where the tracks separate |
| L7 | May a commercial model be **tested** on non-commercial photos, or compared with V1 and V2? | Evaluation |
| L8 | May we choose a design because of results on non-commercial data? | Design of a new model |
| L9 | Do hands or places in public photos need extra permission? | Every public dataset |
| L10 | Who owns the code? The repository says that its licence is "unspecified" | Any release |
| L11 | Do we meet the licence duties of all software parts? | Any release |

## Other findings

| # | Finding | Kind of evidence | Action |
| --- | --- | --- | --- |
| R1 | One of the three [test photos stored with the AI service](../../../ai-service/tests/fixtures/README.md) comes from the conflicted cotton dataset. It is in Git, with credit | From the repository | Decide whether to replace it. Not changed now |
| R2 | The code licence is "unspecified" in the [README](../../../README.md#license) | Verified | Project lead and lawyer |
| R3 | Software licences, first scan only: mostly permissive. A few parts use MPL-2.0, one uses EPL-2.0, one CC BY 4.0, and three lock-file entries state no licence | Verified as a scan, not a full review | Full review before release |
| R4 | Of 67 knowledge sources, 57 state no open licence, 4 are CC BY 4.0, and 6 are stricter | From the repository | Lawyer |
| R5 | Dated copies of the licence pages are not stored with the project | Verified | Data keeper to save them. Pages can change |

## Missing original documents

| Document | Tried | Needed from |
| --- | --- | --- |
| ImageNet access agreement | Several attempts on 26 December 2026; the connection timed out | Original site, by a person |
| Zenodo 17053222 page | Refused automated access | Original site, by a person |
| Licence of chilli dataset version 3 | The record gave no licence text | Original site, by a person |
| Written answers from dataset authors | Not contacted, as instructed | Project lead must allow the contact first |

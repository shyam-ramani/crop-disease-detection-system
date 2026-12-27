# Knowledge base final audit

For the project team. Audit of all 38 cotton and groundnut entries, 26 December 2026, knowledge base version 1.2.0.

**Result: the audit is finished, but the knowledge base is not ready to advise farmers.** 34 of 38 entries cover every core topic, 8 are research verified and **0 are approved by an expert**.

Fewer entries are research verified than before (12, now 8). The evidence did not get worse. We found that some "second sources" repeated the first one, or backed only part of a claim, so we made the rule stricter.

## Before and after

| Measure | Version 1.1.0 | Version 1.2.0 |
| --- | ---: | ---: |
| Entries (cotton, groundnut) | 38 (21, 17) | 38 (21, 17) |
| Entries covering every core topic | 33 | 34 |
| Entries with gaps | 5 | 4 |
| Research verified | 12 | 8 |
| Expert approved | 0 | 0 |
| Points marked with a question for the expert | 13 | 29 |
| Information fields: verified / partly / waiting / empty | 62 / 325 / 22 / 191 | 63 / 341 / 15 / 181 |
| Sources | 61 | 67 |
| Duplicate IDs, unknown references, unused sources in use | 0 | 0 |
| Validator errors | 0 | 0, with stricter rules |

"Core topics" are cause, symptoms, early signs, development or spread, conditions, crop stage, prevention and non-chemical management.

## What was wrong

- **Repeated sources counted twice.** ICRISAT's field guide shares wording with some TNAU pages and an ICAR-DGR leaflet. TNAU's pages also share wording with each other.
- **Two facts joined in one sentence, each from a different source.** They looked doubly confirmed but were not. We split them.
- **Claims the source did not support.** We removed or corrected them. For example, leaf cupping from weedkiller was about soybean, not cotton.
- **Conflicts that were not recorded.** Sources disagree on several conditions, dates and places. Both sides are now stored.
- **Treatment instructions in the open text.** A few points named a fungicide, a spray timetable or an insect count for spraying. They are gone, and the validator now refuses them.

The [changelog](KNOWLEDGE_BASE_CHANGELOG.md) lists the changes for each entry.

## Each entry

"Research verified" shows before → now. "Claims with two sources" counts claims backed by two independent sources read in full. "Sources read" is the number read in full.

| Entry | Complete | Research verified | Claims with two sources | Sources read | Relevance in Gujarat | Status | Expert approval |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Cotton: Bacterial blight | Yes | Yes → **Yes** | 14 of 23 | 6 of 7 | high | `RESEARCH_VERIFIED` | None |
| Cotton: Alternaria leaf spot | Yes | Yes → No | 8 of 19 | 6 of 6 | high | `EXPERT_REVIEW_REQUIRED` | None |
| Cotton leaf curl disease | Yes | No → No | 0 of 19 | 2 of 3 | unverified | `EXPERT_REVIEW_REQUIRED` | None |
| Cotton: Fusarium wilt | Yes | Yes → **Yes** | 8 of 23 | 5 of 5 | medium | `RESEARCH_VERIFIED` | None |
| Cotton: Verticillium wilt | Yes | No → No | 2 of 15 | 5 of 5 | unverified | `EXPERT_REVIEW_REQUIRED` | None |
| Cotton: Leaf reddening | Yes | No → No | 0 of 13 | 3 of 4 | medium | `EXPERT_REVIEW_REQUIRED` | None |
| Cotton: Leafhopper (jassid) injury | Yes | No → No | 0 of 17 | 1 of 1 | high | `EXPERT_REVIEW_REQUIRED` | None |
| Cotton: Herbicide injury | Yes | No → No | 0 of 12 | 2 of 3 | medium | `EXPERT_REVIEW_REQUIRED` | None |
| Cotton: Leaf variegation | No: early signs, crop stage | No → No | 0 of 11 | 3 of 4 | unverified | `INCOMPLETE` | None |
| Cotton: Grey mildew | Yes | Yes → **Yes** | 10 of 16 | 5 of 5 | high | `RESEARCH_VERIFIED` | None |
| Cotton: Cercospora leaf spot | Yes | No → No | 1 of 15 | 6 of 6 | unverified | `EXPERT_REVIEW_REQUIRED` | None |
| Cotton: Myrothecium leaf spot | Yes | No → No | 0 of 15 | 2 of 2 | medium | `EXPERT_REVIEW_REQUIRED` | None |
| Cotton: Target spot | Yes | No → No | 1 of 15 | 3 of 4 | high | `EXPERT_REVIEW_REQUIRED` | None |
| Cotton rust | Yes | No → No | 1 of 11 | 3 of 3 | low | `EXPERT_REVIEW_REQUIRED` | None |
| Cotton: Anthracnose | Yes | No → No | 3 of 17 | 5 of 5 | unverified | `EXPERT_REVIEW_REQUIRED` | None |
| Cotton: Root rot | Yes | Yes → No | 7 of 24 | 4 of 4 | high | `EXPERT_REVIEW_REQUIRED` | None |
| Cotton: Fungal boll rot | Yes | Yes → No | 5 of 18 | 3 of 3 | medium | `EXPERT_REVIEW_REQUIRED` | None |
| Cotton: Internal boll rot | Yes | No → No | 0 of 13 | 2 of 2 | medium | `EXPERT_REVIEW_REQUIRED` | None |
| Cotton: Tobacco streak virus disease | Yes | No → No | 4 of 20 | 2 of 2 | unverified | `EXPERT_REVIEW_REQUIRED` | None |
| Cotton: Parawilt | Yes | No → No | 1 of 15 | 2 of 3 | high | `EXPERT_REVIEW_REQUIRED` | None |
| Cotton: Root-knot and reniform nematodes | Yes | No → No | 1 of 13 | 2 of 2 | medium | `EXPERT_REVIEW_REQUIRED` | None |
| Groundnut: Early leaf spot | Yes | No → **Yes** | 10 of 18 | 8 of 8 | high | `RESEARCH_VERIFIED` | None |
| Groundnut: Late leaf spot | Yes | Yes → **Yes** | 9 of 21 | 8 of 8 | high | `RESEARCH_VERIFIED` | None |
| Groundnut: Rust | Yes | Yes → No | 1 of 15 | 6 of 6 | medium | `EXPERT_REVIEW_REQUIRED` | None |
| Groundnut: Alternaria leaf spot and blight | Yes | Yes → No | 3 of 17 | 5 of 5 | high | `EXPERT_REVIEW_REQUIRED` | None |
| Groundnut rosette | No: conditions, prevention | No → No | 7 of 16 | 4 of 8 | not reported | `EXPERT_REVIEW_REQUIRED` | None |
| Peanut bud necrosis disease | Yes | Yes → **Yes** | 8 of 17 | 3 of 3 | high | `RESEARCH_VERIFIED` | None |
| Peanut stem necrosis disease | Yes | No → No | 1 of 16 | 4 of 5 | unverified | `EXPERT_REVIEW_REQUIRED` | None |
| Peanut clump disease | Yes | No → No | 1 of 16 | 5 of 5 | unverified | `EXPERT_REVIEW_REQUIRED` | None |
| Peanut mottle | No: conditions, crop stage | No → No | 6 of 16 | 4 of 5 | unverified | `INCOMPLETE` | None |
| Groundnut: Collar rot | Yes | No → No | 4 of 20 | 6 of 6 | high | `EXPERT_REVIEW_REQUIRED` | None |
| Groundnut: Stem rot | Yes | Yes → **Yes** | 9 of 18 | 5 of 7 | high | `RESEARCH_VERIFIED` | None |
| Groundnut: Dry root rot | Yes | Yes → **Yes** | 4 of 16 | 5 of 5 | high | `RESEARCH_VERIFIED` | None |
| Groundnut: Aflatoxin risk (yellow mould) | Yes | No → No | 0 of 14 | 3 of 5 | high | `EXPERT_REVIEW_REQUIRED` | None |
| Groundnut: Iron deficiency (lime-induced chlorosis) | Yes | No → No | 2 of 14 | 4 of 4 | high | `EXPERT_REVIEW_REQUIRED` | None |
| Groundnut: Web blotch | Yes | No → No | 3 of 16 | 3 of 4 | not reported | `EXPERT_REVIEW_REQUIRED` | None |
| Groundnut: Pepper spot and leaf scorch | No: crop stage | No → No | 3 of 12 | 3 of 3 | unverified | `INCOMPLETE` | None |
| Groundnut: Root-knot nematode | Yes | No → No | 7 of 21 | 4 of 5 | medium | `EXPERT_REVIEW_REQUIRED` | None |

No longer research verified: Cotton: Alternaria leaf spot; Cotton: Root rot; Cotton: Fungal boll rot; Groundnut: Rust; Groundnut: Alternaria leaf spot and blight. Newly research verified: Groundnut: Early leaf spot.

## The five incomplete entries

| Entry | Now | What we found | What is still missing |
| --- | --- | --- | --- |
| Cotton: Leaf variegation | Incomplete | One commercial guide describes a harmless genetic or physiological condition. The dataset does not define its label | Early signs, crop stage, and whether our photos show this condition |
| Groundnut: Rosette | Incomplete on purpose | Symptoms and cause confirmed by a virus reference. Every source places it in Africa and Madagascar | Conditions and prevention are left empty, because African advice could mislead here |
| Peanut mottle | Incomplete | Cause, symptoms and spread confirmed. Seen in Gujarat in 1977 to 1979 | Conditions, crop stage, and any recent Gujarat survey |
| Groundnut: Pepper spot and leaf scorch | Incomplete | Cause confirmed | Crop stage, and any Gujarat record |
| Groundnut: Root-knot nematode | **Complete** | Conditions, stage and spread added from a Florida guide | Indian evidence for those three, and the species in Gujarat |

## Rosette

- The class name, ID and position are unchanged, so older results still work.
- The status stays `EXPERT_VERIFICATION_REQUIRED`. The entry gives no treatment or aphid advice.
- The message now reads: "Possible viral symptoms detected. This result is not a confirmed diagnosis for your region. Do not spray based only on this result. Please consult a qualified agricultural expert."
- Our sources are old. "Not recorded outside Africa" is what they say, not a current survey.

[Document 10](10_ROSETTE_LABEL_SAFETY.md) has the details.

## Sources

| Check | Result |
| --- | --- |
| Read in full | 50 of 67, including 1 that we rejected |
| Read only as an abstract or extract | 17 |
| Licence unclear | 4 sources: `SRC_PBND`, `SRC_ALT_G`, `SRC_RED_R`, `SRC_ANTH_IN`. Also 2 photo datasets used by V1 and V2 (document 02) |
| Non-commercial only | `SRC_IBE36`, ICRISAT's field guide |
| Rejected | `SRC_TNAU_GROUNDNUT_STEM_ROT_REJECTED`: its symptom text describes rust |
| Links | 56 of 67 opened in a last automated check. 7 refused our tool and 4 did not respond |

Links that failed the last check:

| Source | Result |
| --- | --- |
| `SRC_PARA_R`, `SRC_TSVG`, `SRC_ROS07`, `SRC_OKPMV` | Refuse automated access, as recorded |
| `SRC_CORY`, `SRC_STREP`, `SRC_KENYA` | Opened earlier the same day, then refused the last check |
| `SRC_SR_DGR`, `SRC_SR_2013`, `SRC_AFLA` | No response, as recorded |
| `SRC_NEM_G` | Opened earlier the same day, then no response |

We did not work around any refusal. A person should open these links in a browser.

## Limits of this audit

- **We are not plant pathologists.** We checked whether sources support the text, not whether the advice is right for a field.
- Four sources could not be opened again: `SRC_AFLA`, `SRC_SR_DGR`, `SRC_SR_2013` and `SRC_ROS07`. The claims that depend on them rest on our earlier reading. `SRC_AFLA` matters most, because the aflatoxin entry uses it.
- The 32 chemicals marked as registered were found again on the label list of 31 March 2024. We did not check whether that list is still current.
- We found shared wording by comparing texts. Two sources could still have a common origin in different words.
- Some gaps are filled with evidence from the United States. Each such claim is marked in the [evidence matrix](KNOWLEDGE_BASE_EVIDENCE_MATRIX.md).

## What is needed next

1. Name an expert reviewer and send them the [question list](KNOWLEDGE_BASE_EXPERT_REVIEW_QUEUE.md).
2. Settle the photo licence conflicts before commercial use.
3. Member 2 decides on the backend's own rosette text (document 12). We did not change it.

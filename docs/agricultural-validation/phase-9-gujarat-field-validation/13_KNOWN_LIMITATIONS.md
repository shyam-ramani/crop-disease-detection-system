# Phase 9 — Known limitations

For: the project lead, the AI team and future reviewers. Date: 27 December 2026.

**The most important limit: we have a method, not a result. No part of the system has been validated in Gujarat, and working software is not
agricultural evidence.**

## 1. What is missing before anything can be validated

| # | Missing | Effect today | Who can solve it |
| --- | --- | --- | --- |
| 1 | Permission to collect data | No farm may be visited | Institution, project lead |
| 2 | An approved consent form | No farmer may be asked to sign | Institution, lawyer |
| 3 | Named experts with checked qualification | 0 of 38 entries, 0 of 5 disease rules and 0 of 3 weather descriptions are reviewed | Project lead |
| 4 | A signed review policy | No review can count | Project lead |
| 5 | A login that proves who signed | No approval can count | Member 2, after the lead's yes |
| 6 | Photos and observations from Gujarat | 0 farms, 0 photos, 0 confirmed cases | Field team, after 1 to 5 |
| 7 | Calibrated sensors in fields | 0 real readings. Hardware is postponed | Later phase |
| 8 | Agreed limits for a good result | No model can pass | Project lead and experts |
| 9 | Answers on two licence conflicts (Ripon and Sasmal photos) | Commercial use of V1 and V2 is unclear | Dataset authors, lawyer |
| 10 | Likeness of plants on one farm | Every sample size is only an example | Pilot |

**Because of point 5, every signature is refused today, also a genuine one.** With real data, `photo-set`, `evaluate` and `risk-evidence` therefore
cannot give a result yet. This is intended.

## 2. What the software cannot know

| It cannot tell whether | Therefore |
| --- | --- |
| a consent form or a signature on paper is real | The data keeper compares the table with the paper |
| somebody really visited the farm and saw the plant | `provenance_ref` leads to the paper sheet. Somebody must look at it |
| a disease was really absent. A `0` is as good as the inspection | The survey records how many plants were inspected, and how they were chosen |
| an expert's decision is right | At least two independent experts, if the policy says so. Two experts can still be wrong together |
| an agreed limit makes sense | It only checks that a limit exists, was signed by two people and is older than the test |
| a farm code belongs to a new farm, or to an old one with a new number | The farm list on paper |
| a photo shows a face or a number plate | People look at every photo |
| a reviewer also collected the photos, wrote the text or knows the farmer | The project lead asks before naming an expert |

Anybody who can write to the private folder can change a table. A signed review is then noticed as changed. **Other rows, such as observations and
consent numbers, are not signed.** Access rights, a backup and a log must protect them. None of these is set up yet.

## 3. What the software cannot do yet

| Gap | Effect |
| --- | --- |
| The evaluation tool scores V1 only | V2 on field photos needs an extension |
| The evaluation tool refuses locked photos | The final test needs a small, approved change first |
| Answers in a returned blinded package are not copied into `expert_reviews.csv` | The data keeper does it by hand. The expert must still sign each answer |
| Two lists of experts: `expert_registry.csv` for photo labels, `reviewers.csv` for reviews | The same person must have the same code in both |
| Photos of other crops or without a plant are not observations | They go through the older photo tool. `evaluate` shows them apart, and their table does not record a place |
| Texts for reviewers are in English | Reviewers who prefer Gujarati need a checked translation |
| The tables were tested with invented rows only | The pilot will show what does not fit the real work |

## 4. The live service does not know about Phase 9

The AI service shows a knowledge base text to farmers if the entry itself says "approved", with a reviewer and a date. **It does not check a
signature, and it does not notice if the text was changed later.** Today no entry is approved, so nothing is shown.

Until this is changed, two rules protect farmers:

1. Nobody writes an approval into the knowledge base by hand.
2. `validate_kb.py` must report 0 errors. It compares every approval with the review tracker, but it cannot prove who signed.

A real protection would change the live service. That needs a decision by the project lead and is not part of this phase.

## 5. Statistics

- With few farms, intervals are too narrow or not reliable. Below 10 farm groups the program shows a warning. That number is our own rule.
- Farms that volunteer may be better kept than others.
- One season and a few districts say nothing about other seasons and districts.
- Small groups, for example one phone in one district, can show a problem. They cannot prove that there is none.
- A statistician has not checked the plan.

## 6. Models

- V1 and V2 were trained and tested on research photos from Bangladesh, Karnataka and West Bengal. **Their high scores say nothing certain about Gujarat.**
- The training records name no farms. "Works on new farms" cannot be claimed for V1 or V2, whatever a later test shows.
- **V1 has no protection against wrong crops, unknown diseases or photos without a plant.** Photos without a plant were never measured.
- The labels of leaf variegation, nutrition deficiency, combined leaf spot and rosette stay unclear. 30 cotton photos have two different labels.
- No limit, class or weight was changed. No model was trained.

## 7. Knowledge base and rules

- All 38 entries wait for their first expert. 19 of them have no evidence from Gujarat, and 18 hold a statement without a source.
- The review page counts sources. It cannot judge whether a text is right.
- No rule has a known duration, and no threshold for a disease risk exists. The program will never calculate one.
- An approved text would still not be shown to farmers without a further decision.

## 8. Computer and operation

- Tested on one Windows computer. **Linux and Docker were not tested.** The AI service has no Dockerfile yet.
- One person at a time should change the tables. There is no protection against two people saving at once.
- Encryption, backup, access rights and the access log do not exist yet.
- Nothing was deployed.

## 9. Older pages

Some older pages contain rules that no longer hold, such as spoken permission or sending experts a list with the answers. The
[audit](01_INITIAL_AUDIT.md#older-documents-that-must-not-be-followed) lists them. We did not change them.

# Phase 9 — Expert review protocol

For: the project lead, the experts and the data keeper. Date: 27 December 2026.

**Status: `POLICY_NOT_APPROVED`. No expert has been named or contacted. There are 0 reviews, and nothing is approved.**

This page says who may review, what a review must hold, and when it counts. It covers photos, knowledge base entries, risk rules and weather
descriptions. The daily steps are in the [expert workflow](../../agricultural-intelligence/expert-validation/EXPERT_VALIDATION_WORKFLOW.md) and
the [reviewer forms](../../agricultural-intelligence/expert-validation/REVIEWER_FORMS.md).

## 1. Who may review

**This is our proposal, not an official standard.** The project lead and the institution must confirm it.

| Role | Code | Proposed qualification | May judge |
| --- | --- | --- | --- |
| Plant pathologist | `plant_pathologist` | Degree in plant pathology and own work on diseases of the crop. For viruses a virologist, for nematodes a nematologist | Every question |
| Agricultural scientist | `agricultural_scientist` | Research degree in agronomy, soil science, plant nutrition or entomology, and own work on the crop | Crop, photo quality, place, causes and claims, weather, management |
| Crop specialist | `crop_specialist` | Degree in agriculture and own field work with the crop | Crop, healthy or diseased, photo quality, causes and claims |
| Extension expert | `extension_expert` | Advises farmers in Gujarat for a KVK, a university or the state | Crop, photo quality, place, management |
| Sensor or weather specialist | `sensor_specialist` | Degree in agricultural meteorology, instrumentation or a similar field, and own calibration work | Weather relationships only |

Every reviewer also needs:

- credentials that the project lead checked with the institution, with the date of the check
- a code such as `EXP_REV_01`. The name stays in an offline file
- a declared conflict of interest, or the word `none`
- own experience with the crop. Without it, a review of that crop does not count. Sensor specialists are the exception

We propose no minimum number of years. The project lead must decide on one, or say that none is needed.

## 2. What is reviewed

| Question | Code | Asked about |
| --- | --- | --- |
| Which disease or condition is it? | `disease_identity` | Photos, entries |
| Which crop is it? | `crop_identity` | Photos |
| Are the symptoms described correctly? | `symptom_correctness` | Entries |
| Does a model class mix several conditions? | `class_ambiguity` | Entries |
| Is the plant healthy? | `healthy_or_diseased` | Photos |
| Can the photo be judged at all? | `image_quality` | Photos |
| Is it true for Gujarat, and for which districts? | `geographic_applicability` | Entries |
| Are the cause, the crop stage and the other statements right, and right for this crop? | `agricultural_claim` | Entries |
| Is the link to weather or soil right? | `environmental_relationship` | Entries, risk rules, weather descriptions |
| Is the advice right and safe? | `management_guidance` | Entries |

**Proposed minimum:** `disease_identity` for a photo, six questions for an entry (disease, symptoms, claims, place, weather, management), and
`environmental_relationship` for a risk rule or a weather description. The other questions are open to every reviewer who sees a problem.

## 3. The six answers

| Answer | Meaning | What happens |
| --- | --- | --- |
| `PENDING_REVIEW` | No decision yet | Stays closed |
| `APPROVED` | Right as written, for the named place and version | Counts only if all rules of section 5 are met |
| `REJECTED` | Wrong | Holds it back at once |
| `NEEDS_REVISION` | Right only after a named change | Holds it back. After the change, a new review is needed |
| `CONFLICTING_OPINION` | Experts differ, or one expert finds that the evidence contradicts itself | Goes to section 8 |
| `INSUFFICIENT_INFORMATION` | Cannot be judged from this evidence | Holds it back. This is an honest and useful answer |

An empty answer is a missing decision, never an approval. The program never fills in an answer.

## 4. What a review records

One row in `expert_reviews.csv` is one answer of one person to one question. The full column list is in the [data schema](10_FIELD_DATA_SCHEMA.md).

| Needed | Column |
| --- | --- |
| Review number, reviewer | `review_id`, `reviewer_id` |
| Qualification | In `reviewers.csv`: `role`, `qualification`, `crops`, `area_known`, `credentials_status` |
| Time | `reviewed_at`, with time zone |
| Crop, disease or class | `subject_type`, `subject_id`, `crop`, `condition_label` |
| Place | `geographic_scope`: Gujarat, or named districts. **"India" says nothing about Gujarat** |
| Evidence | `evidence_reviewed`: photos, sources, field visit or laboratory report |
| Answer and reason | `category`, `decision`, `explanation` |
| Certainty | `certainty`: high, medium, low or not stated. This is a personal judgement, not a probability |
| Conflict of interest | `conflict_of_interest`, for this subject |
| Signature | `approval_reference`, given by the login system |
| Version | `material_version` and `material_sha256`, a checksum of exactly what the reviewer saw |
| End | `valid_until`, and `supersedes` if the review replaces an older one |

## 5. When an approval counts

All of these must be true. The program checks each one and names what is missing.

| Rule | Message if not |
| --- | --- |
| The review policy is signed by the project lead | `POLICY_NOT_APPROVED` |
| The reviewer is known, qualified and checked | `UNKNOWN_REVIEWER`, `MISSING_QUALIFICATION`, `CREDENTIALS_NOT_VERIFIED` |
| Role and crop fit the question | `ROLE_NOT_SUITABLE`, `CROP_NOT_COVERED` |
| No conflict of interest, if the policy says so | `CONFLICT_OF_INTEREST` |
| The text or photo has not changed since | `VERSION_MISMATCH` |
| It has an exact time in the past and has not expired | `INVALID_TIME`, `APPROVAL_EXPIRED` |
| A login system confirms that this person signed exactly this record | `NOT_AUTHENTICATED`, `SIGNED_BY_ANOTHER_PERSON`, `SIGNED_BY_A_PROGRAM`, `NOT_AUTHORISED` |
| Enough independent approvals cover every district concerned | `TOO_FEW_VALID_APPROVALS`, `SCOPE_MISMATCH` |
| Somebody has reviewed it, no review is still open, and no review has a problem in the table | `NOT_REVIEWED`, `REVIEW_STILL_OPEN`, `RECORD_HAS_PROBLEMS` |

**Doubts are treated more strictly than approvals.** A rejection holds a subject back even if its signature is missing.

An expert's oral opinion, an email or a tick in a table is a reason to look again. It is not an approval.

## 6. Who really signed?

A text file cannot answer this, because anybody could type a name into it. Only a login system can. **None is connected today, so the program accepts
no signature at all.** The [handoff to Member 2](12_MEMBER_2_INTEGRATION_HANDOFF.md) describes what is needed. We do not use substitutes, such as a
scanned signature or a shared password.

## 7. Review policy: six open decisions

Until all six are agreed and signed, nothing can be approved.

| Decision | Our proposal | Reason | Agreed? |
| --- | --- | --- | --- |
| Reviewers for each question | 2 | The project's labelling plan already suggests two, and the photo tool asks for two names. **This is not an agricultural standard** | No |
| Questions needed for each subject | Section 2 | One signature for a whole entry would hide which part was read | No |
| Roles for each question | Section 1 | People should judge what they know from own work | No |
| Conflict of interest | The approval does not count | The other option: it counts, and the conflict is shown | No |
| How long an approval lasts | **No proposal** | We found no basis for a number | No |
| Who settles a disagreement | A plant pathologist who has not reviewed the case | | No |

The form is [review_policy.json](../../../ml/field_validation/templates/review_policy.json). `init` puts a copy into every new dataset.

**Independence**

- Reviewers work apart. They do not see each other's answers, the collector's guess, the file name or the model's result.
- One person counts once for each question.
- A reviewer is not the collector, the data keeper or the author of the text.

**Conflict of interest** means, for example: work or funding from a pesticide, seed or sensor company in the last 3 years, own authorship of the
reviewed text, or a family or business tie to the farm. It is always declared, whatever the policy says.

**Workload.** With the proposed policy, each cotton expert answers 126 questions (21 entries × 6) and each groundnut expert 102 (17 × 6).

## 8. When experts differ

1. **Keep every opinion**, with its reason and its evidence. Nothing is averaged, and the majority does not win.
2. Look for simple causes first: different photos, another version, another crop or another place.
3. The experts may talk to each other. Whoever changes their mind writes a new review that replaces the old one. Both stay in the table.
4. If they still differ, one person who has not reviewed the case decides. This person sees all opinions and the evidence, but not the model's answer.
5. If this person cannot decide either: a **text** stays `CONFLICTING_OPINION` and is not shown to farmers. For a **photo**, the person may approve the label
   `unknown_unresolved`. The case is then settled as "nobody can name it", and the photo is never judged as right or wrong.

The program accepts a decision only from exactly one such person, and only if enough valid reviews exist to begin with. Otherwise it shows
`DISAGREEMENT_OPEN`, together with `ADJUDICATOR_NOT_INDEPENDENT` or `TOO_FEW_VALID_REVIEWS` if one of these is the reason.

The approval gates count every cotton and groundnut observation in the dataset. So each one needs a decision in the end, also the difficult ones. If all
experts answered `INSUFFICIENT_INFORMATION` for a photo, they close the case with a new review that approves `unknown_unresolved`.

**How agreement is measured**

| Case | Measure |
| --- | --- |
| Two experts, photo labels | Share of equal answers, and Cohen's kappa with an interval that respects farms |
| Two or more experts, not all photos seen by all | Krippendorff's alpha |
| Knowledge base texts | No number. Each difference is shown with its reasons |

We set no limit for "good" agreement. Kappa can be low although most answers agree, if almost all photos show the same disease.

### Reviewer disagreement report, 27 December 2026

| Reviews | Subjects with two or more reviews | Disagreements | Settled |
| ---: | ---: | ---: | ---: |
| 0 | 0 | 0 | 0 |

**No subject has two reviews, so nothing is known about agreement. This is not agreement.** The command below writes the real report later.

## 9. Commands

```powershell
$py = "ml\.venv\Scripts\python.exe"
# Empty rows for one expert, with the exact version to review
& $py -m ml.field_validation review-sheet --data-dir "D:\private\gujarat_field" --out "D:\private\reports" --reviewer EXP_REV_01 --subject kb_entry --crop cotton
# Every problem in the tables, and the reason why a review does not count
& $py -m ml.field_validation check --data-dir "D:\private\gujarat_field" --out "D:\private\reports"
# Where experts differ, with all opinions
& $py -m ml.field_validation disagreements --data-dir "D:\private\gujarat_field" --out "D:\private\reports"
```

Photos are reviewed blind, with the [existing package tool](../../agricultural-intelligence/expert-validation/EXPERT_VALIDATION_WORKFLOW.md#b-photo-labelling).
**Never send the key folder.**

## 10. Older trackers

The [question tracker](../../agricultural-intelligence/expert-validation/EXPERT_QUESTION_TRACKER.csv) stays the place for the 30 open questions. An
approval in the [entry tracker](../../agricultural-intelligence/expert-validation/KB_ENTRY_REVIEW_TRACKER.csv) does not count here.

**Do not write an approval into the knowledge base by hand.** The AI service trusts that entry and does not ask who signed. See
[known limitations](13_KNOWN_LIMITATIONS.md).

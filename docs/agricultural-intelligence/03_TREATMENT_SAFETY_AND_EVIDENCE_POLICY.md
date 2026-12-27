# 03. Treatment safety and evidence policy

How the knowledge base decides what counts as evidence, and what may be shown to a farmer.

## Rules

1. **No chemical is shown until an expert approves it.** Today none is approved, so the API returns no chemical.
2. **We store no doses.** Doses change with the product and label. After approval, the farmer is told to follow the current label.
3. **A chemical can be shown only if all of these are true:** it is on the official Indian label list for that crop and disease, an expert approved the entry, the product is marked for display, its label was checked in the last year (`label_checked_on`), and the photo result is at least 70% confident.
4. **Low confidence means no chemical.** The farmer is asked for a clearer photo or to see an expert. If no confidence is sent, the API treats the result as uncertain.
5. **Prediction and advice stay separate.** The knowledge API never runs a model. Prediction responses are unchanged except for rosette (rule 7).
6. **Antibiotics are excluded.** Streptomycin is covered by a government phase-out order whose final notification we could not confirm.
7. **An unverified label is never a diagnosis.** Rosette results carry `EXPERT_VERIFICATION_REQUIRED`, and that disease never gets a chemical, even after approval (document 10).

The 70% limit is the same as V1's low-confidence flag. That flag misses about half of V1's errors, so high confidence is not proof. This is another reason for expert approval.

## Evidence status

| Status | Meaning |
| --- | --- |
| `verified` | Every point is backed by at least two independent sources that we read in full. Pages that repeat each other count as one |
| `partially_verified` | At least one source, but not two for every point |
| `pending_expert_review` | General project guidance, or a chemical, that an expert must check |
| `not_available` | We found no usable source. The field is left empty |
| `not_applicable` | The topic does not apply to this problem |

`verified` means the sources agree. **It does not mean an expert approved it.** Expert approval is recorded separately with a name and date.

In version 1.2.0, 63 information fields are verified, 341 partly verified, 15 waiting for an expert, 181 empty and 8 not applicable.

Each entry also has one overall `review_status`:

| Status | Meaning |
| --- | --- |
| `DRAFT` | Being written |
| `INCOMPLETE` | A core topic is empty. The `gaps` list says which and why |
| `RESEARCH_VERIFIED` | Independent sources agree on the cause and main symptoms. **Not expert approval** |
| `EXPERT_REVIEW_REQUIRED` | Usable for review, but the evidence is thinner or the label is disputed |
| `EXPERT_APPROVED` | A named expert approved it on a recorded date. No entry has this |
| `REJECTED` | Must not be used |

The validator works the status out from the content, so nobody can set `RESEARCH_VERIFIED` or `EXPERT_APPROVED` by hand.

A point can also carry a `review_note`: a specific question for the expert, for example where sources disagree or the evidence is not from India.

## Text that farmers can see

The validator refuses a pesticide name, a dose or a spray timetable anywhere outside the hidden chemical list. Neem and biological products are described as what a source says, not as our advice, and every treatment response carries a `safety_notice` telling the farmer to ask an expert first.

## Chemicals stored for review

57 product entries are stored, all hidden.

| Label check | Entries | Meaning |
| --- | ---: | --- |
| `registered_crop_and_disease` | 32 | On the checked list for this crop and disease |
| `not_found_on_checked_label_list` | 16 | Recommended by a guide, but not on the list for this use. Treat as off-label |
| `label_wording_unclear` | 4 | The list's wording does not clearly match the disease |
| `not_checked` | 4 | Insecticide groups. Insecticide labels were not checked |
| `excluded` | 1 | Streptomycin |

The fungicide list is [the CIB&RC list dated 31 March 2024](https://ppqs.gov.in/sites/default/files/fungicides_31.03.2024.pdf). Registrations may have changed since, so an expert must check the current list.

## How the rules are enforced

- `ml/knowledge_base/validation/validate_kb.py` rejects doses, unapproved chemicals marked for display, registration claims without the label list, unknown sources, `verified` claims without two sources, and any chemical on a disease with a disputed label.
- `ai-service/app/services/knowledge.py` repeats the display checks each time it answers.
- Tests cover both.

## Approving an entry

1. The expert reads the entry and its sources and corrects the file.
2. Set `expert_review` to `approved`, with the reviewer and date.
3. Set `show_to_farmer` to `true` only for products whose current label they checked.
4. Raise `kb_version` in both `index.json` and `sources.json`.
5. Run the validator and tests, then review the change as usual.

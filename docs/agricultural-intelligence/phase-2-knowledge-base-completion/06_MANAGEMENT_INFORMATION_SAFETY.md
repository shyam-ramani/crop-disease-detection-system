# 6. Safety of management information

For the project lead, Member 2 and expert reviewers. Version 1.3.0, 26 December 2026.

**No chemical, dose or product can reach a farmer through the new farmer view, and no chemical is returned by any knowledge path.** All 38 entries are marked `NOT_APPROVED_FOR_FARMER_DISPLAY`.

The rules are in the [safety policy](../03_TREATMENT_SAFETY_AND_EVIDENCE_POLICY.md). This document gives only the new findings.

## What is stored and who can see it

| Information | Stored | Returned by the API | In the farmer view |
| --- | --- | --- | --- |
| Chemical names | 57, in 23 entries | Never, until approved | Never |
| Doses and spray timetables | None | None | None |
| Neem or biological advice | 19 entries | Yes, with a safety notice | Never |
| Cultural steps | 37 entries | Yes, with a safety notice | Only after approval |
| Points with an open question | 43 | Yes, with the question | Never |

**Member 2: show farmers only the `/farmer` path.** The other paths are for the backend and reviewers.

## Stored chemicals

| Status on the government list of 31 March 2024 | Count |
| --- | ---: |
| Listed for this crop and disease | 32 |
| Not on the list | 16 |
| Wording unclear | 4 |
| Not checked | 4 |
| Excluded (streptomycin, an antibiotic) | 1 |

The list is about 21 months old, so even the 32 are **not** confirmed as current. Rules change, and a product may have lost its approval.

## What must happen before a product is shown

All of these must be true. The validator and the service check them separately.

1. An expert approved the entry, with a name, a date and a signed record in the tracker.
2. The product is on the official list for that crop and disease.
3. The label was checked in the last year (`label_checked_on`). This is new.
4. The product is marked for display.
5. The disease label is not disputed.
6. The photo result is at least 70 percent confident.

## Changes in this version

| Change | Why |
| --- | --- |
| Farmer view added | Before, an app had to decide for itself which text was safe |
| Label check date required | An approval alone could have released an old label |
| Pesticide and dose check covers all served text, including notes and gaps | Before, it covered only advice fields |
| Longer list of pesticide names | A test compares it with the stored products |
| Approval needs a signed tracker row | A typed "approved" is no longer enough |

## Remaining risks

| Risk | What to do |
| --- | --- |
| An approval does not lapse by itself if the text changes later | Follow the workflow: each approval names the version read. An automatic check could be added |
| The pesticide check uses a list of names | A brand name or a new product could be missed. A person must still read new text |
| The backend has its own advice text | Not part of this work. See the [backend notes](../12_BACKEND_INTEGRATION_READINESS.md) |
| An expert may reject advice we now store | Nothing is shown before then |

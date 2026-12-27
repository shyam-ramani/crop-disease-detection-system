# Phase 9 — Consent and data governance

For: the project lead, the institution, a legal adviser, collectors and the data keeper. Date: 27 December 2026.

**Status: no consent form is approved, and no permission exists. Therefore no farmer data may be collected.**

This is not legal advice, and we do not claim that any page or form meets the law. This page brings the rules together and says what the software
checks. The details stay in the documents that it links to.

## 1. The rules in one table

| Topic | Rule | Details | State |
| --- | --- | --- | --- |
| Farmer consent | Written, in Gujarati or English, before the first photo. Only an adult who owns or works the land | [Form 1.2](../../agricultural-intelligence/field-collection/FARMER_CONSENT_FORM.md) | Draft |
| Photographer consent | The photographer signs too, because they took the photo | [Agreement](../../agricultural-intelligence/field-collection/COLLECTOR_AGREEMENT.md) | Draft |
| Expert permission | Labels and comments are the expert's work. Each use needs an own yes | [Form 1](../../agricultural-intelligence/expert-validation/REVIEWER_FORMS.md) | Draft |
| Intended use | Said before signing: research today, a product is possible later, none is approved | [Commercial use](../../agricultural-intelligence/phase-3-approvals/COMMERCIAL_USE_AND_PERMISSIONS.md) | Decided |
| Training a model | A separate yes. Permission to test is not permission to train | Section 2 | Draft |
| Research or commercial | Three separate steps: research, developing a product, selling it | [Acceptance policy](../../agricultural-intelligence/commercial-readiness/04_COMMERCIAL_DATA_ACCEPTANCE_POLICY.md) | Draft |
| Storage and retention | Encrypted, outside Git, with a backup. Proposed: photos 3 years, expert packages 30 days | [Data protection](../../agricultural-intelligence/phase-3-approvals/DATA_PROTECTION_REQUIREMENTS.md) | Not approved |
| Access | Only named people, each only for their task | Section 5 | Not set up |
| Withdrawal | At any time, without a reason | Section 4 | One legal question is open |
| De-identification | Codes in place of names. The data are coded, **not anonymous** | Section 6 | Built into the tables |
| Photo metadata | Location off. Experts get copies without camera data | Section 6 | Built into the tool |
| Location privacy | District in reports, never coordinates | Section 6 | Built into the tables |
| Sharing | Nothing is shared without a yes for sharing, a licence choice and the lead's decision | [Consent requirements](../../agricultural-intelligence/field-collection/CONSENT_AND_DATA_USE_REQUIREMENTS.md) | Draft |

## 2. One yes does not include the next

| The farmer agrees to | We may | We may not |
| --- | --- | --- |
| A photo of the crop | Take it and keep it for the study | Assume any of the uses below |
| Testing a model (`testing_only`) | Measure how well a model works | Train with it |
| Training a model (`training`) | Also train a research model | Build a product with it |
| Developing a product (`product_development`) | Also build and test a product | Sell it |
| Selling a product (`commercial_deployment`) | Also use it in a product that is sold | Publish the photo |
| Publishing (`training_and_sharing`) | Publish it under the licence on the form | Publish names or places |

**Consent to photograph a crop is never permission to train a commercial model.** An empty box means no. The first rows describe `image_permission`
and `commercial_use` in the photo tables.

Farmers must hear before they sign that a trained model cannot forget a photo, and that a published photo cannot be called back.

## 3. What the software checks

| Check | Where |
| --- | --- |
| Every observation names the number of a signed form | `consent_ref`. Missing or different from the farm table: `missing_consent` |
| The farm's consent is verified, and older than the visit or the first sensor value | `missing_consent` |
| Withdrawn farms are reported in observations, field surveys and sensor histories | `consent_withdrawn` |
| A photo never has a wider permission than its farm | `field_dataset.py check` |
| Phone numbers, email addresses, Aadhaar numbers and coordinates in free text | `personal_data` |
| Real data and their reports stay outside Git | The commands refuse the folder |

**The software cannot check** whether a signature is real, whether the farmer understood the form, or whether a photo shows a face. People must.

## 4. When a farmer withdraws

1. On the same day, write the date in `withdrawal_date` in `farm_registry.csv`.
2. Run `check`. It lists the observations, surveys and sensor histories of this farm. No result is calculated while they are there.
3. Delete the photos, and every row with this farm code in the photo tables, `observations.csv`, `field_surveys.csv` and `environment_readings.csv`.
   Then the backups and the expert packages. Our target is 7 days.
4. Write the deletion into the log, with the farm code and the date but no name.
5. Results that used the data are calculated again without them. Older reports get a note.
6. A model that has already learned from the photos cannot forget them. Tell the farmer honestly, and leave the photos out of the next model.

**Open legal question:** one rule asks to delete after a withdrawal, another may ask to keep some records for a year. A lawyer must answer this first.
See [questions 6 to 11](../../agricultural-intelligence/phase-3-approvals/DATA_PROTECTION_REQUIREMENTS.md#questions-for-a-lawyer). This also covers
expert reviews of a deleted photo.

## 5. Who may see what

Proposal, not approved:

| Role | Signed forms and names | Photos and tables | Key of the blinded packages | Reviews |
| --- | --- | --- | --- | --- |
| Project lead | Yes | Yes | No | Yes |
| Data keeper | Yes | Yes | Yes | Yes |
| Collector | Own visits | Own visits | No | No |
| Expert | No | Own package only | **Never** | Own answers, until all are in |
| Developer | No | Only if named | No | Results only |

- Access ends on the day a person leaves the project.
- Every access to forms and photos is logged. **This log does not exist yet.**
- One person holds the key of the blinded packages. This person is not an expert in the review.

## 6. Keeping people unrecognisable

| Data | Rule |
| --- | --- |
| Farm, farmer, collector, expert | A code. The list of names is on paper or in a separate encrypted file |
| Place | Reports name the district. Taluka and village code stay in the private tables |
| Coordinates | Not in any table of this dataset. If the farm app stores them, access is limited there, and they are never exported |
| Photo file | The original stays unchanged and private. Copies for experts are saved again without camera data |
| `provenance_ref` | A sheet or file number, never a name |
| Reports | No farm code outside the team. If a district has only a few farms, name the region |

A farm code can still be matched to a person through the signed form. **Do not call the data anonymous.**

## 7. Gate 1: what must be true before collecting or using data

The [approval gates](14_FINAL_PHASE9_REPORT.md#the-five-gates) hold these five items. All are open.

| Item | Who decides |
| --- | --- |
| Permission to collect in the named districts | Institution and project lead |
| Signed consent of every farm | Farmers |
| Permission to use every photo for the test | Farmers and photographers |
| Whether photos may be used for training, and which ones | Farmers, photographers, project lead |
| Answers on the two licence conflicts of the older photo sets | Dataset authors and a lawyer |

## 8. Decisions we need

1. Who approves the form, and who is the contact person on it?
2. How long are photos, tables, forms and logs kept?
3. Who is the data keeper?
4. From how many farms on may a district be named in a report?
5. Which licence, if photos are ever published?

# Consent and data-use requirements

For the project lead, collectors and whoever approves the project at the institution. This is not legal advice.

**Nothing may be collected until the institution approves the consent form.** The form in this folder is marked DRAFT / NOT APPROVED. The [consent review package](../phase-3-approvals/CONSENT_REVIEW_PACKAGE.md) lists what reviewers must check.

**The project may become a commercial product in the future.** No commercial use has been approved. Farmers must hear both facts before they sign. See [commercial use and permissions](../phase-3-approvals/COMMERCIAL_USE_AND_PERMISSIONS.md).

## The rules

1. **Ask before taking any photo.** Explain in the farmer's language, and give them a copy.
2. **Ask for each use separately.** Research, training, developing a product, selling a product and publishing are five separate questions.
3. **Only an adult who owns or works the land may consent.**
4. **A farmer can say no, or stop later,** without losing any service.
5. **Keep names apart from photos.** The tables hold only codes.
6. **The photographer must agree too,** because they took the photo.

## Separate permissions

| `image_permission` | Allows | Does not allow |
| --- | --- | --- |
| `testing_only` | Research: measuring how well a model works | Training, sharing |
| `training` | The above, and training a model | Giving the photos to others |
| `training_and_sharing` | The above, and publishing the photos under the licence named on the form | Publishing names or locations |

| `commercial_use` | Meaning |
| --- | --- |
| `none` | Research use only, whatever `image_permission` says |
| `product_development` | May help to build and test a product, but not to sell one |
| `commercial_deployment` | A product that learned from it may also be sold |

- The farm table stores the most the farmer allowed. A photo can have less, never more.
- An empty or unclear answer means no.
- The consent form in the older kit covers testing and research sharing only. **Photos collected with it are `testing_only`, with `commercial_use` set to `none`.** Its checklist tells farmers that the use is "not commercial sale", so those photos can never be used commercially without a new consent. For anything more, ask the farmer to sign the new form.

## What is recorded

| Record | Where |
| --- | --- |
| Signed form with name and contact | Paper or an encrypted file, away from the photos |
| Form number, version, date, permission and commercial use | `farm_registry.csv` |
| Consent status and permission | `image_metadata.csv`, for each photo |
| Photographer's agreement | `collector_registry.csv` |

The checking tool refuses a photo if any of these is missing, if the photo is older than the consent, or if the permission is wider than the farmer gave.

## If a farmer withdraws

1. Write the date in `withdrawal_date`. The checking tool then reports every photo from that farm.
2. Stop using the photos at once. Within 7 days, delete the photos, rows, backups and expert packages. Seven days is a project target. **A lawyer must first settle one conflict:** a rule that starts in May 2027 also asks for some personal data and logs to be kept for at least one year. See [data protection](../phase-3-approvals/DATA_PROTECTION_REQUIREMENTS.md).
3. Leave the photos out of every later version. An older frozen version will show them as missing, which is correct.
4. If a model was already trained on them, tell the farmer honestly that it cannot forget them. Leave them out of the next model.
5. Photos already published under an open licence cannot be called back. Say this **before** the farmer signs.

## India's data protection law

Most duties start on 13 May 2027, before the proposed main season. **There is no blanket exemption for research.** The [data protection page](../phase-3-approvals/DATA_PROTECTION_REQUIREMENTS.md) lists the dates, the duties and the questions for a lawyer. We follow the new rules from the first visit.

## Safeguards

- Turn off location in the camera app. The tool warns if a photo still holds GPS data.
- Keep originals unchanged and private. Share only copies made by the review tool, which removes the camera data.
- Use an encrypted disk, and give access only to people who need it.
- Never put photos, forms or filled tables in Git or in a chat app.
- Do not collect Aadhaar numbers at all.

## Decisions the project lead must make

- [ ] Who approves the form, and on what date
- [ ] The contact person and phone number on the form
- [x] Whether a commercial product is possible. **Yes, in the future** (project lead, December 2026). No commercial use is approved
- [ ] Who would own or sell such a product
- [ ] The licence, if photos will be published
- [ ] How long photos and forms are kept
- [ ] Whether farmers receive anything in return

# Phase 10 — Security and trust boundary

For: the project lead, Member 1 and Member 2. Date: 27 December 2026.

**The AI service believes every caller. It checks the form of a request, not who sends it. So it must not be reachable by anybody except the backend.
Today nothing in the software makes sure of that.**

This is a review of the code, not a penetration test. No login was built and no file of Member 2 was changed.

## 1. Who may call what

| Path | May call | Protected by today |
| --- | --- | --- |
| Backend, all routes except health, sign-up and login | Signed-in user | Login token |
| AI service: prediction, advice, readings, risk | **Only the backend** | **Nothing** |
| AI service: `/v1/knowledge` | Only the backend. Except for the section `farmer`, the texts are for reviewers | Nothing |
| AI service: `/health`, `/ready` | Backend and monitoring | Nothing. They show no secret |
| AI service: `/metrics`, `/models`, `/docs`, `/openapi.json` | Monitoring and developers | Nothing. They show versions, classes and limits |

The start command in the README and in the backend's deployment guide listens on all network addresses (`0.0.0.0`). On a shared network, every
device can then reach the service.

## 2. Questions and answers

| Question | Answer |
| --- | --- |
| Does only the backend call the internal paths? | It is planned so, but not enforced. The key `X-API-Key` from the backend is ignored; [a test](../../../ai-service/tests/test_integration_readiness.py) shows this |
| Are values from the app trusted wrongly? | **Yes, in the backend:** `POST /api/v1/intelligence/assess` takes disease and confidence from the caller and answers with "VERIFIED" advice. The upload and prediction path does not have this problem |
| Are prediction IDs checked? | Backend: yes, form and owner. AI service: only the form, because it stores nothing |
| Does the backend check who owns the farm? | Yes, for farm, crop and photo. Exceptions: `ADMIN` may use all, and `AGRONOMIST` may read all |
| Can user input change the disease? | Not in the prediction. The crop name chooses the model, so a wrong choice gives a wrong disease |
| Do logs hold personal data? | AI service: no user, farm, device or file name. Backend: no body, no password. It logs the path, which can hold record IDs |
| Where are photos stored? | Backend, in a private folder, by user ID. The AI service stores none |
| Are uploads checked? | Both sides check the real content. The AI service also stops pictures that would grow too large |
| Can an approval be forged? | **Not by a request.** Unknown fields are refused. But whoever can change the knowledge base file, or the disease table of the backend, can write "approved" |
| Are internal paths open to the public? | Not through the web server; it forwards only `/api/` to the backend. Direct access to port 8000 is open if the network allows it |

## 3. What may be believed

| Information | Believe it if | Never |
| --- | --- | --- |
| Disease, status, confidence | It comes from the stored AI answer | If the app sends it |
| Farm, crop, place | It comes from the database, after the owner check | If a device sends it |
| Reading | It comes from a known device, with its origin | If the origin is missing |
| **Expert approval** | A login system confirms person, right and exact text | **From a text, a name, a tick or a file** |
| Admission of a photo model | Checksum equals the approved list | From the file name |

**An approval in a file is not proof.** Today no entry is approved, so nothing is shown and no harm can come from this. Before the first approval, the
check must be built. The proposal is in [Phase 9](../../agricultural-validation/phase-9-gujarat-field-validation/12_MEMBER_2_INTEGRATION_HANDOFF.md#3-main-contract-confirming-a-signature).

In the backend this is different: its table already says `isVerified: true` with the name of a website. **That is not an expert approval.**

## 4. Weak points by importance

| # | Weak point | Possible harm | Who | Needs |
| --- | --- | --- | --- | --- |
| S1 | "Verified" advice without an expert, also from made-up values | A farmer trusts unapproved text | Member 2 | Decisions 1 and 3 |
| S2 | No key check in the AI service | Strangers use or overload it | Member 1 checks, Member 2 sends | Decision 2 |
| S3 | `AGRONOMIST` can open every farm, photo and profile, with phone number and coordinates | Loss of privacy | Member 2 | Project lead |
| S4 | Compose has default passwords and default token secrets. The length check accepts them, also in production | Forged logins if nobody replaces them | Member 2 | – |
| S5 | Compose uses made-up predictions by default | Invented results look real | Member 2 | – |
| S6 | Uploaded photos keep camera data, which can include the place | Shows where a farm is | Member 2 | – |
| S7 | Each photo needs the processor for a moment, and the AI service has no limit for the number of calls. The backend allows 100 calls in 15 minutes for each address | Slow answers for all | Both | Performance limits |
| S8 | No record of who saw or changed what | Nobody can clear up misuse | Member 2 | Project lead |

## 5. Controls that Member 2 needs to build or confirm

| # | Control | Ready when |
| --- | --- | --- |
| 1 | AI service in a private network, no public port | A call from outside gets no answer |
| 2 | Send the agreed proof with every call. Keep it in the environment, never in Git | A wrong key gives `401`, after Member 1 built the check |
| 3 | Take prediction values only from the database, by ID and owner | Another user's ID gives `403` |
| 4 | Remove or limit `/intelligence/assess`, or base it on a stored prediction | Made-up values give no advice |
| 5 | Show "expert approved" only with a confirmed approval | The website name is no longer shown as approval |
| 6 | Take farm and crop of a reading from the device record | A device cannot write into another farm |
| 7 | Limit the calls for each user, not only for each address | One user cannot block others |
| 8 | Remove camera data from photos before storage or display | Downloaded photo has no place data |
| 9 | Give reviewers their own role with little access | Reviewer sees no phone number and no model answer |
| 10 | Stop the start in production if default secrets are used | The start fails with a clear text |

## 6. What the AI service already does

- Accepts a model file only if its checksum is right, and loads it in a way that runs no foreign code
- Refuses paths outside the model folder and everything marked as experimental
- Refuses unknown fields and never repeats what was sent
- Hides internal errors from the caller
- Checks advice against the approved text word by word before it leaves
- Keeps the disputed rosette label back, even if the knowledge base is missing

## 7. Not checked

A running installation in a network, encryption, the operating system, known weaknesses of installed packages, and the backend under attack.

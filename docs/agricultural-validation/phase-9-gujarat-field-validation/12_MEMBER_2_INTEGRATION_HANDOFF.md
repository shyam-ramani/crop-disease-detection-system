# Phase 9 — Handoff to Member 2

For: Member 2 (backend, app and database), and the project lead, who decides on it. Date: 27 December 2026.

**Status: a list of needs, not a request to build. Please start nothing before the project lead has approved this page. We read your code and changed
none of your files.**

## 1. In short

A review or an approval counts only if we know who gave it. A text file cannot prove that; a login can. **The login is the most important need: without it,
nothing in Phase 9 can ever become approved.**

| # | Need | Backend today | What is missing |
| --- | --- | --- | --- |
| 1 | Experts who are known persons | Login with email and password | A record that the project lead checked this person's qualification |
| 2 | Reviewer roles | `FARMER`, `AGRONOMIST`, `ADMIN` | Five expert roles, and a way to give a role to an account |
| 3 | Right to approve | `authorize()` exists, but no route uses it | Rights for each kind of decision (section 3) |
| 4 | Farm and field data | `Farm`, `Crop` | Fields inside a farm, plants, visits, growth stage |
| 5 | State and district | Free text and exact coordinates | Two columns with fixed values |
| 6 | Consent reference | None | Number of the signed form, and what it allows |
| 7 | Safe photo storage | Local folder or S3; a SHA-256 checksum is stored | Encryption, limited access, copies without camera data |
| 8 | Raw sensor history | Value and time | Arrival time, type, calibration, origin |
| 9 | Access control | Owner, agronomist, admin | Access by task, not by role alone |
| 10 | Audit log | None | Who saw or changed what, and when |
| 11 | Review history | None | All reviews, also replaced ones |
| 12 | Versions of approvals | None | What exactly was approved, and until when |

## 2. Three things to know before any field work

| Finding | Why it matters | Until it is solved |
| --- | --- | --- |
| **An `AGRONOMIST` account can open every farm, photo, prediction and user profile by its ID.** This includes name, phone number, exact coordinates and the model's answer | A reviewer must not see the farmer's identity, and must not see the model's answer before the review | Give no reviewer this role. Reviews stay in the [blinded packages](../../agricultural-intelligence/expert-validation/EXPERT_VALIDATION_WORKFLOW.md#b-photo-labelling) |
| **Deleting a farm also deletes its devices, sensors and all readings** | Whoever deletes a farm in the app also removes the sensor history of a study | Keep study data in a separate, private folder |
| **Uploaded photos keep their camera data**, which may include the location | A photo could show where the farm is | Field photos do not go through the app |

Places in your code: `user.service.ts` (`getUserProfileById`), `storage.service.ts` (`assertImageAccess`, `uploadCropImage`), `schema.prisma` (`onDelete: Cascade`).

## 3. Main contract: confirming a signature

Our program holds one record, for example one review. It asks your login system one question: **did this person sign exactly this record?**

```text
GET /api/v1/approvals/{reference}?record_sha256={64 characters}
```

| Answer | Meaning |
| --- | --- |
| `200` | `{"person_id": "EXP_REV_01", "is_person": true, "may": ["expert_review"]}` |
| `404` | Unknown reference, **another checksum**, or the signature was withdrawn. The same answer for all three |
| `401`, `403` | Our program has no access |

The path is a proposal. Our side is one small class with one function, `confirm(reference, record_sha256)`, in
[identity.py](../../../ml/field_validation/expert_review/identity.py). Any answer other than a clear yes counts as no. We will write the connection
when your endpoint exists.

**Rules**

1. A person signs after logging in, and enters the password again for each signing session.
2. The server creates the reference. Nobody can choose or guess it, and it belongs to one record.
3. One changed letter gives another checksum, so the old signature no longer fits. The person signs again.
4. `is_person` is `false` for programs, test accounts and shared accounts. We refuse these.
5. `person_id` is the project code. No name or email leaves your system.
6. `may` holds the rights **at the time of signing**. If a right turns out to be wrong, withdraw the signature.
7. No program may sign, and no default may be "approved".

**Checksum.** SHA-256 of the record as JSON in UTF-8: all fields except `approval_reference`, keys sorted, no spaces, letters not escaped. Values
have no spaces at the start or end, and empty cells are `""`. The review policy also holds whole numbers, lists and `null`. This example gives the same
result in Python and in Node:

```text
{"explanation":"पान पर धब्बा","review_id":"REV_SYN_0001","reviewer_id":"EXP_REV_01","valid_until":""}
83c097b9516654ed81391cc77ed25fb85cb1a01e38eac02fbd99d86325fd950c
```

**What is signed, and which right it needs**

| Record | Right |
| --- | --- |
| One row of `expert_reviews.csv` (20 columns) | `expert_review` |
| The review policy | `review_policy` |
| The agreed limits | `limits_project_lead` and `limits_expert`, two different persons |
| One item of a gate, together with the model, the place and the checksum of the results | `gate_1_permissions`, `gate_2_experts`, `gate_3_model`, `gate_4_field`, `gate_5_project` |

The person who signs gate 3 must not sign gate 5. Our program checks this too.

## 4. Review screen

| The reviewer sees | The reviewer never sees |
| --- | --- |
| The photo without camera data, under a random number | File name, folder, farm code, farmer, village, coordinates |
| Crop stage, plant part and district, if the lead agrees | The collector's guess |
| For a text: the exact version, with its sources | The model's name, answer or confidence |
| The ten questions, six answers and a field for the reason | Answers of other reviewers, until all are in |

- No answer is chosen in advance. An empty answer is stored as `PENDING_REVIEW`.
- Record `material_version` and `material_sha256` of exactly what was shown.
- "I cannot judge this" must be as easy to choose as an approval.
- A correction is a new review with `supersedes`. The old one stays.
- A person who settles a disagreement sees all opinions, but not the model's answer.

## 5. Farm, field and consent

Exact columns and allowed values are in the [data schema](10_FIELD_DATA_SCHEMA.md).

| Field | Notes |
| --- | --- |
| `state`, `district` | Chosen from a list, never worked out from coordinates or guessed. We use 34 districts of Gujarat, as of December 2026 |
| `farm_group_id` | Farms with one owner, a shared boundary or shared seed |
| `field_id` | One farm can have several fields |
| `plant_id`, `visit_id`, `growth_stage` | At the time of the photo, not from today's crop record |
| `consent_ref`, form version, date, date of withdrawal | The signed form itself stays outside the app |
| `image_permission`, `commercial_use` | Separate answers. Empty means no |
| `observer_role`, `capture_method`, device model | A role, not a name |
| `data_origin` | Real or test. Never mixed |

- A photo that a farmer uploads for a diagnosis is **not** field data and is not allowed for training. It lacks consent, a confirmed label and a plan.
- After a withdrawal, the server lists everything that belongs to this farm: photos, copies, exports and backups.
- Coordinates stay in your database, only for the owner. They are not part of any export.

## 6. Photo storage

| Need | Detail |
| --- | --- |
| Original | Never changed. Private. `original_sha256` is checked when it is read again |
| Copy for review | Saved again without camera data, under a random number |
| Links | Short-lived, for one person. No public address |
| Encryption | In transit and in storage |
| Deletion | Also removes copies and backups, within the agreed time |

## 7. Raw sensor history

One row for each value of each sensor, as in `environment_readings.csv`:

| Column | Today | Needed |
| --- | --- | --- |
| `value`, `unit` | Stored. `value` is required, so "sensor gave nothing" cannot be stored | Allow empty |
| `measured_at` | `recordedAt`, which defaults to "now" | Always from the device, with time zone |
| `received_at` | Missing | Add |
| `measurement_type`, `calibration_status`, `calibration_ref` | Missing | Add. Keep the state **at that time**, not only the present one |
| `data_origin` | Missing | Add. Simulated data are never exported as real |

- Keep raw values. No averages, no filling of gaps, no deletion of odd values.
- Keep the history if a device is replaced or a farm is removed from the app, as far as the consent allows.
- Export for one field and a period, sorted by time.

More about telemetry: [Phase 6](../../agricultural-intelligence/phase-6-environmental-intelligence/08_MEMBER_2_INTEGRATION_HANDOFF.md) and
[Phase 7](../../agricultural-intelligence/phase-7-disease-risk-scoring/08_MEMBER_2_INTEGRATION_HANDOFF.md).

## 8. Access and audit log

The [access table](04_CONSENT_AND_DATA_GOVERNANCE.md#5-who-may-see-what) shows who may see what.

| Logged event | Kept with it |
| --- | --- |
| Login, failed login, new or removed right | Person code, time, who gave the right |
| Photo, form or farm record opened or exported | Person code, time, purpose |
| Review started, signed, replaced or withdrawn | Reference, checksum, time |
| Consent recorded or withdrawn, data deleted | Farm code, time. No name |

- The log can only grow. Nobody can edit it, also not an admin.
- It holds no passwords, tokens, names or photos.
- How long it is kept is a legal question.

## 9. API proposals

| Call | Who | Purpose |
| --- | --- | --- |
| `GET /api/v1/reviews/assigned` | Reviewer | Own open questions, blinded |
| `POST /api/v1/reviews` | Reviewer | Store and sign one answer. Returns `approval_reference` |
| `GET /api/v1/approvals/{reference}` | Our program | Section 3 |
| `DELETE /api/v1/approvals/{reference}` | Reviewer, project lead | Withdraw. The record stays, the signature ends |
| `GET /api/v1/validation/export?table=...` | Data keeper | The tables of the data schema, as CSV |
| `GET /api/v1/farms/{id}/readings?from=...&to=...` | Data keeper | Raw history |

Errors should use your usual format. Limit the number of requests on every call.

## 10. What must not be built

- A button or job that approves something by itself, for example after two answers
- A switch that shows a knowledge base text to farmers as soon as a review is `APPROVED`. That needs its own decision
- A link from an approval to a deployment, or to `MODEL_VERSION=v2`
- Risk levels, alarms or thresholds from this data

## 11. Ready when

| # | Test | Passes if |
| --- | --- | --- |
| 1 | The checksum example of section 3 | Same 64 characters |
| 2 | A signed review, then one changed letter | `404` |
| 3 | Test account or program signs | `is_person` is `false` |
| 4 | Reviewer opens another reviewer's answer, a farm or a prediction | `403` |
| 5 | Approval without the right, or after it was withdrawn | Not accepted |
| 6 | A review is corrected | Both rows exist |
| 7 | Farm withdraws consent | Export no longer holds it, log shows the event |
| 8 | Export, then `python -m ml.field_validation check` | 0 problems |

## 12. Decisions for the project lead

1. Shall this be built at all, and when? Field work with paper forms and blinded packages does not need it. **Approvals do.**
2. Who checks the qualification of an expert, and enters it?
3. Do experts get accounts in the farmer app, or a separate small review page? We suggest a separate one, because of the finding in section 2.
4. Where are study data stored, and who pays for the storage? Nothing was ordered.

## 13. Older handoffs that still count

| Topic | Page |
| --- | --- |
| Show a disease name only if `prediction_status` is `ACCEPTED`. **Still the most urgent point for farmers** | [V1 risk containment](../../ai-reliability/v1-risk-containment/07_MEMBER2_INTEGRATION_HANDOFF.md) |
| Advice only after an approval | [Phase 5](../../agricultural-intelligence/phase-5-recommendation-engine/08_MEMBER_2_INTEGRATION_HANDOFF.md) |
| Package of an approved model | [Phase 8](../../mlops/phase-8-training-pipeline/12_MEMBER_2_INTEGRATION_HANDOFF.md) |

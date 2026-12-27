# Phase 3 completion report: approvals and expert trial preparation

For the project team. 26 December 2026, branch `phase-2-field-validation`, uncommitted.

**The preparation is complete. Nothing has been approved, sent or collected.** No institution, farmer, expert or laboratory has been contacted, and no field photo exists. No knowledge base entry is expert approved.

> **Updated on 26 December 2026.** The project lead decided that Smart Crop Health may become a commercial product in the future. This is not an approval. The [change report](COMMERCIAL_USE_CHANGE_REPORT.md) lists what changed. The test counts below are the latest.

## Documents

| Need | Document |
| --- | --- |
| Institutional approval | [Approval request](INSTITUTIONAL_APPROVAL_REQUEST.md) |
| Experts | [Invitation package](EXPERT_INVITATION_PACKAGE.md) |
| Practice review | [Blinded trial package](BLINDED_EXPERT_TRIAL_PACKAGE.md) |
| Consent | [Review package](CONSENT_REVIEW_PACKAGE.md), with [English](CONSENT_FORM_REVIEW_COPY_ENGLISH.md) and [Gujarati](CONSENT_FORM_REVIEW_COPY_GUJARATI.md) review copies |
| Pilot | [Two-farm readiness plan](TWO_FARM_PILOT_READINESS_PLAN.md) |
| Laboratory | [Collaboration requirements](LABORATORY_COLLABORATION_REQUIREMENTS.md) |
| Disease classes | [Classification audit](DISEASE_CLASSIFICATION_AUDIT.md) |
| Commercial use | [Permissions](COMMERCIAL_USE_AND_PERMISSIONS.md) and [change report](COMMERCIAL_USE_CHANGE_REPORT.md) |
| Law and data | [Data protection requirements](DATA_PROTECTION_REQUIREMENTS.md) |

## Results

| Topic | Result |
| --- | --- |
| Grey mildew | Already under cotton everywhere in our data. Only a note in the plan changed. No class was renamed or remapped |
| Bud necrosis | "Suspected" from a photo; "confirmed" only from a complete laboratory record for the same plant. The tool enforces this |
| Consent form | Version 1.2, marked DRAFT / NOT APPROVED. Research, training, developing a product, selling a product and publishing are separate |
| Trial package | 20 public photos, 10 for each crop, for two experts. Stored outside Git, with the key in a separate folder |
| Licences | Photos come only from two datasets that state CC BY 4.0 without a conflict. Two other datasets were left out |
| Data protection | Most duties start on 13 May 2027. There is no blanket research exemption |

## Changes to earlier work

| File | Change |
| --- | --- |
| `field_schema.json`, version 1.2.0 | `commercial_use`, the `lab_samples` table, experts' reasons for a disagreement |
| `field_dataset.py` | Checks for commercial use and laboratory records; count of photos with each commercial permission |
| `expert_review.py` | Crop, reasoning and other possible labels on the sheet; both experts can see every case |
| `build_public_trial.py` (new) | Makes the 20-photo package |
| Tests | 20 more than after Phase 2. No older rule was weakened. The older test that accepted a laboratory result now also needs a complete sample record |
| Consent form, collector agreement, collection plan, guides, specification and templates | Brought into line with the above |

No earlier data used the old layout, so nothing needed converting.

## Checks

| Check | Result |
| --- | --- |
| Machine learning and field tools | 227 tests passed |
| AI service | 152 passed, 2 skipped: this computer lacks a Windows permission and a graphics card |
| Backend, frontend | 127 and 7 passed. Neither was changed |
| Knowledge base | 38 entries, 67 sources, 0 errors |
| V1 and V2 weights and settings | Identical to the backup |
| Trial package | No original name, label or camera data found in the reviewer folders |

## Decisions needed from people

| No. | Decision | Who |
| --- | --- | --- |
| 1 | Approve and send the approval request | Project lead |
| 2 | Decided: the project may become commercial. Still open: who would own and sell a product, and whether to ask farmers now or later | Project lead and institution |
| 3 | Approve the project, consent form and data storage | Institution |
| 4 | Legal questions, above all retention after withdrawal | Lawyer |
| 5 | Check the Gujarati text | Fluent speaker |
| 6 | Approve invitations, then find and check experts | Project lead |
| 7 | Choose a laboratory, and get its sample instructions | Project lead and institution |
| 8 | Season dates, and which farms suit the pilot | KVK |
| 9 | Name the people for complaints, withdrawal and data incidents | Project lead |

## Risks to the plan

- **The season may be too short.** June and July are the sowing season for rain-fed crops. By our plan, most disease photos would come from mid-July to November.
- **Approvals may take longer than expected.** Requests should go out in January.
- **We found no laboratory-confirmed bud necrosis photos with a clear licence** to use for practice.
- **A product cannot simply use today's models.** Some training photos and the starting models have open licence questions. See the [permissions page](COMMERCIAL_USE_AND_PERMISSIONS.md).
- **The dates in the law may change.** Check the Gazette before the first visit.

**Phase 4 has not started.**

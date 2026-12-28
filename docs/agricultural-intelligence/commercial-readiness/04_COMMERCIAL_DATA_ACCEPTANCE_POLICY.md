# 04. When may data enter commercial training?

For the project lead, the data keeper, the AI team and a legal adviser. Draft 1.0, 26 December 2026.

> **DRAFT. Not approved and not in force.** The project lead, the institution and a lawyer must approve this policy first. No checking program was built for it in this task.
>
> **The starting answer is always no.** Having the files, or having used them for research, gives no right to use them commercially.

The policy covers photos, labels, laboratory results, starting weights, and anything made from them. It applies to training, tuning **and** testing.

## The five statuses

| Status | Meaning | May enter commercial training? |
| --- | --- | --- |
| **Not submitted** | No record exists | No |
| **Rejected** | A clear statement forbids the use, or a rights holder said no | No |
| **Quarantined** | Something is missing, unclear or in conflict | No |
| **Ready for review** | Every machine check passed. People have not decided | No |
| **Approved** | Every machine check passed **and** every required person signed | Yes, for the stated use and exact version only |

A program can reject, quarantine, or mark as ready for review. **Only people can approve.**

## Rules that stop a dataset

If several rules apply, the strictest result counts.

| # | Problem | Result | Can a program detect it? |
| --- | --- | --- | --- |
| G1 | Licence unknown, empty, or not on the agreed list | Quarantined | Yes |
| G2 | Two statements about the licence disagree | Quarantined | Yes, once each statement is recorded |
| G3 | Research-only or non-commercial, with no conflicting statement | **Rejected** | Yes |
| G4 | Changes are forbidden (ND), and we need to change or share the photos | Quarantined for a lawyer | Yes |
| G5 | Author, source, licence link, credit text or list of changes missing | Quarantined | Yes |
| G6 | Farmer permission required but missing, or not wide enough | Quarantined. **Rejected** if the farmer said no | Yes |
| G7 | Photographer permission missing, for our own photos | Quarantined. **Rejected** if they said no | Yes |
| G8 | Expert permission for labels missing | Quarantined. **Rejected** if they said no | Yes |
| G9 | Laboratory permission for results missing | Quarantined. **Rejected** if they said no | Yes |
| G10 | Institution's approval missing for this step | Quarantined. **Rejected** if it said no | Yes |
| G11 | Starting weights not on the approved list, or their training data unknown | Quarantined | Yes |
| G12 | Photos collected from the web, or real owners unknown | Quarantined | Partly. A person must judge |
| G13 | A licence was seen only in a search result, a copy or a second-hand page | Quarantined | Yes |
| G14 | The files do not match their recorded hashes | Quarantined | Yes |
| G15 | A photo is the same as, or nearly the same as, a restricted photo | Quarantined | Yes for a first pass; then a person |
| G16 | Labels, copies or numbers come from a research model or restricted data | **Rejected** | Yes, if the origin is recorded |
| G17 | People, names or exact locations can be recognised | Quarantined | No. A person must look |
| G18 | A permission was withdrawn or has expired | **Rejected** from that day | Yes |
| G19 | Legal review missing | Highest possible status is "Ready for review" | Yes |

Each permission is checked for the exact step. Permission to **develop** a product is not permission to **sell** it. An empty answer means no.

## The record that every dataset needs

One record for each version. The example is fictional, so its status is "quarantined".

```json
{
  "record_version": "1.0",
  "dataset_id": "example-leaf-photos",
  "dataset_version": "1",
  "kind": "public_dataset",
  "title": "Example only",
  "authors": ["Example Author"],
  "original_url": "https://example.org/dataset/1",
  "requested_use": "product_development",
  "licence_statements": [
    {
      "where": "dataset_page",
      "url": "https://example.org/dataset/1",
      "licence": "CC-BY-4.0",
      "read_on": "2026-12-26",
      "read_original": true,
      "saved_copy_sha256": null
    }
  ],
  "attribution_text": "",
  "changes_made": [],
  "files_manifest_sha256": null,
  "collected_from_web": "unknown",
  "made_from": [],
  "labels_made_by": "unknown",
  "permissions": {
    "farmer": {"needed": "unknown", "allows": "none", "evidence_id": null},
    "photographer": {"needed": "unknown", "allows": "none", "evidence_id": null},
    "expert": {"needed": "unknown", "allows": "none", "evidence_id": null},
    "laboratory": {"needed": "unknown", "allows": "none", "evidence_id": null},
    "institution": {"needed": "yes", "allows": "none", "evidence_id": null}
  },
  "people_check": {"result": "not_done", "checked_by": null, "checked_on": null},
  "legal_review": {"result": "not_done", "reviewer": null, "document_id": null, "date": null},
  "approvals": [],
  "expires_on": null,
  "status": "quarantined",
  "reasons": ["G5", "G10", "G12", "G14", "G17", "G19"]
}
```

- `allows` is `none`, `research`, `product_development`, `commercial_deployment` or `refused`.
- `needed` may be `no` only with a written reason that a person has checked.
- `evidence_id` points to a paper kept elsewhere. **Never put a farmer's name, phone number or signature in this record.**
- Unknown words, missing fields and unreadable records are treated as "quarantined".

A starting-weight record also needs: the publisher, exact file hash, the licence of the weights, **and** a list of every training dataset with its own record.

## Licences on the agreed list

Proposal only. A lawyer must confirm it.

| Licence | First result |
| --- | --- |
| CC0 1.0, CC BY 4.0 | Continue to the other checks |
| CC BY-SA 4.0, or any "share alike" licence | Quarantine. A lawyer must say what it means for a model |
| Anything with NC | Reject, or quarantine if another statement conflicts |
| Anything with ND | Quarantine for a lawyer |
| "Free", "open", "public" or "academic use", without a named licence | Quarantine |
| No licence | Quarantine |

## What people must check

| Person | Question | Must sign? |
| --- | --- | --- |
| Data keeper | Do the files, hashes, credit text and saved licence pages match? | Yes |
| AI team member who did not submit it | Are there duplicates, wrong labels, or data from research models? | Yes |
| Plant disease expert | Are the labels good enough for this use? | Yes |
| Lawyer | Do the licence and permissions cover this use? | Yes |
| Institution | Is this step approved? | Yes, where its approval is needed |
| Project lead | Final decision for one version and one use | Yes, last |

- One person may not submit and approve the same data.
- A signature needs a name, date, dataset version, use and document number. A tick alone is not enough.
- Approval ends if the files, licence, permissions or use change.

## Farm data has two extra rules

1. Farmer, photographer, expert and laboratory answers may differ. **The narrowest answer counts.**
2. A model meant for sale may learn only from data that allows sale. If even one photo allows development only, that model cannot be sold.

## Results if the policy were applied today

We tried these rules with a small throwaway script, using the facts in the [inventory](01_COMMERCIAL_DATASET_INVENTORY.md). It is not part of the project.

| Item | Result | Main reasons |
| --- | --- | --- |
| SAR-CLD-2024 (b3jy2p6k8w) | Quarantined | G5, G10, G17, G19 |
| Groundnut 22p2vcbxfk | Quarantined | G5, G10, G17, G19 |
| Cotton t9hgvk2h9p | Quarantined | **G2**, G5, G10, G17, G19 |
| Groundnut x6x5jkk873 | Quarantined | **G2, G4**, G5, G10, G17, G19 |
| Chilli tf9dtfz9m6, tomato rnbsw72zb5 | Quarantined | **G2**, G5, G10, G17, G19 |
| PlantDoc | Quarantined | **G12**, G5, G10, G17, G19 |
| Tomato rv3kxfv47y, wheat wgd66f8n6h and th422bg4yd, soil 6mx34nshm4 | Quarantined | G5, G10, G17, G19 |
| Wikimedia photos | Quarantined | G5, G10, G13, G17, G19 |
| Zenodo 17053222 | Quarantined | **G2**, G5, G10, G17, G19 |
| Cotton 6hm6pc3y43, chilli from Kaggle | Quarantined | **G12**, G5, G10, G17, G19 |
| Cotton 6b2wxbs9cv | Not submitted | No files and no record |
| Hugging Face copy of the cotton set | **Rejected** as a source | G3, G13 |
| ImageNet weights, three files | Quarantined | **G11**, G1, G10, G19 |
| Any model, label or number made by V1, V2 or an experiment | **Rejected** | **G16** |
| Future Gujarat photos | Not submitted | None exist |

**Approved: 0. Ready for review: 0.**

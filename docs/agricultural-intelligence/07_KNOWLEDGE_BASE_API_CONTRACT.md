# 07. Knowledge base API contract

Read-only disease information from the AI service, for the backend team. These endpoints never run a model. All existing endpoints are unchanged.

Base path: `/v1/knowledge` on the AI service (port 8000). Like the rest of that service it has no login, so call it from the backend rather than directly from the app.

## Endpoints

| `GET` path | Returns |
| --- | --- |
| `/v1/knowledge` | Version, review status, region, number of entries |
| `/v1/knowledge/crops/{crop}/diseases` | All entries for `cotton` or `groundnut`, with support status |
| `/v1/knowledge/crops/{crop}/classes/{class_name}` | Which entries a predicted class refers to |
| `/v1/knowledge/diseases/{disease_id}` | The full entry |
| `/v1/knowledge/diseases/{disease_id}/symptoms` | Symptoms by plant part, early and late signs, look-alikes |
| `/v1/knowledge/diseases/{disease_id}/prevention` | Prevention |
| `/v1/knowledge/diseases/{disease_id}/treatment` | Cultural, biological, organic and chemical management |
| `/v1/knowledge/diseases/{disease_id}/sources` | The sources, with links |
| `/v1/knowledge/diseases/{disease_id}/farmer` | The only view to show to farmers as it is. Added in 1.3.0 |

The full entry and `/treatment` accept `?confidence=` from 0 to 1. Pass the prediction's `confidence`. Below 0.70, or if it is missing, no chemical is returned and the message asks for a clearer photo or an expert.

Every response has `kb_version` and `expert_review_status`.

## From a prediction to information

1. Call `/predict/{crop}` as today.
2. Call `/crops/{crop}/classes/{predicted_class}`.
3. Act on `mapping_status`:

| Value | What to do |
| --- | --- |
| `mapped` | Show the one entry |
| `healthy_class` | No entry. Show the healthy message |
| `combined_class` | Two possible diseases. Show both, or say "early or late leaf spot" |
| `broad_class` | Say it may be a nutrient shortage and suggest a soil or leaf test |
| `label_disputed` | Do not present the name as a diagnosis. Show `advisory_message` instead |

The class response also has `diagnosis_status` and `advisory_message`. Both are `null` except for `rosette_virus`, where the status is `EXPERT_VERIFICATION_REQUIRED`. The prediction response carries the same two fields.

4. Call `/diseases/{disease_id}/treatment?confidence=...` if the farmer asks what to do.

## Example

`GET /v1/knowledge/diseases/COTTON_BACTERIAL_BLIGHT/treatment?confidence=0.95` (shortened)

```json
{
  "kb_version": "1.2.0",
  "expert_review_status": "pending",
  "disease_id": "COTTON_BACTERIAL_BLIGHT",
  "treatment": {
    "cultural": {
      "status": "partially_verified",
      "points": [
        {"text": "Rotate with crops that are not hosts", "basis": "source", "sources": ["SRC_T_BLB"]}
      ]
    },
    "organic": {"status": "not_available", "points": []},
    "chemical": {
      "status": "pending_expert_review",
      "options": [],
      "message": "Chemical advice is not shown because an agriculture expert has not approved it. Ask your local agriculture office."
    },
    "safety_notice": "General information only. No agriculture expert has approved it. Ask a local expert before using any product, including neem or biological products."
  }
}
```

A point may have a `review_note`, an open question for an expert. Do not show that point to farmers yet.

In `/sources`, each source also has `review_status`, `evidence_region`, `licence`, `commercial_reuse` and `link_check`. These were added in version 1.1.0; nothing was removed.

**Added in version 1.2.0.** Nothing was removed or renamed.

| Field | Where | Use |
| --- | --- | --- |
| `safety_notice` | `treatment` | Show it with any treatment text. `null` only after expert approval |
| `review_status`, `last_reviewed` | Each entry and disease list | Overall status and the date we last checked the evidence. `RESEARCH_VERIFIED` is **not** expert approval, so do not show it to farmers as "verified" |
| `gaps` | Full entry | What is missing and why |
| `evidence_locations` | Full entry | Page or section in each source |
| `shares_content_with` | Some sources | Sources that repeat each other |

**Added in version 1.3.0.** Nothing was removed or renamed.

| Field | Where | Use |
| --- | --- | --- |
| `farmer.eligible`, `status`, `blockers`, `message`, `content` | `/farmer` | If `eligible` is false, show `message`. `content` is then `null`. Today it is false for all 38 diseases |
| `farmer_display` | `treatment.chemical` | `NOT_APPROVED_FOR_FARMER_DISPLAY` until a product passes every check |
| `geographic_evidence` | Entries and disease lists | How local the evidence is. `none_found` does not mean the disease is absent |
| `diagnosis` | Full entry and `/symptoms` | What must be checked beyond the photo |
| `diagnosis_labels`, `farmer_display_blockers` | Disease lists and class responses | Warnings, and why the entry is held back |
| `review_reason` | Points with a `review_note` | Why the question is open |

All other paths are for the backend and reviewers. They return text that no expert has approved.

A field with `not_available` has no content. Hide it; do not fill it with other text.

`image_classification.status` in each entry says whether a model can recognise the disease: `supported_by_existing_model`, `not_supported`, `experimental_only` or `existing_label_disputed`.

## Errors

Same format as the rest of the service: `{"success": false, "error": "...", "error_code": "..."}`.

| Status | Code | When |
| --- | --- | --- |
| 404 | `UNSUPPORTED_CROP` | Crop is not cotton or groundnut |
| 404 | `NOT_FOUND` | Unknown disease or class |
| 422 | `INVALID_REQUEST` | Bad confidence or unknown section |
| 503 | `KNOWLEDGE_UNAVAILABLE` | The files are missing or damaged. Predictions keep working |

## Working with the existing backend

Document 12 has the ID mapping, examples and steps.

- The backend already has its own disease information under `/api/v1/intelligence`. We did not change it. Its text and this version may differ, so choose one source before showing both.
- `backend_disease_key` in each entry matches the backend's current key. It is `null` for diseases the backend does not have.
- Set `KNOWLEDGE_BASE_DIR` if the files are not at `ml/knowledge_base`. They load once, at startup.

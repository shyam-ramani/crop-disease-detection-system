# Dataset Acceptance & Quarantine Rules

An image is **Accepted for Evaluation** only when **all** criteria hold:
1. Documented source & valid `farm_id` present in `farm_registry.csv`.
2. `consent_status == verified` (and farm consent verified).
3. Unmodified original image passes readability & format validation.
4. Required metadata fields (`image_id`, `farm_id`, `crop_type`, `collection_date`, `collector_id`, `dataset_partition`) are complete and valid.
5. `original_sha256` computed and duplicate/near-duplicate status resolved (unique or designated representative of a single `duplicate_group_id` within the same `farm_id`).
6. `crop_type` is valid (`cotton`, `groundnut`, `wheat`, `chilli`, `other`, `unknown`).
7. `expert_review_status` is accurately recorded (only `confirmed` cases count as expert-verified ground truth; `pending` cases remain tracked separately).
8. Farm-level partition consistency holds (all images of a `farm_id` belong to one `dataset_partition`).

## Separate Non-Destructive Status Buckets
- `accepted_for_evaluation`
- `pending_metadata`
- `pending_expert_review`
- `duplicate_candidate` (flagged for manual review, never silently deleted)
- `consent_missing`
- `corrupt_unreadable`
- `excluded_documented` (e.g., PII visible, withdrawn consent, farm partition conflict)

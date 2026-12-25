# Labeling & Metadata Guidelines

## 1. Allowed Field Values
- `crop_type`: `cotton`, `groundnut`, `wheat`, `chilli`, `other`, `unknown`
- `plant_part`: `leaf`, `whole_plant`, `soil_background`, `non_plant_object`, `stem_boll_pod`, `other`
- `disease_known_status`: `known`, `suspected_unknown`, `confirmed_unknown`, `healthy`, `unverified`
- `expert_review_status`: `pending`, `confirmed`, `rejected`, `disagreement`
- `consent_status`: `verified`, `pending`, `missing`, `withdrawn`
- `lighting_condition`: `bright_sunlight`, `cloudy`, `shade`, `backlit`, `uneven_lighting`, `low_light`, `overexposed`, `indoor`
- `background_type`: `dark_soil`, `light_soil`, `red_soil`, `sandy_soil`, `wet_soil`, `dry_soil`, `green_vegetation`, `mixed_vegetation`, `farm_equipment`, `human_hands`, `agricultural_structure`, `sky`, `other`
- `capture_distance`: `close_up`, `medium`, `wide`
- `capture_angle`: `top_down`, `angled`, `side`

## 2. Unknown Disease Rules
- Never force unusual symptoms, pest damage, nutrient deficiencies outside supported classes, physical damage, or mixed infections into a supported Cotton/Groundnut class.
- Log them in `UNKNOWN_CASES_TEMPLATE.csv` with `disease_known_status = suspected_unknown` until expert confirmation.
- If an expert cannot determine the exact cause, retain `expert_confirmed_label = unknown_unresolved` and `disease_known_status = confirmed_unknown`.

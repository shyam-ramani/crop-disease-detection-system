# Gujarat field photo collection: cotton and groundnut

For the people who visit farms. This guide explains how to collect photos that can train and test disease models.

**No photo has been collected yet.** This package contains only instructions, forms and empty tables. This page is the procedure for a farm visit.

**Do not use the older kit's consent form, privacy checklist, farmer messages or call script.** They tell farmers that the use is research testing only and "not commercial sale". The project may become commercial, so those words are no longer true.

It adds to the [existing collection kit](../../ai-audit/e6-field-validation/collection/README.md), which was made for testing models. Use its field visit form and photo guide with the files here. Where the two differ, follow this package:

| File | Use |
| --- | --- |
| This page | What to collect and how |
| [Collection plan](GUJARAT_FIELD_COLLECTION_PLAN.md) | What to collect first, where and when |
| [Consent requirements](CONSENT_AND_DATA_USE_REQUIREMENTS.md) | Rules for permission, privacy and withdrawal |
| [Farmer consent form](FARMER_CONSENT_FORM.md), [collector agreement](COLLECTOR_AGREEMENT.md) | Drafts to approve and print |
| [Dataset specification](DATASET_METADATA_SPECIFICATION.md) | Every table, column and allowed value |
| [IMAGE_METADATA_TEMPLATE.csv](IMAGE_METADATA_TEMPLATE.csv) | One row per photo. Replaces the kit's image table |
| [templates](templates/) | The other tables, with headings only |
| [EXPERT_LABELLING_GUIDE.md](EXPERT_LABELLING_GUIDE.md) | For the plant pathologist |
| [Expert validation workflow](../expert-validation/EXPERT_VALIDATION_WORKFLOW.md) | How photos are reviewed without showing the expert a guess |

## Before the first visit

1. **Name an expert** who will label the photos. Without labels, the photos cannot be used for training.
2. **Get the consent form approved** by your institution. Use the [form here](FARMER_CONSENT_FORM.md). The older kit's form does **not** cover training or commercial use.
3. Create the private folder outside Git with the `init` command in the [dataset specification](DATASET_METADATA_SPECIFICATION.md), and set up a backup.

## What to collect

These are project targets, not published standards.

| Goal | For each disease |
| --- | --- |
| Enough to try training | 100 photos from at least 60 plants |
| Enough to trust a result | 300 plants from at least 10 farms in 3 districts, with 2 or more farms kept only for testing |

Start with the diseases that sources rate important for Gujarat and that a photo can show:

| Crop | First | Also useful |
| --- | --- | --- |
| Cotton | Grey mildew, target spot | Bacterial blight, Alternaria leaf spot, leaf reddening, boll rot |
| Groundnut | Bud necrosis, stem rot, collar rot | Early leaf spot, late leaf spot, rust, iron chlorosis |

**On every farm, also photograph healthy plants and other problems.** If all sick plants come from one farm and all healthy ones from another, the model learns the farm, not the disease.

## At the farm

1. Explain the project and get consent. No consent, no photos.
2. Add the farm to `farm_registry.csv` with a code such as `FARM_GJ_001`, the consent form number and the permission given. Never write the farmer's name, phone number or address in a table.
3. Walk across the field. Choose plants at least 5 m apart, not only the worst ones.
4. Give each plant a code, such as `FARM_GJ_001_P012`. Use it for every photo of that plant, on every visit.
5. Take the photos below.
6. Fill in the table the same day.

### Photos for each plant

| Photo | `photo_view` |
| --- | --- |
| One leaf, upper side, filling most of the frame | `leaf_upper` |
| The same leaf, lower side | `leaf_lower` |
| Close-up of the spot or damage | `symptom_close_up` |
| The whole plant | `whole_plant` |
| Boll, pod, stem base, root or cut stem, if affected | `other_part` |

For a healthy plant, take the upper side, the lower side and the whole plant.

- Use the normal camera app. No filters, editing or cropping.
- Take at most 6 photos of a plant per visit. Many photos of one plant do not replace more plants.
- Set the camera to JPEG. The checking tool cannot read HEIC files.
- Look at each photo before you leave the plant. Take it again if the leaf is blurred or cut off.
- Use natural light, and include some cloudy and shaded photos.
- Use more than one phone model across the project.
- For wilts, cut the stem lengthwise and photograph the inside. For root problems, ask before digging up a plant.
- Keep out people, faces, number plates and houses. A hand holding the leaf is fine.

### Different stages

Visit each farm two or three times, so the photos cover several stages.

| Crop | `growth_stage` values |
| --- | --- |
| Cotton | `seedling`, `squaring`, `flowering`, `boll_development`, `boll_opening` |
| Groundnut | `seedling`, `vegetative`, `flowering`, `pegging`, `pod_development`, `maturity` |

Also write `days_after_sowing`, which is easier to check than a stage name.

### Severity

Judge the photographed leaf, or the whole plant for a wilt or virus.

| `severity` | Leaf spots and similar | Wilt or virus |
| --- | --- | --- |
| `none` | Healthy | Healthy |
| `mild` | A few spots, under about 10% of the leaf | One or two branches affected |
| `moderate` | About 10 to 40% of the leaf | About half of the plant affected |
| `severe` | More than about 40% of the leaf, or the leaf is dying | Most of the plant affected or dead |
| `unknown` | Cannot judge | Cannot judge |

This is a simple project scale. The expert may replace it with a standard one before collection starts, but not halfway through. It describes a plant, not the whole field.

## Filling in the table

Fill in `image_metadata.csv` in your private folder. Fill in `original_sha256` as shown in the [dataset specification](DATASET_METADATA_SPECIFICATION.md), and write `unassigned` in `dataset_partition`. The first 26 columns are the same as in the kit; allowed values are in its [labelling guidelines](../../ai-audit/e6-field-validation/collection/LABELING_GUIDELINES.md). The new columns are:

| Column | What to write |
| --- | --- |
| `plant_id` | `FARM_GJ_001_P012` |
| `visit_id` | `FARM_GJ_001_V1` for the first visit |
| `photo_view` | From the photo table above |
| `variety` | As the farmer names it, or `unknown` |
| `days_after_sowing` | Number, or `unknown` |
| `severity` | From the severity table |
| `recent_sprays` | Product and date, `none` or `unknown`. Sprays can mark leaves |
| `image_permission` | `testing_only`, `training`, or `training_and_sharing` |
| `commercial_use` | `none`, `product_development` or `commercial_deployment`, from the separate boxes on the form |
| `expert_id` to `lab_result` | Leave empty. The expert fills these in |

The collector writes only `suspected_condition`. Write `unknown` if unsure; a guess is worse. Set `expert_review_status` to `pending`.

## Consent and licence

Ask for each permission separately. A farmer may agree to one and refuse another.

| Permission | `image_permission` |
| --- | --- |
| Research: test the disease model | `testing_only` |
| The above, and **train** a model | `training` |
| The above, and publish the photos for others under an open licence | `training_and_sharing` |

Developing a product and selling one are two **separate** questions. The table at the end of the [consent form](FARMER_CONSENT_FORM.md#for-the-collector) shows what to write in `commercial_use`.

- The collector must also agree in writing, because they took the photo.
- If the photos will be published, choose the licence before collecting. CC BY 4.0 lets anyone use the photos commercially, so do not publish a photo under it if the farmer refused commercial use. A published licence cannot really be taken back.
- A farmer can withdraw at any time. Use the farm code to find and delete the photos, and leave them out of the next training run.
- The consent wording still needs institutional and legal review. See the [consent review package](../phase-3-approvals/CONSENT_REVIEW_PACKAGE.md). This page is not legal advice.

## Privacy

- Keep signed forms, names and phone numbers on paper or in an encrypted file, away from the photos.
- Turn off location in the camera app. Record only district, taluka and a village code.
- Before sharing any photo outside the team, make a copy without its hidden camera data. Keep the original unchanged.
- Never put photos or completed tables in Git.

## Avoiding duplicates

- One plant has one code for its whole life in the project.
- Do not send photos through chat apps. They shrink the file and remove its date. Copy the original from the phone.
- Do not add photos from the internet, books or earlier datasets.
- **All photos from one farm go to one group:** training, validation or testing. Decide by farm, never by photo. Neighbouring farms with the same owner share a `farm_group_id` and stay together.
- Run the check below after every visit. It reports identical and very similar files. Look at them, and record the result in `duplicate_decisions.csv`. Do not delete anything automatically.

```powershell
ml\.venv\Scripts\python.exe ml\experiments\e6_field_collection\field_dataset.py check --data-dir "D:\private\gujarat_field" --report-dir "D:\private\reports" --reference-dir ml\datasets\processed
```

The tool checks every table and photo and never changes them. `errors.csv` must be empty before photos are used. Read `warnings.csv` too.

## If a laboratory sample is needed

Bud necrosis and some other diseases cannot be confirmed from a photo. Take a sample only if a laboratory has agreed and has told you how. Add a row to `lab_samples.csv` on the same day, and record every handover. See the [laboratory requirements](../phase-3-approvals/LABORATORY_COLLABORATION_REQUIREMENTS.md).

## Which photos are rejected

| Problem | What happens |
| --- | --- |
| Unreadable, HEIC or another unsupported format | Error. Take it again |
| Smaller than 224 pixels on either side | Error |
| No consent, or changed after transfer | Error |
| Very blurred, dark or bright | Warning. A person looks and writes `usable` or `rejected` in `image_quality_status` |
| Leaf not visible, or the wrong plant | The expert writes `unusable_photo` |
| Shows a face, name or number plate | Delete it at once, with its row |

Keep a rejected photo and its row, unless it shows personal details. The numbers of rejected photos are useful.

## Unknown and uncertain plants

- Do not guess. Write `unknown` in `suspected_condition`, and `suspected_unknown` in `disease_known_status`.
- Add a row to `unknown_cases.csv`, and describe what you see in plain words.
- Take all the usual photos. If many plants look the same, tell the project lead that day; it may be a new disease.
- Do not leave these photos out because they are hard to name.

## Ready to hand over

- [ ] Every photo has a row, a plant code and consent
- [ ] The check reports 0 errors, and someone has read the warnings
- [ ] Healthy plants were photographed on every farm
- [ ] No faces, names or exact locations
- [ ] A backup exists
- [ ] A blinded package was made for the expert. The original photos were not sent

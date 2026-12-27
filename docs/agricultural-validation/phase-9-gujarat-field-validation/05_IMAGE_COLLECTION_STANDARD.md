# Phase 9 — Image collection standard

For: collectors, the data keeper and the experts. Date: 27 December 2026.

**Status: a standard for later. No photo has been taken, and none may be taken before the [permissions](04_CONSENT_AND_DATA_GOVERNANCE.md) exist.**

These are project rules, not a published standard. The experts may change them before the start, but not halfway through.

## 1. Photos of each plant

| Photo | `photo_view` | Purpose |
| --- | --- | --- |
| One complete leaf, upper side, filling 50 to 80% of the picture | `leaf_upper` | The photo that the model gets |
| The same leaf, lower side | `leaf_lower` | Powder or spores are often there |
| Close-up of the damage | `symptom_close_up` | For the expert |
| Whole plant | `whole_plant` | Shows the pattern on the plant |
| Boll, pod, stem or root, if affected | `other_part` | For wilts and rots |

- Take at least one photo from straight above and one at an angle.
- At most 6 photos of one plant on one visit. **Twenty photos of one plant are still one plant.**
- For a healthy plant: upper side, lower side and whole plant.

## 2. Keep the photo as it is

- Use the normal camera app. No filter, no beauty or AI mode, no cropping, no editing, before or after.
- Keep the original file. Copy it from the phone by cable. Chat apps shrink photos and remove their date.
- Save as JPEG. The tool cannot read HEIC.
- The data keeper records a checksum on the day of the transfer. A later change is then found.
- Never brighten, sharpen or straighten a photo in the dataset.

## 3. Write down how it was taken

| What | Column | Allowed values |
| --- | --- | --- |
| Light | `lighting_condition` | `bright_sunlight`, `cloudy`, `shade`, `backlit`, `uneven_lighting`, `low_light`, `overexposed`, `indoor` |
| Background | `background_type` | Soil types, vegetation, equipment, hands, sky and others |
| Phone or camera | `camera_type`, `capture_device` | Model name |
| Method | `capture_method` | `phone_camera`, `digital_camera`, `other` |
| Distance and angle | `capture_distance`, `capture_angle` | `close_up`, `medium`, `wide`; `top_down`, `angled`, `side` |
| Stage and severity | `growth_stage`, `severity` | See the [collection guide](../../agricultural-intelligence/field-collection/README.md#severity) |

Without these columns nobody can see later whether the model fails with one phone or in bright sun. Camera data inside the file stay in the private
original. **Location must be switched off.**

## 4. What a good set contains

| Goal | How |
| --- | --- |
| Healthy plants to compare | On every farm, about as many as sick plants, from the same field |
| Different backgrounds and light | Take what the field offers. Include shade and clouds, not only sun |
| Different phones | More than one model in each district |
| Different ages and severity | Return visits, and also weak and very strong symptoms |
| Look-alikes | Diseases that are easily confused, from the same region |
| Wrong and difficult photos | Section 7 |

If all sick plants come from one farm and all healthy ones from another, the model learns the farm and not the disease.

## 5. Check on the spot

Look at every photo before leaving the plant. Take it again if the leaf is blurred, cut off, too dark or too bright. **Keep the first try too**, unless
it shows a person. Poor photos are needed to test the photo check.

## 6. Problems and what happens

| Problem | Who finds it | What happens |
| --- | --- | --- |
| Blurred, very dark or too bright | The tool warns, a person decides | `usable` or `rejected` in `image_quality_status`, with the reason |
| Leaf hidden or cut off | Person | As above |
| Several leaves with different problems | Person | Label `mixed`, or `uncertain`. Nobody picks one disease |
| No leaf or plant | Person | Stays out of the observations. May be used in the [wrong-photo test](06_MODEL_VALIDATION_METHODOLOGY.md#6-wrong-crops-and-unknown-problems) |
| Crop cannot be recognised | Expert | `crop` is `unknown`. Not used for disease results |
| Exactly the same file twice | Tool | Error. A person decides which row stays |
| Almost the same photo | Tool warns, a person decides | Entry in `duplicate_decisions.csv`. Both stay in the same group |
| File smaller than 224 pixels, or not readable | Tool | Error. Take it again |
| Face, name or number plate | Person | Delete at once, with its row |

**Nothing is thrown away automatically.** An unusual photo may show a rare form of a disease. Only a person rejects a photo, and writes down why:

| Where | What |
| --- | --- |
| `image_quality_status` | `rejected` |
| `blur_status`, `exposure_status` | Short reason, if it is blur or light |
| `notes` | Any other reason |

The number of rejected photos and their reasons belong in every report. A set that lost all its difficult photos would make the model look too good.

## 7. Photos that the model should not name

We also need photos that a farmer could send by mistake. They go into a [separate table](../../ai-reliability/phase-1-remaining-validation/02_REAL_NON_PLANT_VALIDATION_READINESS.md).

- soil, tools, houses, animals and dry plant parts
- other crops of the region. Which look-alikes matter most is a question for an agronomist
- cotton and groundnut with insect damage, herbicide damage or a nutrient shortage
- really poor photos, with a note on what is wrong

Two people confirm what each photo shows. The [results](06_MODEL_VALIDATION_METHODOLOGY.md#9-steps) are reported apart from the field data.

Photos of people need their own written permission: adult volunteers only, and no faces.

## 8. Rules for groups

- All photos of one plant, one visit, one farm and one farm group stay together: for training, for tuning **or** for testing.
- The group is chosen by farm, never by photo.
- A farm in the test group never leaves it.

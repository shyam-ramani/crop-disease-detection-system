# Advanced AI, Phase A: audit of what exists

For: the project lead, Member 1 and Member 2. Date: 27 December 2026.

**About half of the requested pipeline already exists. The missing parts can be built as separate modules, but five of them cannot be shown to work,
because the photos or labels are missing. No code of the service was changed in this phase. The [plan](A_IMPLEMENTATION_PLAN.md) needs five answers.**

## 1. The most important findings

1. **V1 is weak on photos from new places.** On 558 such photos with a known disease, V1 gave a sure answer for 180. Only 61 agreed with the label.
2. **A second opinion helps, but cannot confirm anything.** The two other trained models we have repeat about half of V1's sure mistakes on photos V1
   cannot know (section 4). So they may hold an answer back. They must never make it stronger.
3. **No crop check works in new places.** V2's check rejected 94 of 123 cotton photos and all 616 groundnut photos from new sources.
4. **There are no labels for the place of a symptom, and none for two diseases on one leaf.** Exact marking and real multi-disease detection cannot be
   trained or measured today.
5. **There are no photos of people, animals, vehicles, buildings or soil on this computer.** We also have no plant photographed more than once.

## 2. Baseline

| Item | Value |
| --- | --- |
| Commit | `8a02fed`, branch `phase-2-field-validation` |
| Default model | V1. V2 is off |
| 52 model and data files | Checksums unchanged |
| Last full test run, 27 December, same code | 1,998 passed, 2 skipped, 0 failed |

We did not repeat the full run, because no code changed since then. It must stay green after every phase.

## 3. What exists for each requested feature

| Feature | Exists today | Missing |
| --- | --- | --- |
| File checks | Format, size, damage, dimensions, camera rotation. Tested | Nothing |
| Photo quality | Blur and brightness, only in the middle of the photo. Limits come from old data, not from people | Resolution of the leaf, contrast, noise, leaf share, separate results |
| Photo type (person, soil, vehicle) | V2 only: "non-plant" as one class. Not tested on real photos | Everything else |
| Better copy of the photo | Nothing | All |
| Crop identification | V2's check, off. V1 always says `crop_identity_checked: false` | A check that works in new places |
| Disease classification | V1 with 10 cotton and 8 groundnut classes, held-back results, label safety | Better results in new places |
| Place of the symptom | Nothing | All |
| Several diseases | Nothing. V1 always chooses one class | All |
| Unknown disease | V2 only: distance and energy score. It rejects strange photos, not unknown diseases as such | A measured solution for V1, research cases |
| Second opinion | Nothing. Trained models exist | All |
| Progress over time | `plant_id` and `visit_id` in the field study tables | Comparison of photos, contract |
| Environment | Six sensor values with unit, time, origin and quality. Tested | Rainfall and weather services (section 6) |
| Knowledge and advice | 38 entries, 0 approved. Advice is withheld | Expert approval |
| Orchestrator | V2 has a fixed order of steps. There is an orchestrator for training only | All |
| Training, evaluation, registry, approvals | Complete pipeline. Never promotes a model by itself | Allowed data |

**To reuse, not to build again:** file checks, `decide()`, label safety, time limit and lock, error codes, metrics and logs, model manager, environment
and knowledge engines, `ml/pipeline`, `ml/field_validation`.

## 4. New measurement: is a second opinion independent?

Rule tested: V1's sure answer (0.70 or more) counts only if the second model gives the same class, also with 0.70 or more.
[Script](calculations/model_independence.py) and [numbers](calculations/model_independence.json). Nothing was trained.

| Photos | V1 sure and wrong | Stopped by the old ResNet18 | Stopped by V2's disease model |
| --- | ---: | ---: | ---: |
| New places, known disease (558) | 119 | 63 (53%) | 83 (70%) |
| New places, unknown disease (181) | 114 | 57 (50%) | 59 (52%) |
| New places, wrong crop chosen (739) | 402 | 156 (39%) | 237 (59%) |
| Other crops (300) | 86 | 43 (50%) | 42 (49%) |
| Same sources, new to V1 and ResNet18 (1,026) | 42 | 18 (43%) | not a fair test |

The price: of V1's 61 sure and right answers in new places, ResNet18 held back 18 and V2's model 28.

- **All three models learned from the same public photos.** They are different networks, but not independent witnesses.
- V2's disease model was used here without V2's own checks. It was trained on many of the 1,026 photos, so that number would be too good.
- "Right" means "same as the publisher's label". No expert has checked these labels, and none of the photos comes from Gujarat.
- The new places are two sources: a small cotton set, and groundnut from Kenya with one picked leaf on a plain background.

## 5. Check for the heat map

Grad-CAM was tried with V1 on 31 test photos, on the processor.

| Question | Result |
| --- | --- |
| Same class and confidence as V1 | 31 of 31 |
| Same picture when repeated | 31 of 31 |
| Model weights changed | No |
| Time | About 40 to 60 ms, including its own prediction |
| **Detail** | **7 × 7 fields for the whole photo** |

One field covers one seventh of the width. **This can show a region the model looked at. It cannot show the edge of a spot, or its size.** We have not
tested if the region really is the symptom.

## 6. Where the task and the project do not fit together

| Task | Project | Proposal |
| --- | --- | --- |
| Rainfall and weather services | The environment service knows six sensor values and the origins `SENSOR`, `SIMULATED`, `MANUAL` | Report "not available". Adding them changes a contract, so agree with Member 2 first |
| GPS | Exact coordinates are refused on purpose. State and district are enough | Keep |
| OpenCV as existing technology | Not installed, not used | Do without it. NumPy and Pillow are enough for the first version |
| Crop as `COTTON`, status `REQUIRES_REVIEW` | `cotton`, `REVIEW_REQUIRED` | Keep the existing words |
| Save the original and the better copy | The AI service stores no photo at all, which protects farmers | Return the copy in the answer only on request. Member 2 decides about storage |
| Store research cases | The AI service has no database | Return a finished record. Member 2 stores it, with consent |
| Ten agents | Only fixed steps are needed | One orchestrator with ten steps, without a language model |

## 7. Data

| Needed for | On this computer | Usable? |
| --- | --- | --- |
| Known diseases, same sources | Test photos of V1 | Yes, for regression only |
| Known diseases, new places | 58 cotton, 500 groundnut | Yes, but already used in several evaluations |
| Unknown diseases | 65 cotton, 116 groundnut | Yes, two sources only |
| Other crops | Chilli, tomato, wheat and others | Yes |
| Poor photos | Made by software | Partly. No real ones, and nobody has judged any |
| **People, animals, vehicles, buildings, soil** | **None.** The 650 earlier non-plant photos are gone | **No** |
| **Several diseases on one leaf** | **None** | **No** |
| **Boxes or outlines of symptoms** | None for cotton and groundnut. One tomato dataset has box files | **No** |
| **Same plant on several days** | **None** | **No** |
| Gujarat | None | No |

**The 30 dual-labelled cotton photos are not multi-disease labels.** Each is one photo that its publisher filed under two classes. Five are filed as
both "healthy" and "curl virus", which cannot both be true. They stay excluded.

Known limits still apply: open licence questions, training and test parts of V1 and V2 that overlap, and limits for release that nobody has approved.

## 8. The required test scenarios

| State | Scenarios |
| --- | --- |
| Tested today | Healthy and diseased cotton and groundnut, blurred, dark and overexposed photos, stale and invalid sensor values, no expert approval, model missing, damaged, unsupported and oversized file |
| Can be tested once the module exists | Other crop, enhanced and original disagree, models disagree, weather missing, no location, missing earlier photo, different plant (two different leaves), changed light, angle and scale (made by software) |
| Partly | Unknown disease: two foreign sources |
| **Blocked: no photos** | Dog, person, vehicle, building, soil, several diseases, real progress of one plant |

For the blocked ones we can test the program with made-up model answers. That shows that the logic is safe. It does not show that a photo of a dog is
recognised.

## 9. Farmer use

**Not permitted, and this work does not change that.** Reasons: no field validation, no expert approval, and the
[open blockers](../integration-resolution/20_FINAL_BLOCKER_RESOLUTION_REPORT.md) in the app.

# Data quality validation report

For developers and the data keeper. Run on 26 December 2026.

**The checks work, but they have not seen a real field photo, because none exists.** We tested them with generated images, and tried parts of them on the public photos we already have.

## What is checked

| Area | Checks |
| --- | --- |
| Photo files | Readable, supported format, at least 224 pixels, unchanged since transfer, blur and light |
| Tables | Columns, required values, allowed values, dates, unique codes, matching farm, plant and visit codes |
| Labels | Known label, right crop, verified expert, laboratory report on the same plant where needed, settled disagreements |
| Laboratory samples | Every handover recorded, dates in order, sample accepted, controls passed, one result for each plant |
| Permission | Farm and photo consent, consent before the photo, permission and commercial use not widened, photographer's agreement, withdrawal |
| Copies | Same file, similar photo, and photos already in our public datasets |
| Leakage | A farm, a farm group, a plant or a similar photo in more than one group |
| Privacy | Phone numbers, emails, Aadhaar numbers and coordinates in tables; GPS data in photos |
| Honesty | Template rows, test rows and future dates |

An error blocks training. A warning asks a person to look. The tool never changes or deletes a photo.

## When training would be allowed

All four must be true. The tool only reports this; it does not train anything.

| Gate | Condition |
| --- | --- |
| `collection_permission_confirmed` | No consent or permission error |
| `labels_reviewed` | Confirmed labels exist, and a second expert labelled at least 20% of confirmed plants |
| `quality_checks_pass` | No errors at all |
| `separate_test_farms` | At least 2 unrelated farm groups with confirmed labels are kept for testing |

A photo is also left out if the expert was unsure, or if the farmer allowed testing only.

## Results

| Test | Result |
| --- | --- |
| Valid generated dataset | 0 errors, 0 warnings, all gates open |
| New, empty dataset | 0 errors, all gates closed |
| 56 deliberate mistakes | Every one caught, and training blocked each time |
| Automated tests | 93 passed: 89 new and 4 from the older tool |

**Trial on public photos.** These are not Gujarat field photos.

| Trial | Result | Meaning |
| --- | --- | --- |
| Compare with 13,658 existing photos | 15 seconds to read them all | Fast enough to run after every visit |
| Blur limit on 600 random test photos | 8 flagged (1.3%); 7 were cotton | The limit rarely complains about public photos. Field photos may differ |
| Similar-photo check on the same 600 | 17 pairs, 2 of them from different classes | A similar pair is a hint, not proof. A person must decide |
| Blinded package from the 20 older cases | 20 cases for the first expert, 4 for the second | Works with real files |

## Problems found in the older tools

| Problem | What we did |
| --- | --- |
| `audit_collection.py` accepted photos that an expert had rejected, that were in dispute, or that had no review status | Fixed. No older test was changed |
| It could not read a table that Excel saved as "CSV UTF-8" | Fixed |
| It checked farms but not farm groups | Covered by the new tool |
| `blinded_expert_review_cases.csv` shows the published answer and names the disease in the file path | File left as it was. Do not send it. The [Phase 3 package](../phase-3-approvals/BLINDED_EXPERT_TRIAL_PACKAGE.md) replaces it |
| The farm template has an example row marked `verified` | Template left as it was. The new tool refuses that row, and the new template has headings only |

## Limits

- The blur, light and similarity limits come from the older tool. Check them against the pilot photos before relying on them.
- The similarity check misses photos of one plant from different angles. The plant and farm codes cover those.
- The tool checks that a consent form is recorded. It cannot check that the paper exists.
- It cannot tell whether a photo shows a face, or whether a label is right. People must check both.

## To repeat

```powershell
cd ml; .\.venv\Scripts\python.exe -m pytest experiments\e6_field_collection knowledge_base
```

The commands for real data are in the [collection guide](README.md#avoiding-duplicates) and the [dataset specification](DATASET_METADATA_SPECIFICATION.md).

# Integration — Access rights and photo privacy

For: Member 2 (owner), Member 1 and the project lead. Date: 27 December 2026.

**In the project nothing has changed yet: agronomists can open everything, and photos keep their place data. A tested patch for the photos and for
writing down access is ready. The rights themselves wait for decision 4. This is a technical page, not a legal one.**

| Item | Answer |
| --- | --- |
| Owner | Member 2 |
| Ready for review | [Patch](proposals/member2-trace-photo-privacy-access-log.patch). It changes no permission |
| Waits | Rights of agronomists and reviewers, decision 4 |

## 1. Photos

| Point | With the patch |
| --- | --- |
| Removed | Place, time, camera name, comments, hidden previews and second pictures |
| Kept | The picture, its colours and the rotation |
| New photos | Cleaned before they are stored |
| Photos stored earlier | Cleaned each time they are opened. The stored file is not touched |
| File types | JPEG, PNG and WebP |
| Broken file that still holds such data | Refused |

**The picture is not saved again, so it stays exactly the same.** We compared 84 test photos before and after, in all 8 rotations: no difference. So the
prediction does not change either.

Please know:

- For new photos the original with its place is not kept. We found no written reason to keep it. If the project needs one, say so before you apply
  the patch.
- Files stored earlier still hold the place on the disk. Cleaning them for good changes user files, so it needs a backup and a yes from the project lead.
- Photos of the planned field collection do not go through the app. Their rules are on the Phase 9 pages.

## 2. Writing down access

| Point | With the patch |
| --- | --- |
| When | Somebody opens, or tries to open, a farm, crop, photo, prediction or profile of another user |
| What | User ID, role, kind and ID of the record, allowed or refused, request ID |
| Never | Name, phone number, email, place, content, keys |
| Tested | Administrator opened five things: written down. Another farmer was refused: written down |

**This is only a first step.** The lines are in the normal log. Whoever can change the log can change them. For real proof, use the table `access_log`
of the [database proposal](proposals/proposed_schema_additions.sql). How long the lines are kept is not decided.

## 3. Rights: design for decision 4, options A and C

| Role | May open | May not |
| --- | --- | --- |
| Farmer | Own records | Others |
| Agronomist | Farms with a valid order: farm, crops, photos, predictions | Other farms. Phone number and exact place, unless the order says so |
| Reviewer (new) | Photos of an own list, crop, time of the photo | Farmer, farm, place, answer of the model, own approvals |
| Administrator | What is needed to run the system. Everything is written down | Approve agricultural texts |

| # | Rule for the code | Test |
| --- | --- | --- |
| 1 | New table: who, which farm, from when, until when, who gave the order | – |
| 2 | The order is checked **for each request**, not only at login | Order ends: next request gets `403` |
| 3 | No order means no access | `403` for farm, crop, photo, prediction, profile |
| 4 | Lists show only assigned farms | Other farms are missing |
| 5 | Only an administrator gives orders and roles. Both are written down | Agronomist gives himself an order: `403` |
| 6 | Reviewer and agronomist are two different roles | Reviewer opens a farm: `403` |

Places in the code: [page 05](05_AUTHORIZATION_AND_IMAGE_PRIVACY_AUDIT.md#2-who-can-open-what).

**Until then:** do not create users with the role `AGRONOMIST`. No path of the backend creates them, only a change in the database by hand.

## 4. Results

| Check | Today | With the patch |
| --- | --- | --- |
| Other farmer, no login, forged role, forged request ID | Refused | Refused |
| Agronomist without an order | **Opens all five** | **Opens all five** (decision 4) |
| Access is written down | No | Yes |
| Photo without place and camera | No | Yes |
| Photo right way up and unchanged | Yes | Yes |

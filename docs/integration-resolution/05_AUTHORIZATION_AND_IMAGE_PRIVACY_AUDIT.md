# Integration — Access rights and photo privacy

For: Member 2 (owner), Member 1 and the project lead. Date: 27 December 2026.

**Farmers are well separated from each other. But an agronomist can open every farm, photo and profile, nothing is written down, and photos keep the
place where they were taken. All three are confirmed with the running backend. This page is a technical check, not a legal one.**

## 1. At a glance

| Item | Answer |
| --- | --- |
| Findings | 3 gaps: role without limits, no record of access, camera data in photos |
| Evidence | [Results](e2e/results_today.json), topics "access" and "photo privacy" |
| Owner | Member 2 |
| Required action | Sections 3 to 5 |
| Implementation status | Not started. There is no patch from us |
| Test evidence | 6 checks for access, 2 for photos. 5 of 8 pass |
| Remaining blockers | Decision 15: what may an agronomist see? Decision 3: how is an expert identified? |
| Approval status | None received |

## 2. Who can open what

Tested with made-up users. "Opens" means farm, photo, photo data, prediction and profile of a farmer.

| Who | Result | As it should be |
| --- | --- | --- |
| No login | `401` for everything | Yes |
| Owner | Opens own data | Yes |
| Other farmer | Opens nothing, and cannot use the photo for a prediction | Yes |
| Agronomist | **Opens all five**, also phone number and coordinates | No |
| Administrator | Opens all five | Possible, but it must be written down |
| New user who asks for the role `ADMIN` | Becomes `FARMER` | Yes |

No path of the backend gives out roles. Agronomists exist only if someone changes the database by hand. **So the gap has no effect today, unless such a
user already exists.** We did not look into the real database.

| Place in the code | Rule today |
| --- | --- |
| [storage.service.ts](../../backend/src/services/storage.service.ts), lines 39 to 51 | `AGRONOMIST` reads every photo |
| [farm.service.ts](../../backend/src/services/farm.service.ts), lines 58 to 70 | `AGRONOMIST` reads every farm |
| [crop.service.ts](../../backend/src/services/crop.service.ts), from line 32 | `AGRONOMIST` reads every crop |
| [prediction.service.ts](../../backend/src/services/prediction.service.ts), from line 34 | `AGRONOMIST` reads every prediction |
| [user.service.ts](../../backend/src/services/user.service.ts), lines 103 to 113 | `AGRONOMIST` reads every profile |

## 3. Proposal for access

| # | Rule | Test |
| --- | --- | --- |
| 1 | An agronomist opens only records with a valid order: who, which farm, until when | Without an order: `403` |
| 2 | Name, phone number and exact place are not part of an order | They are missing in the answer |
| 3 | A reviewer of photos sees the photo and the crop, but no farmer and no answer of the model | They are missing in the answer |
| 4 | Whoever writes a text may not approve it | Own text: `403` |
| 5 | Every access by an agronomist or administrator is written down | A row exists for each access |
| 6 | Only administrators give out roles, and this is written down | Others: `403` |

Until decision 15 we suggest one safe step: do not create users with the role `AGRONOMIST`.

Rules 3 and 4 come from the [Phase 9 handoff](../agricultural-validation/phase-9-gujarat-field-validation/12_MEMBER_2_INTEGRATION_HANDOFF.md).
**No expert has been named, and we name none.**

## 4. Photos

| Question | Answer |
| --- | --- |
| Does the stored photo hold the place? | Yes. Place and camera name of the test photo were still in the file |
| Who gets the file? | Everybody who may open the photo |
| Does the AI service store photos? | No. Its log holds no file name and no place |
| Does the AI service need the camera data? | Only one value: **the rotation**. It turns the photo with it ([image_validation.py](../../ai-service/app/utils/image_validation.py), line 56) |

**Be careful:** if the rotation is removed as well, photos arrive turned and the result can change. There are two ways:

| Way | Good | Bad |
| --- | --- | --- |
| A: remove all camera data except the rotation, without saving the picture again | The picture stays exactly the same, and so does the result | Needs care for each file type |
| B: turn the picture, save it again without any data | Simple | The picture changes a little, and so can the result |

**Our view:** A. If you choose B, tell Member 1 first, so that we can compare the results before and after.

| # | Work for Member 2 | Test |
| --- | --- | --- |
| 1 | Clean new photos before they are stored | No place, no camera name, right way up |
| 2 | Cover JPEG, PNG and WebP, and the second pictures and previews inside a file | One test photo for each |
| 3 | Decide what happens to photos already stored. Make a backup first | Number before and after |
| 4 | Tell users in the app what is stored | Text agreed with the project lead |

We did not open, change or count the uploads on this computer.

## 5. Other points

- The backend log holds no password, token, phone number or email address (tested).
- How long photos are kept and how a user deletes them is not decided. This belongs to the project lead.

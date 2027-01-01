# Five open security decisions

For: the project lead and Member 2. Date: 27 December 2026.

**Nothing on this page is applied. Proposals 1 and 2 have tested patches. With both, 76 of 78 checks with the real app pass, instead of 70. The last two open checks are proposals 3 and 4.**

| # | Topic | Who decides | Recommendation | Ready? |
| --- | --- | --- | --- | --- |
| 1 | Key for the AI service | Project lead, Member 1, Member 2 for the servers | Yes, before anybody else can reach the service | Patch, tested |
| 2 | Photo privacy and access log | Member 2 | Yes, before real farmers upload photos | Patch, tested |
| 3 | Same photo sent twice | Member 2 | App sends the request key. Later a table for photos | Design |
| 4 | What an agronomist may open | Project lead | Nothing, until farms are assigned | Design |
| 5 | Two database migrations | Project lead | Approve, with conditions. **They are already in `main`** | Tested on a temporary database |

## 1. Key for the AI service

**Today:** the backend sends its key, but the AI service does not check it. Whoever reaches the port can use the models, and read `/models` and `/metrics`.
The advisory is not affected. It has its own signature.

**Proposal:** [member1-service-key.patch](../../integration-resolution/proposals/member1-service-key.patch). A missing or wrong key gives 401. Two keys can be valid while a key is being changed. `/health` and `/ready` stay open.

| Point | Effect |
| --- | --- |
| Order | First the key on both servers, then `AI_REQUIRE_API_KEY=true`. Otherwise every prediction fails |
| Default | The patch alone changes nothing. Without a key the service stays open and writes a warning |
| Needs also | The AI port must not be open to the internet. https if the two run on different computers |
| Small fault in the merged backend | If the key is wrong, the error text names the setting `AI_SERVICE_API_KEY`. The app should show a general text |

## 2. Photo privacy and access log

**Today:** a photo keeps its GPS place and camera name, also when somebody else opens it. The new audit table of Member 2 records logins, changes and uploads,
but not who **opened** the record of another person, or who was refused.

**Proposal:** [member2-photo-privacy-access-log-rev2.patch](member2-photo-privacy-access-log-rev2.patch). It replaces the older patch, which no longer fits.

| Part | What it does |
| --- | --- |
| Photo | Removes place, time, camera name and comments when a photo is stored, and when an older photo is opened. The picture and its rotation stay the same |
| Access | Opened and refused records of other people go into the log and into the audit table of Member 2. Only IDs |
| Request ID | Dropped, because the branch of Member 2 already does it |

Stored originals of earlier photos still hold the place. Cleaning them is a separate decision, because it changes files for good.

## 3. The same photo sent twice

**Today:** a photo can belong to one prediction only. A second prediction takes it away from the first. The farmer then sees an old result without its photo.
The result itself is not mixed up.

| Step | What | Database |
| --- | --- | --- |
| Now | The app sends a new `Idempotency-Key` for each press of the button, and the same one for a repeat | Uses the migration of Member 2 |
| Now | The backend compares photo, farm, field and crop. This is part of the merged candidate, see [report](../25_BRANCH_RECONCILIATION_AND_INTEGRATION_AUDIT.md) | None |
| Later | A table that connects photos and predictions, so that both keep the photo | New migration |

Not recommended: returning an old result because the picture is the same. Farm, crop or model can be different.

Open: how long a key is valid. We suggest 24 hours. Today it is valid for as long as the prediction exists.

## 4. What an agronomist may open

**Today:** an account with the role `AGRONOMIST` opens farm, photo, prediction and profile of **every** farmer, with phone number and place. The new device pages refuse agronomists.

| Option | Security | Effort |
| --- | --- | --- |
| **A. No access until farms are assigned (recommended now)** | Best | Small: five places in the backend |
| B. Access only to assigned farms, for a limited time, checked for each request | Good, and needed for real work | New table, new pages, migration |
| C. Leave it as it is | Every such account opens all farmer data | None |

Recommended: A now, B before the first agronomist works with the app. Until then, nobody should get this role.
Rules for B are in the [earlier design](../../integration-resolution/17_AUTHORIZATION_AND_PRIVACY_FIX_REPORT.md).

## 5. The two migrations of Member 2

| Migration | Adds |
| --- | --- |
| `20261227000000_security_audit_and_storage_reliability` | Table `audit_logs`, 6 indexes on existing tables |
| `20261227010000_ai_idempotency_and_iot_device_management` | Request key for predictions, table `device_credentials`, new columns for devices and sensors, 3 new values in lists |

**They are already in `main`, and the backend container runs all migrations at every start.** So the next deployment from `main` changes the database. If the approval is still open,
do not deploy from `main` to a database with real data.

| Checked on a temporary database with old rows | Result |
| --- | --- |
| Both run, a second start changes nothing | Passed |
| Old users, farms, predictions, devices and sensors | Unchanged |
| Database and `schema.prisma` agree | Passed |

| Risk | Recommendation |
| --- | --- |
| No way back is written. The new list values cannot simply be removed in PostgreSQL | Backup before the first run |
| Creating the indexes stops writing for a short time | No problem for small tables |
| `audit_logs` stores IP address and browser. It has no time limit, and rows stay when a user is deleted | Decide how long to keep them. We suggest 90 days |
| Old devices have no secret and cannot sign in | Make a new secret for each |

**Recommendation:** approve both, after a backup and a decision on how long audit rows are kept.

## Answer

| # | Decision | By | Date |
| --- | --- | --- | --- |
| 1 | | | |
| 2 | | | |
| 3 | | | |
| 4 | | | |
| 5 | | | |

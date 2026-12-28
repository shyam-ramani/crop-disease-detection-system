# 32. Where photos and logs are stored: project-wide inventory

For: the project lead, Member 1 and Member 2. Date: 27 December 2026.

**Status: PARTIAL INVENTORY, READ ONLY. This computer was examined. Databases, Docker storage, Member 2's computer and any server were not accessible.**

## 1. Summary

> 1. **The stored uploads are the smaller problem.** The 74 photos in `backend/uploads` hold no GPS position, camera name, owner or time.
> 2. **The downloaded research photos are the larger one.** 3,236 of 72,202 hold a GPS position, and 5,957 hold a position, camera, owner or time. They come from public collections, are only on this computer and are not in Git.
> 3. **Original file names are still kept and passed on.** They are in the database, go to the AI service and are given to everybody who may open the photo.
> 4. **No log file of the backend or the AI service exists here.** Both write only to the console. What other computers kept is unknown.
> 5. **[Document 31](31_EXISTING_PHOTOS_INVENTORY_AND_REMEDIATION_PROPOSAL.md) needs two corrections:** it named no backups, but drive `D:` has six backup or review folders. It also did not look at the research photos.

30 places were found. 17 were inspected, 4 in part, and 9 were not accessible.

"GPS position" means that latitude and longitude are both filled in. Whether a position is correct or belongs to a farm was not checked. This report shows only numbers, no names, positions or other values.

## 2. Register of places

Inspected: **Yes**, **Part**, or **NOT_ACCESSIBLE**. The risk classes are explained in section 9.

| # | Place | Kind | Inspected | Found | Risk |
| ---: | --- | --- | --- | --- | --- |
| 1 | `backend/uploads` | Uploaded photos | Yes | 74 photos, 7.9 MB | MEDIUM |
| 2 | `ml/datasets/raw` | Research photos | Yes | 72,202 photos, 13.5 GB | **HIGH** |
| 3 | Archives in `ml/datasets/raw` | 29 zip, rar and 7z files | Part | 14.0 GB. Zip files list 36,129 photos | **HIGH** |
| 4 | `ml/datasets/processed` | Training photos | Yes | 13,658 photos, 292 MB | MEDIUM |
| 5 | `ml/v3_candidate/data/cache` | Reduced copies | Yes | 12,653 photos, 298 MB | MEDIUM |
| 6 | Reports in `ml` and `docs` | Diagrams, screenshots | Yes | 41 pictures, 3.8 MB | LOW |
| 7 | `ai-service/tests/fixtures` | Test photos, public in Git | Yes | 3 photos, 72 KB | MEDIUM |
| 8 | Git history and fetched branches | Repository | Yes | No other photos than 6 and 7. No log or dump | LOW |
| 9 | `D:\SmartCropHealth_*` | 6 backup and review folders | Yes | 162 photos, 40 MB. Also models and tables | MEDIUM |
| 10 | `Downloads\cropped.rar` | Copy of a research archive | Part | 367 MB, same size as one in 3. Not opened | UNKNOWN |
| 11 | Scratch folder of the coding assistant | Working copies, test logs | Yes | 3,403 photos, 297 MB, and 161 logs | **HIGH** |
| 12 | Session records of the coding assistant | Text of commands and results | Part | 3 files, 141 MB | **HIGH** |
| 13 | Temporary folders of tests | Uploads of test runs | Yes | None left | LOW |
| 14 | `ml/v3_candidate/logs` | Training logs | Yes | 5 files, 11 KB | LOW |
| 15 | PostgreSQL 16, server log | Database log | Yes | 37 files, 1.6 MB | LOW |
| 16 | PostgreSQL 19, server log | Database log | Yes | 12 files, 7 KB | LOW |
| 17 | Log files of backend, AI service and app | Application logs | Yes | None. Console only | LOW |
| 18 | S3 storage | Cloud storage | Yes | A placeholder in the code. No bucket, no library | LOW |
| 19 | Error tracking, external log services | External | Yes | None in code or packages | LOW |
| 20 | OneDrive folder on this computer | Synchronised files | Yes, by name | No project files down to 6 levels | LOW |
| 21 | GitHub Actions artifacts | Build results | Part | 33, 5.8 MB, kept 14 days. By configuration only code | LOW |
| 22 | PostgreSQL 16, data | File names, sessions | NOT_ACCESSIBLE | Needs a password | UNKNOWN |
| 23 | PostgreSQL 19, data | Unknown if used | NOT_ACCESSIBLE | Needs a password | UNKNOWN |
| 24 | Docker volume `backend_uploads` | Uploaded photos | NOT_ACCESSIBLE | No Docker on this computer | UNKNOWN |
| 25 | Docker volume `postgres_data` | Database | NOT_ACCESSIBLE | Same | UNKNOWN |
| 26 | Docker container logs | Logs of backend, web server and database | NOT_ACCESSIBLE | Same. No size limit or rotation is configured | UNKNOWN |
| 27 | GitHub Actions run logs | Build logs, 70 runs | NOT_ACCESSIBLE | Needs a login | UNKNOWN |
| 28 | Member 2's computer | Uploads, database, logs | NOT_ACCESSIBLE | | UNKNOWN |
| 29 | Staging or production server | Everything | NOT_ACCESSIBLE | None is named in the repository. GitHub lists no deployment | UNKNOWN |
| 30 | Recycle bins and Windows backups | Deleted or old files | NOT_ACCESSIBLE | Not opened: private files may be in them | UNKNOWN |

`backend/.env` was not read, because it holds passwords. If it sets another upload folder, that folder is missing here.

## 3. Photos

All photos in these places were opened and counted.

| Place | Photos | Any EXIF | GPS position | Camera | Owner | Time | Position, camera, owner, time or serial number |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `backend/uploads` | 74 | 21 | 0 | 0 | 0 | 0 | 0 |
| Raw: chilli | 34,721 | 1,375 | 279 | 1,345 | 3 | 1,363 | 1,364 |
| Raw: cotton | 16,090 | 2,265 | 2,138 | 2,265 | 0 | 2,265 | 2,265 |
| Raw: groundnut | 15,769 | 305 | 0 | 0 | 0 | 5 | 5 |
| Raw: PlantDoc | 2,486 | 1,056 | 63 | 524 | 213 | 656 | 808 |
| Raw: wheat | 1,866 | 407 | 0 | 407 | 0 | 407 | 407 |
| Raw: tomato | 1,136 | 1,103 | 755 | 1,103 | 0 | 1,103 | 1,103 |
| Raw: not plants | 134 | 5 | 1 | 5 | 4 | 5 | 5 |
| **Raw, all** | **72,202** | **6,516** | **3,236** | **5,649** | **220** | **5,804** | **5,957** |
| Processed | 13,658 | 0 | 0 | 0 | 0 | 0 | 0 |
| Reduced copies (V3) | 12,653 | 0 | 0 | 0 | 0 | 0 | 0 |
| Diagrams and screenshots | 41 | 0 | 0 | 0 | 0 | 0 | 0 |
| Test photos in Git | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| Backups on `D:` | 162 | 0 | 0 | 0 | 0 | 0 | 0 |
| Assistant scratch folder | 3,403 | 261 | 4 | 194 | 1 | 9 | 195 |

- **All: 102,196 photos.** Many are copies of each other.
- The scratch folder holds copies of research photos and test photos with invented values. They were not separated.
- Photos inside archives were not opened. The unpacked copies are counted above.

**The 74 uploads:** they belong to two user accounts and were stored between 21 and 27 December. There are only 16 different pictures. 6 files are the same as research photos. For the other 68 the origin is not known: they may be own tests or photos of farmers.

## 4. Logs

| Place | Files | Metadata of photos |
| --- | ---: | --- |
| Training logs | 5 | None found |
| PostgreSQL 16 and 19 | 49 | None found. The project's database and photo table are not mentioned |
| Assistant scratch folder | 161 | Yes: 4 files, from the tests for [document 29](29_IMAGE_METADATA_LOGGING_PRIVACY_FIX_REPORT.md) with invented camera data on research photos. Real values of these photos cannot be ruled out |
| Assistant session records | 3 | Many mentions of EXIF, GPS, file names and mail addresses. Mostly code and reports, not checked one by one |

- **218 log files, 144 MB,** of which the assistant's records are 141 MB.
- The files were searched for words such as EXIF, GPS and latitude, pairs of coordinates, mail addresses, photo names and table names.
- **Backend, AI service and web server write to the console.** Text in open or closed terminal windows was not examined. If somebody saved it to a file elsewhere, it is not in this inventory.
- There is no separate audit log. The database stores the IP address and browser of each login. That is personal data, but not photo metadata.

## 5. Backups and other environments

| Item | Finding |
| --- | --- |
| `D:\SmartCropHealth_Model_Backup_…` | Models and configuration. No photos |
| `D:\SmartCropHealth_Docs_Backup_…` | Three documents. No photos |
| `D:\SmartCropHealth_Expert_Trial_…`, `…_Leaf_Spot_Review_…` | 162 photos with neutral case names, no metadata. Whether they were given to anyone is not known here |
| Two `…_KEY_DO_NOT_SEND_…` folders | Tables that connect case names with the original files. Not a metadata risk, but they must not be sent |
| Database dumps | None found in the project or on `D:` |
| Docker | Configured in `docker-compose.yml`. Not installed here |
| Staging, production | No address, provider or deployment found |
| GitHub | The repository is public. Photos in it: 3 test photos without metadata, and diagrams |

## 6. Metadata findings

**Confirmed**

1. 5,957 research photos hold identifying metadata, 3,236 with a GPS position. The publishers made these files public. Git ignores the folder.
2. The processed training photos, the V3 copies, the backups and the photos in Git hold none.
3. An upload from before the cleaning is given out as it was stored. In this folder that shows no position, camera, owner or time. Three files name a program in the field "Software".
4. The public table `ml/experiments/e5b2/data/non_plant_manifest.csv` names 294 authors of photos from Wikimedia Commons. This looks intended, because the licences ask for the name. It should not be removed without a check of the licences.

5. Not photo metadata, but found on the way: tracked files hold about 20 mail addresses of institutes and persons, mostly in the documents for field validation. Because the repository is public, somebody should check that each may be shown.

**Not confirmed, only possible**

- Metadata in the databases, on other computers and in container logs.
- Metadata in photos inside archives that were not unpacked completely.

**The cleaning of new uploads was checked again:**

| Question | Result |
| --- | --- |
| Cleaned before storage? | Yes. It is the only way to the storage |
| Same bytes stored and sent to the AI service? | Yes, compared in tests |
| Older photos cleaned in memory before a new prediction? | Yes. The file and the download stay as they were |
| Original kept after a failure? | No, also not when the cleaning itself fails |
| Original file name protected? | **No.** See section 7 |

The code was read and its 66 tests were run again: all passed.

## 7. File names

| Where the original name of an upload goes | State |
| --- | --- |
| Name of the stored file | Good: a random number. True for all 74 |
| Database, `crop_images.original_filename` | Kept. Special characters are replaced, but a name or date stays readable |
| Answers of the backend and the download | Given to the owner, administrators and agronomists |
| AI service | Sent with each prediction. It only checks that a name exists. It does not store or log it |
| App | Not shown |

How many names in the database are identifying could not be counted.

| Files on this computer | With a date | With a messenger or screenshot name |
| --- | ---: | ---: |
| Research photos: chilli | 1,219 | 0 |
| Research photos: PlantDoc | 53 | 2 |
| Uploads, processed, Git, backups | 0 | 0 |

The search also looks for telephone numbers and mail addresses. It had 8 hits in PlantDoc, which were not checked, and 1 in the uploads and 350 in the V3 copies, where the names are random numbers and the hits are by chance. Names of persons cannot be found this way.

## 8. Not accessible

Places 22 to 30. In short: both databases, everything in Docker, the logs of GitHub Actions, Member 2's computer, any server, recycle bins and Windows backups. No password was looked for or tried.

**So this inventory is not complete.** Places 22, 24 and 28 matter most, because real uploads and their file names would be there.

## 9. Risk classes

| Class | Meaning | Places |
| --- | --- | --- |
| **HIGH** | Holds or may hold identifying metadata | 2, 3, 11, 12 |
| MEDIUM | Photos exist, no sensitive metadata found | 1, 4, 5, 7, 9 |
| LOW | No relevant photo or log data found | 6, 8, 13 to 21 |
| UNKNOWN | Not accessible or not examined enough | 10, 22 to 30 |

- 2 is confirmed. 3 is an assumption, because the archives are the source of 2.
- 11 holds confirmed metadata, but at least a part is invented. 12 is an assumption.
- The class is about metadata only. What a photo shows, for example a person or a house, was not examined.

## 10. Recommended steps, in order

Nothing here was done. Each step needs an approval.

| # | Step | Who | Changes data? |
| ---: | --- | --- | --- |
| 1 | Run the same count on Member 2's computer and on every server or Docker host | Member 2 | No |
| 2 | Count identifying file names in `crop_images`, as numbers only | Member 2 | No |
| 3 | Store and send a neutral name for new uploads | Member 2 | Code, no new column |
| 4 | Clean older photos when they are downloaded | Member 2 | Code only, files stay |
| 5 | Set one rule for research photos: never publish, send or copy the raw folder. Share only processed photos | Project lead | No |
| 6 | Ask where the 68 uploads of unknown origin come from. If they are tests, decide whether to keep them | Both members | Later |
| 7 | Decide about the scratch folder and session records of the coding assistant | Project lead | Deletes, if approved |
| 8 | Set size and age limits for container logs before any real use | Member 2 | Configuration |
| 9 | Clean stored photos and old file names, after 1 and 2, as in document 31 | Both members | Yes |

Cleaning the raw research photos is not recommended now. The project's records contain checksums of the original files, and those would no longer match.

## 11. Information needed from the project lead

1. Has the application ever run on another computer or server? Where, and with which upload folder?
2. Has any real farmer used it, or are all 74 uploads tests?
3. Which of the two PostgreSQL servers does the project use? Who may run a read-only count there?
4. Was the AI service ever run with `LOG_LEVEL=DEBUG` and real photos, and was the output saved?
5. Were the two review folders on `D:` given to anyone? Are there more copies?
6. Does `backend/.env` set another upload folder? Only yes or no and the path are needed, no passwords.
7. Are there backups of this computer, for example in Windows or on another drive?
8. How long should uploads, logs and backups be kept?

## 12. Nothing was changed

- No existing file was changed, renamed, moved or deleted. Checksums of all project files that Git does not ignore, and names, sizes and times of the 74 uploads, are the same before and after.
- For the large research folders there was no such comparison. The program that counted only opens files for reading.
- No database was opened. Nothing was uploaded. The public GitHub interface was asked for the number and names of build results.
- Nothing was committed, pushed or deployed. The only new project file is this document.

**This inventory does not show that the application is privacy compliant.**

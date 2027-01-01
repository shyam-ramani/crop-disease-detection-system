# 31. Photos and logs from before the cleaning: inventory and proposal

For: the project lead and Member 2. Date: 27 December 2026.

**Status: PROPOSAL. Nothing here has been carried out. Each step needs its own approval.**

[Document 30](30_BACKEND_IMAGE_SANITIZATION_REPORT.md) cleans new uploads. This document is about everything stored before.

## 1. Inventory

Only this computer was examined, read only. Only counts were written down.

| Where | Found | Risk |
| --- | --- | --- |
| `backend/uploads` | 74 files. 21 with EXIF data, 0 with a GPS position, 0 with a camera name | Low here |
| Docker storage `backend_uploads` | Not examined | Unknown |
| Other computers, test servers, a production server | Not known, not examined | **Unknown. This is the main question** |
| Table `crop_images` | Not read. From the schema: it holds file name, size and checksum, no EXIF or GPS fields | File names may hold dates or names |
| Table `predictions` | Not read. The AI service sends no photo metadata in its answers | Low |
| Backups of folders and database | None known in the project | Unknown |
| Old logs of the AI service with `LOG_LEVEL=DEBUG` | None found in the project folder | Unknown elsewhere |

## 2. Proposal for stored photos

1. **Count first.** Run a read-only count on each place, like the one above. If no file holds metadata, stop here.
2. **Decide about backups** before anything is changed: a backup keeps the metadata, no backup means no way back.
3. **Clean a copy** of the folder with the same function as for new uploads. Compare number, width and height.
4. **Replace file by file**, and set `size_bytes` and `checksum` of the row in the same step. No column has to be added.
5. **Keep a list** of files that cannot be cleaned. A person decides about them. Do not delete them automatically.
6. **Remove the old copies and old backups** after a period that the project lead sets.

Old predictions stay as they are. They were made with the photo as it was then, and must not be calculated again without a reason.

Until this is done, a person who may open an old photo gets it with its metadata. Cleaning at download would close this without changing a file. It is a small change in the backend and could be approved separately.

## 3. Proposal for old logs

1. Ask everyone who ran the AI service whether `DEBUG` was ever on with real photos.
2. If yes, search those files for camera and GPS fields, and note only the number of hits.
3. The project lead decides about deleting. Include copies in chat messages and tickets.

## 4. Decisions needed

| Decision | Who |
| --- | --- |
| Where are photos and logs stored besides this computer? | Project lead, both members |
| May the read-only count run there? | Project lead |
| May stored files, `size_bytes` and `checksum` be changed? | Project lead, Member 2 |
| How long may backups with the original photos exist? | Project lead |
| Should photos be cleaned at download until then? | Member 2 |

# 30. Cleaning uploaded photos before storage and inference: report

For: the project lead, Member 1, Member 2 and reviewers. Date: 27 December 2026.

**Status: IMPLEMENTED_AND_TESTED for new uploads. Not committed, not deployed. Photos stored earlier are unchanged.**

> 1. **New photos are stored without GPS, camera, owner and time.** The backend turns each photo upright, encodes it again and stores only this clean copy. If that fails, the upload is refused and nothing is kept.
> 2. **The AI service gets exactly the stored file.** Tests compare the bytes.
> 3. **Predictions change a little, not zero.** With V1, 1,418 of 1,424 photos kept the same class, and 4 changed between "shown" and "held back". No shown disease turned into another one. One of the 4 is unwelcome: see section 7.
> 4. **This does not make the application privacy compliant.** Old photos, file names and other points are open: see sections 10 and 11.

Member 2 owns the backend. The project lead's instruction for this task states that Member 2 approved the change.

## 1. Cause and earlier behaviour

The backend checked only the first bytes of an uploaded file and then stored the file as it was. EXIF, GPS position, camera, owner and time stayed in it. The same file was sent to the AI service and given to everybody who may open the photo.

Every upload goes through one function, `uploadCropImage`, and every prediction reads the stored file. So one step before storage covers both.

## 2. Files

| File | Change |
| --- | --- |
| [image-sanitizer.service.ts](../../../backend/src/services/image-sanitizer.service.ts) | New: the cleaning |
| [storage.service.ts](../../../backend/src/services/storage.service.ts) | Cleans before storing. Size and checksum belong to the clean file |
| [prediction.service.ts](../../../backend/src/services/prediction.service.ts) | Cleans photos from before this change in memory, before they go to the AI service |
| [package.json](../../../backend/package.json), `package-lock.json` | New library `sharp` 0.35 (Apache-2.0, about 21 MB installed). The backend had nothing that can decode a photo |
| [image-sanitizer.test.ts](../../../backend/tests/unit/image-sanitizer.test.ts), [upload-sanitization.test.ts](../../../backend/tests/integration/upload-sanitization.test.ts), [images.ts](../../../backend/tests/helpers/images.ts) | New tests and their photos |
| Four existing test files | See below |
| [Document 29](29_IMAGE_METADATA_LOGGING_PRIVACY_FIX_REPORT.md) | One sentence added that points here |
| [Document 31](31_EXISTING_PHOTOS_INVENTORY_AND_REMEDIATION_PROPOSAL.md) | New: photos stored earlier |

**Existing tests:** `uploads`, `e2e-flow`, `predictions` and `upload-and-storage` used "photos" of 4 to 16 bytes that no program can open. Such files must now be refused, so these tests got a real small PNG. What they check did not change.

No database change, no new setting, no change in the AI service, the app, the models, the limits for confidence or shadow mode.

## 3. How it works

1. The upload limit (5 MB) and the first bytes are checked as before. The declared type must match.
2. The library reads the real format. Only JPEG, PNG and WebP pass.
3. Size limits are those of the AI service: at most 50 million pixels, each side at least 32, sides at most 20 to 1. Photos outside them were refused before too, but only at the prediction.
4. The photo is decoded, turned upright and encoded again. The library writes no metadata.
5. The result is read again completely. Format, width, height and "no metadata" must be right.
6. Only then the clean copy is stored. The original exists only in memory during the request.

| Case | Answer |
| --- | --- |
| Damaged, cut, wrong type, too small, too thin, too many pixels | 400 |
| Over 5 MB, or the clean copy would be over 10 MB even at lower quality | 413 |
| The result does not pass the check in step 5, or an unexpected fault | 500 |

There is no path that stores the original. Error texts of the library are not passed on or logged.

## 4. Formats

| Format | Encoding | Loss |
| --- | --- | --- |
| JPEG | Quality 95 with full colour resolution. 90 or 85 only if the file would be over 10 MB | Very small |
| PNG | PNG | None |
| WebP without loss | WebP without loss | None |
| Other WebP | Quality 95, as for JPEG | Very small |

- Files with several pictures (previews in phone JPEGs, animations) keep only the first one. The AI service also used only the first.
- Colour profiles are removed and **not** applied. The models have always received the plain numbers of the file, and they still do. Photos of phones with a wide colour range may look slightly paler in the app.

## 5. Metadata: what was verified

Each format was tested alone, with invented values in EXIF, GPS, XMP and, for JPEG and PNG, comments and, for JPEG, data behind the end of the picture.

| Removed | JPEG | PNG | WebP |
| --- | --- | --- | --- |
| GPS position and date | Yes | Yes | Yes |
| Camera maker, model, serial number | Yes | Yes | Yes |
| Owner, copyright | Yes | Yes | Yes |
| Time of the photo | Yes | Yes | Yes |
| XMP, comments, colour profile | Yes | Yes | Yes |

The tests do not only look for known values. They also list every part of the clean file, and only parts of the picture itself are allowed.

## 6. Orientation and quality

All 8 EXIF orientations are tested for all 3 formats. Width, height and picture match what a viewer showed before.

Measured on 1,424 JPEG photos of the project's own test data. PSNR compares two pictures; above about 40 dB people normally see no difference.

| Photos | Number | PSNR, middle | PSNR, worst | File size | Time for one |
| --- | ---: | ---: | ---: | ---: | ---: |
| Test split of the models (small photos) | 1,204 | 48.6 dB | 43.3 dB | 1.13 times | 27 ms |
| The full-size originals of some of them | 110 | 52.1 dB | 45.7 dB | 1.43 times | 123 ms |
| Full-size, saved sideways with a rotation mark | 110 | 49.8 dB | 42.7 dB | 1.40 times | 147 ms |

No photo was refused. A 12 megapixel photo made for the test took about 0.8 seconds.

## 7. Predictions before and after

Each of the 1,424 photos went to the real models twice: as uploaded and as cleaned by the real function. No photo of a farmer was used. Labels are those of the publishers.

| | V1 (in use) | V2 (off, for information) |
| --- | ---: | ---: |
| Same top class | 1,418 (99.6 %) | 1,416 (99.4 %) |
| Same status and same shown result | 1,420 (99.7 %) | 1,411 (99.1 %) |
| Same three classes in the top 3 | 1,367 (96.0 %) | 1,347 (94.6 %) |
| Same three in the same order | 1,332 (93.5 %) | 1,309 (91.9 %) |
| Largest change in confidence | 0.082 | 0.059 |
| Right on the test split, cotton (492) | 482, then 483 | 455, then 455 |
| Right on the test split, groundnut (712) | 661, then 660 | 621, then 617 |

For the 220 full-size photos, which are closest to a real upload, V1 changed no class and no status.

**V1: every difference was looked at.**

- The 6 changed classes all had a confidence of 0.51 to 0.60 before. All were held back before and after, so nobody would have seen a name.
- 4 photos crossed the limit of 0.70:

| Publisher's label | Before | After |
| --- | --- | --- |
| Bacterial blight | Same class, 0.698, held back | 0.713, shown |
| Early leaf spot | Same class, 0.738, shown | 0.688, held back |
| Early leaf spot | Same class, 0.700, shown | 0.629, held back |
| **Alternaria leaf spot** | "Healthy", 0.700, held back | **"Healthy", 0.706, shown** |

The last one is a wrong "healthy" that a farmer would now see. The model was wrong before as well; the cleaning moved it over the limit by 0.007. The limit was not changed.

**V2:** 13 photos changed their status. In 6 of them V2 now answers `UNKNOWN`. All 6 were just below its limit for unfamiliar photos before (1.247 to 1.264, limit 1.278). The other 7 crossed a limit for confidence. Cleaning makes V2 slightly stricter: `UNKNOWN` rose from 69 to 75 of 822 groundnut photos. This should be known before any decision about V2.

**Would a higher quality help?** Quality 98 was tried on the 712 small groundnut photos. V1 changed 2 classes instead of 5, but 5 statuses instead of 3, with larger files. That is no clear gain, so 95 stays.

These numbers show that cleaning changes little. They do not show that the models are right in the field.

## 8. Security tests

66 new tests, all passed.

| Topic | Tested |
| --- | --- |
| GPS, maker, model, owner, time removed | JPEG, PNG, WebP, each alone |
| Orientation, width and height, RGB, grey, CMYK, transparency, colour profile | Yes |
| False type: PNG named JPEG, GIF named PNG, SVG, TIFF, text behind a JPEG start | Refused, nothing kept |
| Cut and damaged files, only a file header | Refused, nothing kept |
| Over 5 MB (existing test), too many pixels in a small file | Refused |
| The cleaning fails | 500, nothing stored, no original, no internal text in the answer |
| Metadata or a wrong orientation were still in the result | Refused |
| One file on disk, clean, with its own size and checksum | Yes |
| The AI service gets exactly the stored bytes, V1 and V2 | Yes |
| An old photo is cleaned for the AI service, and its file is not changed | Yes |
| Backend log at the most detailed level, good and refused photos | No metadata found |

**Do the tests notice a broken cleaning?** It was broken on purpose in 16 ways, in a separate copy. The tests noticed 15. The last one removed the comparison of the format the library reads with the first bytes of the file. The other checks refuse the same files, so nothing changed.

## 9. Backend and whole system

| Suite | Passed | Skipped | Failed |
| --- | ---: | ---: | ---: |
| Backend (179 earlier tests and 66 new) | 245 | 0 | 0 |
| AI service, with contract, image and security tests | 1,382 | 2 | 0 |
| AI service again, with shadow mode on | 1,382 | 2 | 0 |
| ML | 976 | 0 | 0 |
| App | 25 | 0 | 0 |

Type check, code style and production build of the backend: no errors. The two skipped tests need a right to create links and a graphics card, and were skipped before too. All 52 model files are unchanged. V2, shadow mode and advice for farmers are still off by default.

**Whole way in one run** (real backend, own temporary database, real AI service, app in a browser): 68 checks good, 10 not. Upload, prediction, history and all pages of the app work.

- "A photo from the backend holds no place and no camera name" was a gap and is now good.
- 9 of the 10 open points were open before and have nothing to do with photos.
- **1 is new and follows from this task:** the check "The picture itself is unchanged" expects a sideways photo to stay sideways with its rotation mark, pixel for pixel. This task asked for the opposite. The check was not changed. Members 1 and 2 should decide its new wording.
- For the same reason, the photo part of the older proposal `member2-photo-privacy-access-log-rev2.patch` is replaced by this change. It must not be applied on top.

## 10. Photos stored earlier

Nothing was changed or deleted. The folder on this computer has 74 files. 21 hold EXIF data, none holds a GPS position or a camera name. Other computers and servers were not examined.

If an old photo is used for a new prediction, it is cleaned in memory first. **Whoever may open an old photo still gets it with its metadata.** The proposal is in [document 31](31_EXISTING_PHOTOS_INVENTORY_AND_REMEDIATION_PROPOSAL.md).

## 11. Limits and remaining gaps

| Gap | Note |
| --- | --- |
| Photos stored earlier, backups, old `DEBUG` logs | Document 31 |
| **File names** are stored and sent to the AI service, for example `IMG_20260815_0607.jpg` or a name of a person | Not part of this task. A neutral name would be a small change |
| What the picture shows: faces, houses, number plates | Not removed and not looked for |
| Direct calls to the AI service without the backend | It stores no photo, and its log is protected ([document 29](29_IMAGE_METADATA_LOGGING_PRIVACY_FIX_REPORT.md)) |
| The original is in the memory of the backend for a moment | It is never written to disk by the backend. A memory dump or a proxy in front was not examined |
| Storage in the cloud (S3) | Not built yet. It gets the clean copy through the same function |
| Orientation written only in XMP, not in EXIF | The AI service followed it, the cleaning does not. Rare, not measured |
| Many large uploads at the same time | Not measured. Decoding needs memory and time; the existing limit for requests still applies |
| The Docker image | Not built here. The lock file contains the library for Alpine Linux |

Consent, how long photos are kept and access rights were not examined. **Do not call the application privacy compliant because of this change.**

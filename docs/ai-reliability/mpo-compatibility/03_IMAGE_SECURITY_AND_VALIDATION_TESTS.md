# 03. Image safety tests

For the AI team. 26 December 2026. Status: **tested**.

> **Damaged, oversized and misleading files are still refused safely.** MPO files cannot make the service open extra pictures or use uncontrolled memory.

"Generated" means a file made by the test. "Real" means a camera photo. All tests are in [test_mpo_images.py](../../../ai-service/tests/test_mpo_images.py) or [test_api_contract.py](../../../ai-service/tests/test_api_contract.py).

| # | Case | Files | Result |
| --- | --- | --- | --- |
| 1, 2 | JPEG and PNG | Generated and real | Accepted |
| 3 | MPO list with one picture | Generated | Accepted as JPEG |
| 4 | MPO with 2, 3 and 13 pictures | Generated. Real: 3 pictures | Accepted, first picture |
| 5, 19 | MPO too small, or too long and thin | Generated | `400`, `IMAGE_TOO_SMALL` or `INVALID_DIMENSIONS` |
| 6 | MPO with rotation 1, 3, 6 and 8 | Generated | Same pixels as the rotated JPEG |
| 7 | Damaged MPO list: 4 billion pictures claimed, list too short, unknown type | Generated | The intact photo is read as JPEG |
| 8 | Cut off in the first picture, at four places | Generated | `400`, `INVALID_IMAGE` |
| 8 | Cut off in a later picture | Generated, and the PlantDoc photo | Accepted |
| 9 | Empty file | Generated | `400`, `EMPTY_FILE` |
| 10 | Random bytes named `.jpg` | Generated | `400`, `INVALID_IMAGE` |
| 11 | PNG named `.jpg` | Generated | Accepted: the content decides |
| 12 | JPEG named `.exe` | Generated | Accepted: the content decides |
| 13 | TIFF named `.jpg`, GIF named `.mpo`, BMP | Generated | `415`, `UNSUPPORTED_FORMAT` |
| 14 | MPO over the file limit | Generated and real | `413`, `FILE_TOO_LARGE` |
| 15 | MPO with 56 million pixels | Generated | `400`, `IMAGE_TOO_LARGE` |
| 15 | Second picture claims 4,295 million pixels | Generated | Accepted. That picture is never opened |
| 16 | 201 pictures, and a list of 4,000 | Generated | Accepted. The test fails if a second picture is opened |
| 17 | No file | Generated | `422`, `INVALID_REQUEST` |
| 18 | MPO with a wrong name and type | Generated | Accepted: the content decides |

**Mocks:** none replaces an image. Two tests lower a size limit for a moment, and one replaces the function that opens later pictures, to prove that nothing calls it.

**Errors** keep the format `success`, `error`, `error_code`. A test checks that a damaged MPO shows no path, program name or traceback.

**About names and types:** accepting a JPEG named `.exe` is the existing rule. The file is only decoded in memory, and the service neither saves nor runs it. The app and the backend also check the type that the browser declares.

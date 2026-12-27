# 05. Errors and rejections

For developers of both services. 26 December 2026.

## Two different things

- **Rejection:** the service worked, but the photo cannot be judged. V2 answers `200` with `success: false` and no disease.
- **Failure:** the service could not do its work, or the file was unusable. The status is `4xx` or `5xx`, with an `error_code`.

A failure never contains a prediction. V2's `INTERNAL_ERROR` is the one old exception: it is a failure sent with `200`. We kept it, because it is in the agreed contract and the backend turns it into `502`.

## Error codes

| Situation | Status | `error_code` | Changed? |
| --- | :---: | --- | --- |
| No file field | 422 | `INVALID_REQUEST` | |
| Empty file | 400 | `EMPTY_FILE` | |
| Not an image, or damaged | 400 | `INVALID_IMAGE` | |
| Side under 32 pixels | 400 | `IMAGE_TOO_SMALL` | |
| One side over 20 times the other | 400 | `INVALID_DIMENSIONS` | |
| Over 50 million pixels | 400 | `IMAGE_TOO_LARGE` | |
| File over 10 MB | 413 | `FILE_TOO_LARGE` | Now refused before reading, if the declared size is over 11 MB |
| Not JPEG, PNG or WebP | 415 | `UNSUPPORTED_FORMAT` | [MPO camera photos](mpo-compatibility/05_FINAL_MPO_COMPATIBILITY_REPORT.md) now count as JPEG |
| Unsupported crop | 404 | `UNSUPPORTED_CROP` | |
| V2 switched off | 404 | `V2_DISABLED` | |
| Model missing or not verified | 503 | `MODEL_UNAVAILABLE` | |
| Out of memory, on CPU or GPU | 503 | `INSUFFICIENT_MEMORY` | **New** |
| Prediction too slow | 504 | `INFERENCE_TIMEOUT` | **New** |
| Impossible model result | 500 | `INVALID_MODEL_OUTPUT` | **New** |
| Other model failure | 500 | `INFERENCE_FAILED` | |
| Anything unexpected | 500 | `INTERNAL_ERROR` | |

Error bodies hold only `success`, `error` and `error_code`. A `422` also has `detail`, without the submitted value. Details and tracebacks stay in the server log.

## Choices worth knowing

- **File name and declared type are ignored.** The real content decides, because phones and proxies often send a wrong type.
- **No GPU:** the service uses the CPU. `/health` shows which one is in use.
- **Time limit:** 12 seconds by default (`AI_INFERENCE_TIMEOUT_SECONDS`), so the answer comes before the backend's own 15-second limit. Upload and decoding time are not included.
- **Queued requests** that pass the limit never start.

## Limits

- A running PyTorch calculation cannot be stopped. The client gets `504` on time, and the next prediction waits until the old one ends.
- An upload that does not declare its size is still read in full before it is refused.
- Memory errors were simulated. We did not fill the computer's real memory.
- The AI service does not check an API key. Keep its port private.

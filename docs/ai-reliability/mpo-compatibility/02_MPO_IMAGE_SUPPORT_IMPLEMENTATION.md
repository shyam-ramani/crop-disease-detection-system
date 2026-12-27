# 02. How MPO photos are read now

For the AI team and Member 2. 26 December 2026. Status: **implemented and tested**.

> **One word was added to the list of allowed formats.** Everything after that check is the same as for JPEG.

```python
ALLOWED_FORMATS = {"JPEG", "MPO", "PNG", "WEBP"}
```

## Which picture is used

**Always the first one, and only that one.** The MPO standard puts the main photo first, and other programs show the same picture. The other pictures are never opened, so their number and their claimed size do not matter.

| File | Result |
| --- | --- |
| MPO with 2 or more pictures | First picture, reported as `MPO` in the log |
| The list names one picture | Read as a plain JPEG |
| The list is damaged, but the photo is intact | Read as a plain JPEG, as before |
| Damage in the first picture | `400`, `INVALID_IMAGE` |
| Damage only in later pictures | Accepted, because the photo itself is complete |

We set no limit on the number of pictures. Unopened pictures take no extra time or memory, beyond the file itself.

## What did not change

- Rotation, conversion to RGB, and the preparation for V1 and V2.
- Limits: 10 MB per file, 50 million pixels, at least 32 pixels per side, and sides that differ by at most 20 times.
- Error codes and messages. The `415` text still says "JPEG, PNG, WebP", because an MPO photo is a JPEG to its user.
- Models, settings, limits for confidence, V1 as the default, and V2 switched off.
- Dependencies. Pillow already had what we need.

## Files

| File | Change |
| --- | --- |
| [image_validation.py](../../../ai-service/app/utils/image_validation.py) | The format list, with a comment |
| [test_mpo_images.py](../../../ai-service/tests/test_mpo_images.py) | New: 29 tests |
| [benchmark_decoding.py](../../../ai-service/benchmarks/benchmark_decoding.py) | New: time and memory by format |
| [staging_trial.py](../../../ml/evaluation/staging_trial.py) | One comment updated |
| Error policy, API contract and V2 trial reports | Short notes |

To undo it, remove `"MPO"` from the list.

# 89: AI Service Production Readiness

**Date:** 2026-12-26. **Branch:** `phase-2-field-validation`.
**Status: READY FOR STAGING VALIDATION.** Not ready for farmers: there is no field data and no expert review yet.

Setup, artifact locations and commands: [ai-service/README.md](../../ai-service/README.md).
Request and response fields: [67_FASTAPI_API_CONTRACT.md](67_FASTAPI_API_CONTRACT.md).

## 1. Main findings

1. **V1's higher headline scores come mostly from photos it was trained on.** 347 of the 486 Cotton and 509 of the
   715 Groundnut test photos used for V2 were in V1's training split. On photos neither model trained on, V2 is
   slightly ahead on Cotton and level or slightly behind on Groundnut. Those samples are small (82 and 96), so the
   disease models should be treated as equivalent.
2. **The case for V2 is safety, not accuracy.** Given 200 photos of other crops, V1 named a cotton or groundnut
   disease with no low-confidence flag for 53. V2 rejected all 200.
3. **V1 can be fully confident about nonsense.** It labels random noise `bacterial_blight` with confidence 1.0.
   Confidence is not a check that the photo shows a supported crop.

## 2. V1 and V2 compared

| | V1 (default) | V2 (off by default) |
| --- | --- | --- |
| Stages | Disease model | Quality gate, crop/leaf gate, disease model, OOD check |
| Models | EfficientNet-B0 per crop | EfficientNet-B0 per crop (E3-A, E4) and MobileNetV3-Small gate |
| Preprocessing | Direct resize to 224x224 (distorts aspect ratio) | Resize short side to 256, centre crop 224 |
| Temperature | Cotton 1.0989, Groundnut 1.4766 | Cotton 0.6496, Groundnut 0.8007, gate 1.6212 |
| Low confidence | Below 0.70: flagged, label still returned | Same, and sets `requires_expert_review` |
| Blurry, dark or overexposed | Label returned with `quality_warnings` | `REJECTED_QUALITY`, no label |
| Wrong crop or not a plant | **Not detected** | Rejected, no label |
| Internal failure | `500` | `INTERNAL_ERROR`, no label |
| Artifact check | SHA-256 and config against `model_registry.json` | SHA-256 against committed configs |
| Missing artifact | That crop returns `503` | All of V2 returns `503`; V1 keeps working |
| Rollback | Restore files and registry entry | Turn the flag off and restart |

### Measured on held-out photos

`ml/evaluation/compare_v1_v2.py`, CPU, 1,401 photos. Full results, including per-class figures and reliability
bins, are in `ml/evaluation/v1_v2_comparison.json`. These are disease-model scores, before V2's gates.

| Photos | Metric | Cotton V1 | Cotton V2 | Groundnut V1 | Groundnut V2 |
| --- | --- | ---: | ---: | ---: | ---: |
| **Unseen by both** (82 / 96) | Accuracy | 0.9634 | 0.9756 | 0.9583 | 0.9583 |
| | Macro precision | 0.9598 | 0.9806 | 0.9726 | 0.9652 |
| | Macro recall | 0.9598 | 0.9689 | 0.9694 | 0.9679 |
| | Macro F1 | 0.9594 | 0.9734 | 0.9702 | 0.9655 |
| **All V2 test photos** (486 / 715), V1 inflated by overlap | Accuracy | 0.9918 | 0.9671 | 0.9846 | 0.9259 |
| | Macro F1 | 0.9929 | **0.9713** | 0.9880 | **0.9420** |

The bold values reproduce the documented E3-A and E4 results.

| V2 with its gates, all test photos | Cotton | Groundnut |
| --- | ---: | ---: |
| Accepted | 95.5% | 91.2% |
| Accuracy when accepted | 0.9720 | 0.9371 |
| Genuine leaves rejected | 22 of 486 | 63 of 715 |

The cost of V2 is that about 1 in 11 genuine groundnut photos is refused, usually by the OOD check. V2's weakest
class is groundnut `early_leaf_spot` (F1 0.846), which it mostly confuses with `healthy`.

## 3. Calibration and uncertainty

Temperature scaling was fitted earlier on validation data. **No temperature or threshold was changed.**
Lower is better for both metrics.

| All V2 test photos | ECE raw | ECE calibrated | Brier raw | Brier calibrated |
| --- | ---: | ---: | ---: | ---: |
| Cotton V2 | 0.0705 | 0.0136 | 0.0598 | 0.0507 |
| Groundnut V2 | 0.0593 | 0.0253 | 0.1234 | 0.1172 |

V1 on unseen photos: Cotton ECE 0.0363 raw and 0.0355 calibrated; Groundnut 0.0431 and 0.0433. Its temperature
scaling makes almost no difference there.

**The 0.70 low-confidence flag misses about half of the errors:**

| All V2 test photos | Wrong labels returned | Of those, flagged low confidence |
| --- | ---: | ---: |
| Cotton V2 | 13 | 7 |
| Groundnut V2 | 41 | 21 |

So an unflagged result can still be wrong. Automated tests confirm that probabilities are normalised, class order
matches the outputs, top-3 is sorted, and raw and calibrated confidence are reported separately.

### Unknown and unsuitable images

| Input | V2 result | Expert review |
| --- | --- | :---: |
| Blurry, dark, overexposed | `REJECTED_QUALITY` | No (retake the photo) |
| Not a plant | `REJECTED_NON_PLANT` | No |
| Another crop, or the wrong endpoint | `REJECTED_UNSUPPORTED_CROP` | Yes |
| Gate undecided | `REJECTED_LOW_GATE_MARGIN` | Yes |
| Unlike the training data | `REJECTED_OOD` | Yes |

- A rejection means "could not classify", **not** "unknown disease". Detection of new diseases is unmeasured because
  there are no such samples.
- Drawn shapes such as a building were rejected as another crop, not as non-plant. The result is safe, but
  `detected_crop` is not reliable for non-plant images.
- The original non-plant photo set (650 files) is no longer on the development machine, so its earlier results were
  not reproduced here.
- Of the 200 other-crop photos, 108 were stopped by the quality gate before the crop gate saw them.

## 4. Benchmarks

`ai-service/benchmarks/benchmark_inference.py`, batch size 1, 10 warm-up and 100 measured iterations (25 for HTTP
and phone-sized photos). Raw output: `ai-service/benchmarks/results/`. AMD Ryzen 5 5600H, 5.9 GB RAM, Windows 11.

| Median (P95), ms | CPU, Python 3.15, torch 2.15.0 | GPU (GTX 1650), Python 3.12, torch 2.6.0+cu124 |
| --- | ---: | ---: |
| V1 inference, Cotton | 65.9 (90.7) | 15.8 (21.6) |
| V1 inference, Groundnut | 60.2 (83.3) | 15.8 (22.2) |
| V2 pipeline, Cotton | 82.2 (107.0) | 30.2 (41.5) |
| V2 pipeline, Groundnut | 84.5 (112.2) | 29.5 (37.1) |
| Decode a 12 MP JPEG | 152.5 (187.9) | 73.8 (93.3), also done on the CPU |
| Full request, small photo, V1 / V2 | 77.4 (106.3) / 92.6 (103.8) | N/A |
| Full request, 12 MP photo, V1 / V2 | 402.8 (426.4) / 392.5 (458.7) | N/A |

| Cold start, 3 fresh processes, median ms | CPU | GPU |
| --- | ---: | ---: |
| Load models, V1 / V2 | 272 / 621 | 525 / 867 |
| First inference, V1 / V2 | 41 / 116 | 952 / 511 |
| Peak process memory, V1 / V2 | 381 / 416 MB | 848 / 838 MB |

Peak GPU memory allocated by PyTorch: 61.5 MB.

- Treat these as accurate to about a factor of two. This is a laptop with a browser open: the same decode step took
  74 ms in one run and 152 ms in the other, and V1's cold first inference was faster than its warm median.
- CPU and GPU columns use different Python and PyTorch versions, so they are not a pure hardware comparison.
- HTTP was measured in process, without network time. The GPU environment has no FastAPI, so it is N/A there.
- For phone photos, decoding and resizing cost more than the models. V2 now resizes once instead of once per stage,
  which cut a 12 MP V2 prediction from 229 ms to roughly 70 ms with bit-identical model inputs. V1's new quality
  check adds about 50 ms on a 12 MP photo.

## 5. Test results

| Suite | Environment | Passed | Failed | Skipped | Errors | Time |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| AI service | Project venv, Python 3.15, weights present | 106 | 0 | 2 | 0 | 41 s |
| AI service | Fresh install and git-only export, Python 3.12 | 103 | 0 | 5 | 0 | 38 s |
| AI service | Fresh install and git-only export, Python 3.15 | 103 | 0 | 5 | 0 | 38 s |
| `ml/experiments` | Project venv | 48 | 0 | 0 | 0 | 27 s (in parallel) |
| `ml/experiments` | Fresh install and git-only export, Python 3.12 | 24 | 0 | 24 | 0 | 8 s (in parallel) |
| Backend AI client (unchanged) | Vitest, 3 files | 22 | 0 | 0 | 0 | 1 s |

Before this work the AI service suite gave 16 passed, 1 failed, 1 skipped.

Skips: the symlink test needs elevated rights on Windows; the GPU agreement test needs CUDA in the service
environment (checked by hand instead: same labels and confidences on CPU and GPU for both crops and versions); the
rest are `BLOCKED` because trained weights are not in git.

The backend's unmodified `FastApiAiClient` was also run against a live server: V1 and V2 for both crops, a wrong-crop
photo (`422`) and a corrupt file (`400`) all behaved as before.

**CRIT-1 cause.** The test opened a gitignored photo that no longer exists. Every V2 test depended on local datasets
and weights in the same way, and so did three `ml/experiments/e5b2` test files. They now use generated images,
untrained models in the real file format, and three small committed CC BY 4.0 photos.

## 6. Production readiness checklist

| Item | State |
| --- | --- |
| Tests pass from a clean checkout | Done |
| Pinned environments, installed from scratch on Python 3.12 and 3.15 (Windows) | Done |
| Artifacts verified by hash; safe checkpoint loading (no pickled code) | Done |
| Liveness and readiness separated; safe error codes; request ids in logs | Done |
| Benchmarks and V1/V2 evaluation reproducible | Done |
| Linux run | **Not done.** Windows-only path separators in V2 configs are now handled, but nothing was run on Linux |
| CI runs the AI tests | **Not done.** Needs a change in `.github/` (Member 2, see below) |
| Trained weights in shared, backed-up storage | **Partly done.** Hash-verified copy on a second partition of the development machine, and the service was started from it. It is the same physical disk, so an off-machine copy is still needed |
| `ai-service` container and compose entry | **Not done** |
| API key check | **Not done.** The backend can send `X-API-Key`; the service ignores it. Keep port 8000 private |
| Unseen-farm photos, unknown diseases, expert review | **Blocked.** 0 photos, 0 samples, 0 of 20 cases reviewed |

**V2 is ready to be switched on in staging**, not to become the default. In staging, watch the rejection rate on
genuine groundnut photos first.

### Changes needed from Member 2

1. **CI:** in `.github/workflows/ci.yml`, replace the AI compile check with an install of
   `ai-service/requirements-test.txt` (CPU PyTorch index on Linux) and `python -m pytest -ra` in `ai-service/`.
2. **V1 review flag:** `fastapi-ai.client.ts` does not read the new V1 `requires_expert_review` and
   `quality_warnings`. Mapping them would let the UI ask for a better photo. Optional; nothing breaks without it.
3. **Version label:** the backend hardcodes `modelVersion: "1.0.0"` for V1. It can now use `model_version`.

## 7. Known limitations

- All accuracy figures come from public datasets, not from farms this project has visited.
- V1 cannot detect wrong crops or non-plant photos. Only V2 can.
- Predictions run one at a time per version in each process. Scale with more processes, at roughly 400 MB each on CPU.
- `ml/datasets/audit` and `ml/datasets/audit_scripts` are source code that five tracked modules import, but they were
  gitignored until this change.

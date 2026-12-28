# Smart Crop Health: AI Inference Service

FastAPI service that classifies Cotton (10 classes) and Groundnut (8 classes) leaf photos.

- **V1** (`/predict/{crop}`, always on): one EfficientNet-B0 per crop with temperature-scaled confidence.
- **V2** (`/v2/predict/{crop}`, off by default): quality gate, crop/leaf gate, disease model and
  out-of-distribution check. It refuses to name a disease when a stage fails.

Related documents: [API contract](../docs/ai-audit/67_FASTAPI_API_CONTRACT.md),
[V1/V2 comparison, calibration, benchmarks and readiness](../docs/ai-audit/89_AI_SERVICE_PRODUCTION_READINESS.md).

## 1. Setup

Python 3.12 or 3.15. All commands run from `ai-service/`.

| File | Use it for |
| --- | --- |
| `requirements.txt` | Running the service |
| `requirements-test.txt` | Service plus tests, the `ml/experiments` unit tests and evaluation |
| `../ml/requirements.txt` | Training and GPU work (Python 3.12, CUDA 12.4) in `ml/.venv` |

```powershell
py -3.12 -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements-test.txt   # or requirements.txt
```

```bash
# Linux: install the CPU build of PyTorch first, or pip downloads the CUDA wheels
python3.12 -m venv venv
venv/bin/pip install torch==2.15.0 torchvision==0.29.2 --index-url https://download.pytorch.org/whl/cpu
venv/bin/pip install -r requirements-test.txt
```

ML environment, from the repository root:

```powershell
py -3.12 -m venv ml\.venv
ml\.venv\Scripts\python.exe -m pip install -r ml\requirements.txt
```

## 2. Model artifacts

Trained weights are gitignored, so copy them from the team's artifact store or another machine:

| Path (from the repository root) | Used by |
| --- | --- |
| `ml/models/{cotton,groundnut}_efficientnet_b0_best.pt` | V1 |
| `ml/models/{cotton,groundnut}_efficientnet_b0_config.json` | V1 (also gitignored) |
| `ml/experiments/e5b2/inference_artifacts/checkpoints/cotton_efficientnet_b0_e3a_best.pt` | V2 |
| `ml/experiments/e5b2/inference_artifacts/checkpoints/groundnut_efficientnet_b0_e4_best.pt` | V2 |
| `ml/experiments/e5b2/inference_artifacts/checkpoints/mobilenet_v3_small_gate_weighted_best.pt` | V2 |

Every checkpoint's SHA-256 is verified at startup: V1 against [model_registry.json](model_registry.json), V2
against its committed configs. V1 also compares class order, temperature, threshold and preprocessing with the
registry. A mismatch disables that model with a logged reason; the service never falls back to another version.

**Replacing a V1 model:** put the files in `ml/models/`, update its entry in `model_registry.json` (hash,
version, classes, temperature) in the same reviewed change, then restart. Models load once, at startup.
**Rolling back:** restore the previous files and registry entry, then restart.

## 3. Running

```powershell
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
# with V2:
$env:ENABLE_V2_RELIABILITY_PIPELINE = "true"
.\venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

Settings are listed in [.env.example](.env.example). Swagger UI: `http://localhost:8000/docs`.

| Endpoint | Meaning |
| --- | --- |
| `GET /health` | The process is up. Always `200`; `status` may be `degraded` or `unhealthy` |
| `GET /ready` | `200` only when every required model is loaded, otherwise `503` with a reason per crop |
| `GET /models` | Version, classes, temperature and checkpoint hash of each V1 model |
| `GET /v2/health` | Whether V2 is enabled and loaded |
| `GET /metrics` | Counters and timings of this process, in the Prometheus text format |
| `GET /v1/knowledge` | Knowledge base version and review status. More endpoints: [contract](../docs/agricultural-intelligence/07_KNOWLEDGE_BASE_API_CONTRACT.md) |
| `POST /v1/recommendations` | Safe advice, or the reason why none is given. Send the values of a prediction. [Contract](../docs/agricultural-intelligence/phase-5-recommendation-engine/05_API_CONTRACT.md) |
| `POST /v1/environmental-assessments` | Checks sensor readings and describes air and soil. Never a disease risk. [Contract](../docs/agricultural-intelligence/phase-6-environmental-intelligence/05_API_CONTRACT.md) |
| `POST /v1/disease-risk-assessments` | Compares sensor readings with documented conditions of a disease. No risk level, no diagnosis. [Contract](../docs/agricultural-intelligence/phase-7-disease-risk-scoring/05_API_CONTRACT.md) |
| `POST /v1/image-analyses`, `POST /v1/observation-comparisons` | **Research only, off by default** (`ENABLE_ADVANCED_ANALYSIS`). Extra checks around V1, and a careful comparison of two photos of one plant. Not in Swagger. [Contract](../docs/advanced-ai/04_API_CONTRACT_AND_HANDOFF.md) |
| `POST /v1/agricultural-advisories` | **Research only, off by default** (`AGENTIC_ADVISORY_ENABLED`). Field care drafts from sourced statements, for signed calls of the backend. Not in Swagger. [Contract](../docs/agentic-advisory/06_API_CONTRACT.md) |

```powershell
curl.exe -X POST "http://localhost:8000/predict/cotton" -F "file=@tests/fixtures/cotton_leaf.jpg"
```

Log lines carry a `request_id`, which is also returned as `X-Request-ID`. Each prediction also has its own
`prediction_id` in the response and in the log. Image contents and file names are never logged.

**Crop identity shadow** (`ENABLE_CROP_IDENTITY_SHADOW`, off by default, research only): after V1 has answered, a second
check notes which crop it sees. The notes stay in memory (the newest 200) and `GET /metrics` shows only totals. V1's
answer never depends on it, and no answer mentions it. The check is not reliable for photos from new places:
[report](../docs/ai-audit/prediction-quality/27_CROP_IDENTITY_SHADOW_MODE_REPORT.md).

**Before showing a disease name, check `prediction_status`.** Only `ACCEPTED` means that it may be shown, and
`displayable_class` is empty for every other status. V1 cannot tell whether the photo shows a leaf at all; only V2
can. Details: [reliability report](../docs/ai-reliability/09_FINAL_AI_RELIABILITY_REPORT.md).

Every prediction also carries `do_not_rely_on_prediction`, which is `true` unless the status is `ACCEPTED`, and
`crop_identity_checked`, which is always `false`: nobody has verified that the photo shows the selected crop. For a
blurred, dark or overexposed photo, `advisory_message` says what is wrong. Details:
[contract](../docs/ai-reliability/v1-risk-containment-implementation/03_CROP_IDENTITY_TRANSPARENCY_CONTRACT.md).

## 4. Testing

```powershell
.\venv\Scripts\python.exe -m pytest -ra
```

There are two tiers, and neither needs a dataset:

- **Most tests** run from a clean checkout. They use generated images and *untrained* models in the real file
  format, so they check pipeline behaviour, not accuracy.
- **`trained_weights` tests** use the real checkpoints and three committed CC BY 4.0 photos. Without the weights
  they are skipped as `BLOCKED`. Before a release, make that a failure instead:

```powershell
$env:AI_REQUIRE_TRAINED_WEIGHTS = "1"; .\venv\Scripts\python.exe -m pytest -ra
```

To repeat every test with the crop identity shadow switched on, set `$env:ENABLE_CROP_IDENTITY_SHADOW = "true"` first.

`tests/test_backend_contract.py` runs the backend's own AI client against this service. It needs Node.js on `PATH`
and `npm install` in `backend/`; otherwise it is skipped as `BLOCKED`. It needs no database.

Two platform skips are expected on a typical Windows PC: the symlink test needs Developer Mode or elevation,
and the CPU/GPU agreement test needs a CUDA build of PyTorch.

## 5. Benchmark and evaluation

```powershell
.\venv\Scripts\python.exe benchmarks\benchmark_inference.py --device cpu
..\ml\.venv\Scripts\python.exe benchmarks\benchmark_inference.py --device cuda
.\venv\Scripts\python.exe ..\ml\evaluation\compare_v1_v2.py            # needs the local datasets
.\venv\Scripts\python.exe ..\ml\evaluation\analyse_decision_gates.py   # the same; about 8 minutes
```

## 6. Troubleshooting

- **`/ready` returns 503, "Model artifact is missing."** See section 2.
- **"Model artifact failed verification or loading."** The file differs from the registry. The log names the field.
- **V2 enabled but not ready:** look for `Failed to initialize V2 reliability pipeline` in the log.

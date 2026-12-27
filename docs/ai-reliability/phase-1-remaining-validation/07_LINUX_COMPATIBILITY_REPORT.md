# 07. Does the AI service run on Linux?

For the project lead, Member 2 and whoever runs the test. 26 December 2026.

> **Not tested. No Linux computer was available.** What we could check on Windows found no problem in the service.
>
> **Some old training scripts would fail on Linux.** The service does not use them.

## Why there was no Linux test

| Needed | On this computer |
| --- | --- |
| WSL, Docker, Podman or a virtual machine | None installed |
| Memory | About 0.3 to 0.6 GB free of 6 GB |
| Disk | About 10 GB free on drive C |

Installing one of these changes the computer and needs approval.

The project's automatic check on GitHub does use Linux. But for the AI service it only checks that the files are valid Python 3.12. **It runs no AI test.** The project also has no Docker file for the AI service. Both belong to Member 2, and we did not change them.

## What we checked instead

| Check | Result | What it does not show |
| --- | --- | --- |
| Packages | All 32 pinned packages have Linux files (64-bit Intel/AMD) for Python 3.12 and 3.15 | That they install together |
| Upper and lower case in file names | Up to 400 repository paths opened in each of four test runs, 0 with wrong case | Paths that no test opens |
| Model settings | All files named there exist with the exact name | – |
| [Linux readiness test](../../../ai-service/tests/test_linux_readiness.py) | 4 of 4 passed | It runs on Windows |
| Windows backslashes in V2 settings | The service accepts both kinds | – |
| Full test suites on Windows | AI service 368 passed, 2 skipped. ML 260 passed | Linux behaviour |

**Two tests were skipped:** one needs the right to create symbolic links, the other a graphics card. The first should run on Linux.

**Versions used on Windows:** Python 3.15.2, torch 2.15.0 (CPU), torchvision 0.29.2, NumPy 2.5.5, Pillow 13.0.0, FastAPI 0.168.0.

## Known problem: old scripts

These scripts read tables that contain Windows paths (`ml\datasets\...`) and join them directly. On Linux they would not find the photos.

| Script | Used by the service? |
| --- | --- |
| [train_e1.py](../../../ml/experiments/e1/train_e1.py) | No |
| [prepare_ood.py](../../../ml/experiments/e5/prepare_ood.py), [run_e5.py](../../../ml/experiments/e5/run_e5.py) | No |
| [run_e5b1.py](../../../ml/experiments/e5b1/run_e5b1.py) | No |
| `calibrate_gate_abstention.py`, `export_artifacts.py`, `prepare_gate_data.py`, `train_gate.py`, `non_plant_pipeline.py` in [e5b2](../../../ml/experiments/e5b2) | No |
| [dataset.py](../../../ml/training/dataset.py) | No |

We left them as they are. They are the record of how the models were made, and training is not approved. If one is needed on Linux, replace `\` with `/` in the path when it is read, never in the tables.

The service, the staging tools and the field tools already handle both kinds.

## How to run the test

Use a spare computer, a virtual machine or a Linux runner. Do not use a production server.

| Need | Value |
| --- | --- |
| System | Ubuntu 22.04 or newer, 64-bit (glibc 2.28 or newer) |
| Python | 3.12, the version of the automatic check |
| Memory and disk | We suggest 8 GB and 15 GB free. Not measured |
| Node.js | Only for the tests with the backend contract |
| Graphics card | Not needed |

Copy the model files in [ml/models](../../../ml/models) and `ml/experiments/e5b2/inference_artifacts` separately, because Git does not hold all of them. Compare their fingerprints with the backup list first.

```bash
cd smart-crop-health/ai-service
python3.12 -m venv venv-linux && source venv-linux/bin/activate
pip install torch==2.15.0 torchvision==0.29.2 --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements-test.txt
export AI_DEVICE=cpu ENABLE_V2_RELIABILITY_PIPELINE=false
python -m pytest -q -rs
uvicorn app.main:app --port 8000
```

In a second window:

```bash
curl -s localhost:8000/ready
curl -s -F "file=@tests/fixtures/groundnut_leaf.jpg" localhost:8000/predict/groundnut
```

**Pass if:**

1. No test fails. Every skipped test has a known reason.
2. `/ready` shows both models loaded and `v2_enabled: false`.
3. The groundnut test leaf gives `rust`, about 0.998, `ACCEPTED`, as on Windows. A difference below 0.001 is normal.
4. A broken file is refused with `INVALID_IMAGE`.

Write down the system, Python, package versions, and the numbers of passed, failed and skipped tests.

## Status

| | |
| --- | --- |
| Linux tests passed / failed / skipped | **None run** |
| Why blocked | No Linux system, and installing one was not approved |
| **Next action** | Project lead provides a Linux computer. Or Member 2 adds the AI tests to the automatic check |

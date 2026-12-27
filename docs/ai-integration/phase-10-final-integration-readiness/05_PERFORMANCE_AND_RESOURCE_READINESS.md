# Phase 10 — Speed and use of resources

For: Member 1, Member 2 and the project lead. Date: 27 December 2026.

**On one laptop without a graphics card, a small photo takes about 25 ms and a large one about 200 ms. The other three functions take under 4 ms. The
service needs about 580 MB of memory. Nobody has agreed on limits yet, so these numbers are neither a pass nor a fail.**

## 1. How it was measured

| Item | Value |
| --- | --- |
| Computer | AMD Ryzen 5 5600H, 12 logical processors, 6 GB memory, Windows 11 |
| Software | Python 3.15.2, PyTorch 2.15.0 for the processor |
| Service | The real service over HTTP on the same computer, V1 only |
| Photos | Committed test photos: 25 KB, and the same picture enlarged to 12 megapixels, 583 KB |
| Sensor values | Made up |
| Program | [benchmark_api.py](../../../ai-service/benchmarks/benchmark_api.py), 21 seconds. Results: [api_cpu.json](../../../ai-service/benchmarks/results/api_cpu.json) |

## 2. Start

| Measure | Result |
| --- | --- |
| From the start command to ready | 5.0 and 4.4 seconds, two starts |
| First photo after the start | 167 ms |
| Memory after the start | 390 MB |

The files were already in the memory of the computer. The first start after switching it on takes longer; this was not measured.

## 3. One call at a time

| Call | Number | Middle value | 95 of 100 are faster than | Processor time |
| --- | --- | --- | --- | --- |
| Prediction, small photo | 60 | 25 ms | 28 ms | 153 ms |
| Prediction, 12-megapixel photo | 20 | 200 ms | 219 ms | 1,198 ms |
| Advice | 100 | 1.6 ms | 1.9 ms | – |
| Sensor readings | 100 | 2.2 ms | 2.6 ms | 2 ms |
| Disease risk | 100 | 3.2 ms | 3.6 ms | 3 ms |

- Processor time is higher than the answer time, because one photo uses several cores.
- For advice, the processor value also held the end of the photo test, so we leave it out.
- All 18 classes get no approved steps today. Real advice would take a little longer.

## 4. Several users at the same time

Small photo. Every user sends five, one after the other.

| Users | Middle value | Slowest | Photos per second |
| --- | --- | --- | --- |
| 1 | 25 ms | – | about 39, calculated |
| 2 | 53 ms | 56 ms | 38 |
| 4 | 130 ms | 135 ms | 31 |
| 8 | 268 ms | 301 ms | 29 |

**The service calculates one photo at a time, so more users mean more waiting, not more photos.** Nothing failed. After all tests the memory was
583 MB, which was also the highest value.

## 5. What this does not show

- **Results change with the state of the computer.** On 26 December, the model alone took 60 to 66 ms on the same laptop, more than twice as long as the
  whole call today. Compare numbers only from the same day.
- No network, no backend, no database and no real phone connection were included.
- Real camera photos are often larger than 583 KB. See the [earlier report on large photos](../../ai-reliability/mpo-compatibility/04_INFERENCE_REGRESSION_AND_PERFORMANCE.md).
- No server, container, Linux system or long run was measured. We do not know whether memory grows over days.
- V2 was not measured again, because it is off.
- Speed says nothing about right or wrong answers.

## 6. For planning

| Point | Note |
| --- | --- |
| Memory | One process needs about 600 MB. A second one needs the same again |
| Two processes | Each has its own waiting line and its own counters |
| Time limits | 12 seconds in the AI service are far above the measured values. The limit is for faults, not for normal use |
| Large photos | Most of the time goes into opening the photo. Smaller photos from the app would help. Member 1 must first check that the results stay the same |

**Limits for answer time, number of users and memory are a decision of the project lead** ([decision 8](08_OPEN_BLOCKERS_AND_PROJECT_LEAD_DECISIONS.md#1-decisions)).

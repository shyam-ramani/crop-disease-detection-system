# Phase 6 — Known limitations

For: the project team and reviewers. Date: 26 December 2026.

**The checks work and were tested with made-up data only. What the module can say about the crop is very little, because the evidence is
very little.**

## Evidence

- Only three rules exist: two for cotton and one for groundnut. Four of the six parameters are never described.
- No expert has approved a rule. All of them come from texts about diseases, not from texts about the needs of the crop.
- No number was measured for Gujarat. For soil temperature the word "high" comes from Tamil Nadu only.
- The limit for humidity is disputed between sources. 85 percent is the most careful of them.
- Crop stage, variety, soil type, season, time of day and duration are not taken into account.

## Data

- No real sensor, field or farm was used. Nobody knows yet how often real readings would be stale or suspicious.
- Freshness limits and the "usual" ranges are engineering defaults. They must be set again with real devices.
- A calibration status is believed as it is sent. The service cannot check it.
- One reading is a single moment. Leaf wetness in hours or an average over a day cannot be sent in version 1.0.
- Sensor drift, stuck values, sudden changes and contradictions between parameters are not found.

## Software

- The service has no memory. Duplicates and wrong order across messages must be found by the backend.
- Device, farm and location are not verified. There is no login.
- Tested on Windows only. Linux and Docker were not tested.
- Only English texts. Only Gujarat, and only cotton and groundnut.

## Must not be used for

- Showing results to farmers. `approved_for_farmer_display` is always `false`.
- Saying that a disease is present or likely, raising an alarm, or choosing a treatment.
- Starting irrigation or any other machine.

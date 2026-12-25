# E6.2 — Phased Field Collection & Validation Schedule

> **Note:** Durations below are **planning estimates only**—no appointments or institutional commitments are booked yet.

| Stage | Activities | Estimated Duration | Entry / Exit Gate |
| :--- | :--- | :---: | :--- |
| **Stage A — Preparation** | Confirm institutional contacts (`02`), finalize outreach messages, print consent/visit forms, configure external `--data-dir` | 1–2 weeks | Entry: E6.1/E6.2 docs ready. Exit: >= 2 pilot farms & >= 1 expert contact willing to review. |
| **Stage B — 2-Farm Pilot** | Visit 2 independent farms, collect ~40–60 pilot images, run `audit_collection.py`, fix process issues | 1 week | Exit: Pilot audit passes with 0 consent/PII/partition errors. |
| **Stage C — Multi-Farm Expansion** | Expand to `>= 5` distinct farms (Vadodara, Bharuch, Anand/Kheda; Saurashtra/Summer Groundnut if needed) to reach `200` Cotton, `160` Groundnut, `100` Other Crops, `100` Soil/Bg, `30` Unknowns | 3–6 weeks *(season-dependent)* | Exit: Targets met or documented; all images audited & deduplicated. |
| **Stage D — Expert Review** | Conduct blinded review (`20`-case manifest + field cases), resolve disagreements via senior pathologist | 2–3 weeks | Exit: `expert_review_status` finalized (`confirmed` / `rejected` / `unknown_unresolved`). |
| **Stage E — Frozen Evaluation** | Freeze collected dataset, verify farm-group separation, run frozen V2 pipeline (`ReliabilityManager`), publish E6 final results | 1 week | Exit: Re-assess `INTERNAL TESTING ONLY` -> `CONTROLLED PILOT`. |

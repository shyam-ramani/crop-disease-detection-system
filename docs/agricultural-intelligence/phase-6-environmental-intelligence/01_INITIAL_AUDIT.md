# Phase 6 — Initial audit

For: the project team. Date: 26 December 2026. Written before any Phase 6 code.

**Key finding: no environmental code exists yet, and the knowledge base can support only a few neutral descriptions. Almost
everything it says about weather and soil describes what favours a disease. Matching a field to those statements is risk
scoring, which belongs to Phase 7.**

## 1. State at the start

| Item | Value |
| --- | --- |
| Branch and commit | `phase-2-field-validation`, `c7e66c8` |
| Working tree | 0 staged, 20 modified, 272 untracked files, 0 stashes |
| Knowledge base | 1.3.0: 38 entries, 67 sources, 0 approved by an expert |
| Tests before Phase 6 | AI service 479 passed, 2 skipped. ML 300 passed |
| Safety record | Fingerprints of 641 files were taken, to show at the end what changed |

## 2. What exists

| Topic | Finding |
| --- | --- |
| Environmental code in the AI service | None: no schema, validation, rule or endpoint |
| `iot/` folder | Exists but is empty and not tracked by Git |
| Simulator, MQTT code, telemetry endpoint | None. `backend/src/routes/index.ts` only has a comment about future IoT routes |
| Sensor contract | None. The root README has a short "Future telemetry agreement" |
| Database models (Member 2) | `IotDevice`, `Sensor`, `SensorReading` and `Alert` exist in the Prisma schema. No code uses them for telemetry |
| Sensor validation, timestamp rules | None |
| Physical devices or field readings | None. No real reading exists anywhere in the project |

The README agreement asks for a message ID, schema version, device ID, UTC observation time, values, units and quality flags.
It also says that the farm comes from the authenticated device record, that duplicates are removed by device and message ID,
and that simulated data must be visibly labelled. Phase 6 follows it.

## 3. The six parameters and the database

| Parameter | `SensorType` in Prisma | Gap |
| --- | --- | --- |
| Air temperature | `TEMPERATURE` | Does not say air or soil |
| Relative humidity | `HUMIDITY` | Does not say relative or absolute |
| Soil moisture | `SOIL_MOISTURE` | Does not say how it was measured |
| Soil temperature | None | Cannot be told apart from air temperature |
| Light intensity | `LIGHT_INTENSITY` | Does not say lux or PAR |
| Leaf wetness | None | Cannot be stored |

`SOIL_PH` and `RAINFALL` exist in the database but are not among the six parameters. The database also has no field for
measurement type, calibration status, sensor model, error flag, arrival time or simulated data. **Phase 6 does not change the
schema.** These gaps are passed to Member 2 in the handoff document.

## 4. What the evidence supports

Every `favourable_conditions` statement in the knowledge base was read, and the possible rules were checked against the text of
the sources.

| Parameter | Cotton | Groundnut |
| --- | --- | --- |
| Relative humidity | "High humidity" at about 85 percent | Only the words "high humidity", without a number |
| Soil temperature | "High" at 35 to 39 °C | "High" at 30 to 35 °C |
| Air temperature | No usable description, see below | Numbers for single diseases only |
| Soil moisture | No number | No number |
| Light intensity | No number | No number |
| Leaf wetness | Only words such as "long" | Only words such as "long" |

Evidence that is missing or cannot be used:

- **No crop comfort ranges.** The knowledge base has no best, too hot or too dry range for either crop.
- **Soil moisture.** TNAU gives 15 to 20 percent for cotton root rot, and ICAR-DGR gives 16 percent for groundnut collar rot.
  Neither says whether this is by volume, by weight or relative to field capacity. A sensor value cannot be compared with it.
- **Cotton air temperature.** The range "warm, humid, 33 to 40 °C" belongs to a disease of the North zone. "Cool, 15 to 20 °C"
  comes only from Tamil Nadu.
- **Cotton soil of 28 to 32 °C.** The knowledge base calls it "warm", but the CICR text gives it only as the range in which
  nematodes multiply fastest. The word is ours, so it cannot carry a rule. (Corrected during development: the first version of
  this audit counted it as usable.)
- **Sources disagree on "high humidity".** Values of 65 to 90, above 75, above 80 and 85 percent were found.
- **Groundnut humidity.** ICAR-DGR gives above 80 percent for leaf spots, but the reviewed knowledge base statement does not hold
  this number. Phase 6 does not change the knowledge base, so the number is not used.

## 5. API conventions to follow

| Convention | Where it is used today |
| --- | --- |
| Paths begin with `/v1/` and each area has its own router | knowledge, recommendations |
| Errors are `{"success": false, "error", "error_code"}`; a 422 lists the field but never repeats the value | `app/main.py` |
| Requests refuse unknown fields | recommendations |
| The knowledge base is loaded once; `503 KNOWLEDGE_UNAVAILABLE` without it | knowledge, recommendations |
| The same input gives the same identifier | recommendations |
| Metric labels come only from fixed lists; log lines hold no free text from users | metrics, logging |

## 6. Files that stay untouched

`backend/`, `frontend/`, the Prisma schema and migrations, `docker-compose` files, `.github/`, `iot/`, the root README, model
weights, thresholds, the V2 setting, the knowledge base files, and the three project status documents.

Files in the AI service that need a small addition: `app/main.py` (register the router), `app/core/metrics.py` (one counter),
`app/core/config.py` (freshness limits) and `README.md` (one line). The general part of the Phase 5 evidence code moves to a
shared file, so that Phase 6 does not have to import the recommendation engine.

## 7. Conflicts with Phase 7

| Risk | Decision |
| --- | --- |
| Statements about favourable conditions name a disease | The result describes only the air or the soil and names no disease in its text |
| An evidence ID contains the name of a disease entry | Kept, because it is needed to trace the claim. The response says that it does not mean the disease is present |
| A "favourable" flag would already be a risk score | Not created |
| Circular dependency | Phase 6 imports nothing from prediction, recommendation or Phase 7. Phase 7 may read the Phase 6 response |

## 8. Two naming problems

- The root README uses "Phase 6" for physical sensors. In the Member 1 plan, Phase 6 is environmental intelligence in software.
  Nothing in this work installs or needs hardware.
- The task names a "Final Master Development Roadmap". No file with that name is in the repository. The plan was taken from the
  task text itself, and from `docs/FINAL_SOFTWARE_REMAINING_ROADMAP.md` and `docs/TEAM_WORK_DASHBOARD.md`, which use other phase
  numbers.

## 9. Decision

Build the contract, the validation and the quality assessment in full. Add interpretation rules only where a reviewed statement
pairs a word with a number for a clearly named parameter, and the source itself uses that word: humidity and soil temperature for cotton, soil temperature for
groundnut. Everything else returns `INSUFFICIENT_EVIDENCE`.

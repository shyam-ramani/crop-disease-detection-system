# Phase 7 — Initial audit

For: the project team. Date: 26 December 2026. Written before any Phase 7 code.

**Key finding: no entry of the knowledge base can support a full disease risk result. For five entries a sensor reading can be compared with
a documented number, but for all five the duration is not stated and at least one more condition is missing, unclear or disputed. Low,
medium and high cannot be justified for any disease.**

## 1. State at the start

| Item | Value |
| --- | --- |
| Branch and commit | `phase-2-field-validation`, `c7e66c8` |
| Working tree | 0 staged, 20 modified, 291 untracked files, 0 stashes. All of it is earlier work and stays |
| Knowledge base | 1.3.0: 38 entries (21 cotton, 17 groundnut), 0 approved by an expert |
| Tests | AI service 673 passed, 2 skipped. ML 300 passed |
| Safety record | Fingerprints of 661 files |

## 2. Existing risk code

| Place | Finding |
| --- | --- |
| AI service | None: no rule, field, schema or endpoint |
| Backend (Member 2) | Severity and explanation services work from predictions. They use no sensor data |
| Database | `Sensor` has `minThreshold` and `maxThreshold`, and there is an `Alert` model. Neither is a disease risk |

## 3. What Phase 6 delivers

`POST /v1/environmental-assessments` takes one sensor message. The answer has the status of every reading, a `usable_for_interpretation`
mark, lists of missing, stale, suspicious, invalid and uncalibrated parameters, the data origin, the state and an ID.

| Point | Consequence for Phase 7 |
| --- | --- |
| Nothing is stored | An assessment cannot be looked up by its ID |
| One message is one moment | There is no history, so no duration can be shown |
| Only valid and current readings are marked usable | Phase 7 uses this mark and does not judge readings again |
| The three descriptions ("high humidity") are neutral | They must not become a risk. Phase 7 does not use them |

## 4. Disease-specific environmental claims

The 38 entries hold 47 statements about favourable conditions. Two entries have none. 18 statements contain a number. The full list with
a decision for each entry is in the [evidence register](02_DISEASE_ENVIRONMENTAL_EVIDENCE_REGISTER.md).

| Crop | Entries with a comparable number | Main reasons for the others |
| --- | --- | --- |
| Cotton (21) | 4: bacterial blight, target spot, root rot, root nematodes | No number; rain is not measured; evidence only from Tamil Nadu or abroad; not a disease |
| Groundnut (17) | 1: collar rot | No number; one single temperature; sources disagree; evidence only from other states or the United States |

## 5. Geographic scope

- No statement has a number that was measured in Gujarat.
- The usable numbers come from national institutes (ICAR) and Tamil Nadu (TNAU).
- A source that covers India including Gujarat is not proof for a district.
- 19 of 38 entries have a source that places the disease in Gujarat.

## 6. Missing and conflicting

| Problem | Examples |
| --- | --- |
| Duration given only as a word | "Long leaf wetness", "frequent spells", "prolonged" |
| Duration given, but not usable | Late leaf spot: high humidity "for 3 days" (TNAU, Tamil Nadu, without a humidity value). Aflatoxin: drought for more than 20 days (Andhra Pradesh; the source was read only in part). Neither is in the knowledge base |
| Sources disagree | Root rot: soil moisture. Late leaf spot: 20 °C or 25 to 30 °C. Tobacco streak virus: insects or humidity. Cercospora: wet or dry weather |
| Differences that the knowledge base does not mark | Cotton Alternaria: 25 to 28, 20 to 28 and 20 to 30 °C. Bacterial blight, warm air: 25 to 35 or 30 to 40 °C |
| Kind of temperature unclear | Groundnut stem rot: ICAR-DGR gives day and night values, the other source speaks of soil |
| Soil moisture without a convention | Root rot 15 to 20 percent, collar rot 16 percent |
| Number is in the source but not in the knowledge base | Groundnut leaf spots: 25 to 30 °C and humidity above 80 percent (ICAR-DGR) |

## 7. Code to reuse

| Need | Existing part |
| --- | --- |
| Claim ID, strength, scope, open questions | `app/services/claims.py` |
| Sensor checks | Phase 6 engine |
| Response parts for evidence | `app/schemas/evidence.py` |
| Error format, metrics, logging, fixed IDs | As in Phases 5 and 6 |

## 8. Files that stay untouched

`backend/`, `frontend/`, the Prisma schema and migrations, Docker files, `.github/`, `iot/`, the root README, model weights, thresholds, the V2
setting, all knowledge base files and the three project status documents.

## 9. What prevents valid scoring

1. No usable duration, and no history of readings.
2. No complete set of measurable conditions for any disease.
3. No source gives weights, points or levels of risk.
4. No record links sensor data to disease in a field, so no probability can be calculated or checked.
5. No expert approval and no measurement from Gujarat.
6. Whether the disease agent, a susceptible variety or an insect carrier is present is not known from sensors.

## 10. Decision

Build the engine with safe states. For the five entries, compare the reading with the documented number and show the result, together with the
points that remain open. Give no risk level for any disease. The engine must refuse a conclusion until a rule is complete **and** approved.

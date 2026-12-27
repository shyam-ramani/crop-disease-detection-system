# Phase 9 — Validation of sensors, weather descriptions and risk rules

For: the project lead, sensor and disease experts, and developers. Date: 27 December 2026.

**Status: there is no real sensor reading and no confirmed disease case. The three weather descriptions and five disease rules are untested, and no risk
level exists. This page says what would have to be recorded and compared before that can change.**

## 1. Six things that must not be mixed up

| Thing | Example | What it does not show |
| --- | --- | --- |
| **Observation** (measurement) | 88% humidity at 06:10 | How long it lasted, or whether it matters |
| **Interpretation** (Phase 6) | "Above the documented range" | Any disease |
| **Suitable conditions for one disease** (Phase 7) | "Inside the documented range for bacterial blight" | That the disease is there or will come |
| **Observed cases** | 4 of 50 plants look sick | Which disease it is |
| **Confirmed disease** | Two experts approved the label | Why it appeared |
| **Risk assessment** | "The risk is high" | **Does not exist in this project** |

A step to the next line always needs new evidence. High humidity is not a risk, and a match with a rule is not a warning.

## 2. What must be recorded together

| Needed | Where |
| --- | --- |
| Value, unit, type of measurement | `environment_readings.csv`: `value`, `unit`, `parameter`, `measurement_type` |
| Time of the measurement, with time zone | `measured_at`. The arrival time is separate: `received_at` |
| State of the sensor | `calibration_status`, `calibration_ref` |
| Farm and field | `farm_id`, `field_id`, `environment_series_id` |
| Disease on single plants, with an expert's label | `observations.csv`, `expert_reviews.csv` |
| How many plants were inspected and affected, also zero | `field_surveys.csv` |
| Conditions in the days before | All readings of the series, with gaps kept as gaps |

**A sensor without a disease record proves nothing, and the other way round.** Both must come from the same field.

## 3. Step 1: can the sensors be trusted?

A reading with any problem below stays in the table but is left out of every history.

| Problem | Code |
| --- | --- |
| No value | `missing_reading` |
| Impossible value, wrong unit or unknown type | `invalid_reading` |
| Possible but suspicious value, such as 0.5% humidity | `unusual_reading` |
| Raw signal, no calibration, or calibration expired | `not_calibrated` |
| No exact time, a time in the future, or received before it was measured | `missing_metadata`, `invalid_timestamp` |
| Same sensor and moment twice | `duplicate_reading` |
| Farm, field and series do not fit together | `codes_do_not_match` |
| Test reading among real ones | `synthetic_in_real_data` |
| No valid consent of the farm for this sensor | `missing_consent`, `consent_withdrawn` |
| An observation or survey names a history that does not exist or belongs to another field, or claims another state of calibration | `sensor_state_differs`, reported for that row |

Units and physical limits come from the [Phase 6 rules](../../agricultural-intelligence/phase-6-environmental-intelligence/03_SENSOR_VALIDATION_RULES.md). They are not agricultural limits.

**Comparison with a reference.** Before use and again during the season, each sensor stands beside a calibrated instrument. The program reports the mean
difference, its spread and the 95% limits of agreement. It says neither "good" nor "bad", because nobody has agreed on a limit. This is a decision
for the sensor specialist. The comparison should cover the whole range that matters, for example also humidity above 85%.

**Is the description right?** A small sensor error can turn "inside the range" into "above the range". So apply the same description to the sensor value and
to the reference value, and count how often both give the same sentence, above all close to the limit. We have no command for this yet, because there is
no real reading.

## 4. Step 2: how long did the conditions last?

- Time counts only between two good readings that are close enough together, and only if both fulfil the condition.
- **How close is close enough has no default.** The sensor specialist and the lead must agree on it before the analysis.
- One reading shows a moment. Its duration is 0 hours, however extreme it is.
- Time without readings is unknown. It is never filled in or counted as "not fulfilled".
- If a rule has two conditions, both must hold at the same time.
- Two sensors for the same thing in one field need a decision about which one counts. The program stops and asks.

## 5. Step 3: could a disease rule be tested?

Later, with enough data, the program can compare the hours in a rule's conditions between fields with and without the confirmed disease.

| Requirement | If it is missing |
| --- | --- |
| A plan with possible values: number of days before the survey, largest gap, smallest number of farm groups, who agreed and when | `PLAN_NOT_AGREED` |
| The plan is older than the survey, so that nobody can fit it to the data | Survey left out: `SURVEY_NOT_AFTER_THE_PLAN` |
| Plants chosen at random or by a fixed pattern | Left out: `PLANTS_CHOSEN_BY_CONVENIENCE` |
| Disease [confirmed](03_GUJARAT_FIELD_PROTOCOL.md#3-five-kinds-of-cases): a suspicion is not enough, even if experts share it | Left out: `DISEASE_NOT_CONFIRMED_BY_EXPERTS` |
| A field "without the disease" is really free of it: nobody recorded it there on that visit, also not on a plant outside the count | Left out: `DISEASE_SEEN_OUTSIDE_THE_COUNT` |
| Usable readings of this field **before** the day of the survey | Left out: `NO_USABLE_HISTORY_BEFORE_THE_SURVEY` |
| Fields with **and** without the disease | `FIELDS_WITH_AND_WITHOUT_THE_DISEASE_ARE_NEEDED` |
| Enough unrelated farms | `TOO_FEW_FARM_GROUPS` |

The best possible result is `DESCRIBED_ONLY`: a list of hours for both groups. **The program never gives a limit, a duration or a risk level**, and has no
function for it. Such a step would need a new, independent season, an analysis that respects farms, and an expert decision.

Even then, a difference would show a connection, not a cause. Farms with more humidity may also differ in variety, irrigation or spraying. These should
be written down.

## 6. The present rules

| Rule | Compares | Open conditions | State |
| --- | --- | --- | --- |
| `RISK-COT-BACTERIAL-BLIGHT` | Humidity from 85% | Warmth has no agreed number; duration | Not testable |
| `RISK-COT-TARGET-SPOT` | Air 25 to 30 °C and humidity above 85% | Leaf wetness has no number; duration | Not testable |
| `RISK-COT-ROOT-ROT` | Soil 35 to 39 °C | Sources disagree on moisture; duration | Not testable |
| `RISK-COT-ROOT-NEMATODES` | Soil 28 to 32 °C | Soil type not known; duration | Not testable |
| `RISK-GNT-COLLAR-ROT` | Soil 30 to 35 °C | Soil moisture has no usable number; duration | Not testable |
| `ENV-COT-RH-HIGH`, `ENV-COT-SOILT-HIGH`, `ENV-GNT-SOILT-HIGH` | Describe one reading in words | Not a disease rule | Not reviewed |

- 33 of 38 entries have no rule, each with a [written reason](../../agricultural-intelligence/phase-7-disease-risk-scoring/02_DISEASE_ENVIRONMENTAL_EVIDENCE_REGISTER.md).
- No source gives a duration for any of the five. **A field study may describe it. It may not invent it.**
- None of the numbers was measured in Gujarat.
- All eight can be reviewed by experts like a knowledge base entry (`risk_rule`, `environment_description`). An approval covers one version of one rule.

## 7. Commands

```powershell
$py = "ml\.venv\Scripts\python.exe"
& $py -m ml.field_validation check         --data-dir "D:\private\gujarat_field" --out "D:\private\reports"
& $py -m ml.field_validation risk-evidence --data-dir "D:\private\gujarat_field" --plan "D:\private\plan.json" --out "D:\private\reports"
```

`plan.json` holds `window_days`, `max_gap_minutes`, `minimum_farm_groups`, `agreed_by` and `agreed_on`. There are no suggested values.

## 8. What is needed first

| Need | From |
| --- | --- |
| Real, calibrated sensors in farmers' fields | Hardware work, postponed |
| Raw readings with all fields of section 2 | [Member 2](12_MEMBER_2_INTEGRATION_HANDOFF.md) |
| Reference instrument and calibration record | Sensor specialist |
| Repeated field surveys | [Field protocol](03_GUJARAT_FIELD_PROTOCOL.md) |
| Experts and approvals | [Expert protocol](02_EXPERT_REVIEW_PROTOCOL.md) |

Test readings from the simulator may test the software. They can never test a rule.

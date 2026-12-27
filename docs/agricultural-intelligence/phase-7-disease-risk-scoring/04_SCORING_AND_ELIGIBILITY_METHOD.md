# Phase 7 — Scoring and eligibility method

For: developers and reviewers. Date: 26 December 2026. Engine 1.0.0.

**There is no score. Low, medium, high and probabilities are withheld, because no source gives levels and no field data exists to check them.
The engine compares, says what is missing, and stops.**

## 1. Five things that are kept apart

| | Meaning | Where |
| --- | --- | --- |
| Observation | Humidity is 88 percent | Sensor message |
| Description | "High humidity" | Phase 6. **Not used by Phase 7** |
| Suitability | The value lies in a range that a source names for this disease | `conditions` in this answer |
| Risk | A justified level | Not available. `risk_category` is always `NOT_AVAILABLE` |
| Diagnosis | The disease is present | Never. `diagnosis_confirmed` is always `false` |

## 2. Steps for one disease

The first step that fails gives the status.

| Step | Check | Status if it fails |
| ---: | --- | --- |
| 1 | The entry exists for this crop | `UNSUPPORTED_DISEASE` |
| 2 | It has a rule | From its evidence class: `INSUFFICIENT_EVIDENCE`, `CONFLICTING_EVIDENCE`, `GEOGRAPHIC_SCOPE_MISMATCH` or `UNSUPPORTED_DISEASE` |
| 3 | The state is given and is Gujarat | `GEOGRAPHIC_SCOPE_MISMATCH` |
| 4 | A source places the disease in Gujarat | `GEOGRAPHIC_SCOPE_MISMATCH` |
| 5 | The statement behind the rule is unchanged and usable | `CONFLICTING_EVIDENCE` or `INSUFFICIENT_EVIDENCE` |
| 6 | Every reading that is needed is usable | `INVALID_ENVIRONMENTAL_DATA`, `STALE_ENVIRONMENTAL_DATA` or `INSUFFICIENT_DATA`, in this order |
| 7 | Nothing is left open | `CONFLICTING_EVIDENCE` or `INSUFFICIENT_EVIDENCE` |
| 8 | An expert approved the rule | `REVIEW_REQUIRED` |
| 9 | All passed | `ASSESSMENT_AVAILABLE` |

**Today every rule stops at step 7 or earlier.** Steps 8 and 9 were tested with changed copies of a rule. Even then the answer would only be "all
documented conditions are present" or "not all are present". Neither is a risk level.

A crop other than cotton or groundnut is refused with `422`, as in the other endpoints, so there is no status for it.

## 3. How a reading is compared

- Only readings that Phase 6 marks as usable count: valid, current, calibrated and recent enough.
- Parameter, measurement type and unit must be those of the rule.
- The result is `INSIDE_DOCUMENTED_RANGE`, `OUTSIDE_DOCUMENTED_RANGE` or `NOT_COMPARED`.
- If several sensors disagree about the range, nothing is compared. No average is made.
- **Outside is not an all-clear.** The source only describes when a disease was seen most, not when it is impossible.

## 4. Duration

No rule has a stated duration, so none is calculated. Several readings in one message do not change the result, whether they have gaps or not. The
newest reading counts and stands for one moment. To add duration later, a rule needs a sourced number of hours, stored readings, and a rule for
gaps ([handoff](08_MEMBER_2_INTEGRATION_HANDOFF.md), section 5).

## 5. Overall status

`assessment_status` is the status of the disease that got furthest, in the order: available, review required, insufficient evidence, conflicting
evidence, insufficient data, stale, invalid, wrong place, unsupported. **Always read the status of each disease too.**

## 6. Last safety check

It looks at the finished answer and blocks all of it if it finds one of these: a number that is not in the evidence, a reading that is not usable
or was changed, evidence that is missing or not local, a place other than Gujarat, a conclusion from an incomplete or unapproved rule, words of
advice, or words that claim a risk. The answer is then `REVIEW_REQUIRED` with `SAFETY_CHECK_FAILED`, and an error is logged.

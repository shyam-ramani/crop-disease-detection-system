# 03 — Evidence-Based Disease Severity Assessment

## 1. Core Architectural Rule

**Model confidence NEVER equals disease severity.**

A single leaf photograph processed by an image classifier (EfficientNet-B0) estimates class probability (`confidence ∈ [0, 1]`), **not**:
- Percentage of foliage damaged across a plant
- Percentage of plants affected across a field
- Stem, vascular, root, or boll involvement

Treating `confidence >= 0.90` as `HIGH` severity misleads farmers when a minor early spot is classified cleanly (`0.95` confidence) or when a severe field outbreak is photographed slightly out of focus (`0.60` confidence).

---

## 2. Severity Assessment Inputs (`severity-assessment.service.ts`)

`assessDiseaseSeverity(input)` evaluates:
1. `isHealthy`: boolean classification outcome
2. `lowConfidence`: boolean (`rawResponse.low_confidence === true`)
3. `causalAgentType`: from verified `DiseaseKnowledge` (when available)
4. Optional structured `fieldEvidence` supplied by the farmer/scout:
   - `estimatedAffectedLeafPercent` (`0–100`)
   - `fieldSpread` (`"SINGLE_LEAF" | "ISOLATED_PLANTS" | "PATCHY_AREA" | "WIDESPREAD"`)
   - `symptomProgression` (`"EARLY" | "MODERATE" | "ADVANCED"`)
   - `systemicSymptomsObserved` (`boolean`, e.g., wilting, vascular browning, boll rot, stunted rosette shoots)

---

## 3. Deterministic Assessment Policy

| Condition | Returned `status` | Stored DB `severity` (`DiseaseSeverity?`) | Returned `message` |
| --- | --- | --- | --- |
| AI `lowConfidence === true` or conflicting healthy vs systemic symptoms | `UNDETERMINED` | `null` | `"Severity cannot be reliably determined from the available information."` |
| Healthy leaf (`isHealthy === true`) with no conflicting disease evidence | `NOT_APPLICABLE_HEALTHY` | `NONE` | `"No visible disease symptoms were detected on the submitted leaf image; continue periodic multi-plant field scouting."` |
| Disease detected (`isHealthy === false`), photo-only (no `fieldEvidence` provided) | `UNDETERMINED` | `null` | `"Severity cannot be reliably determined from the available information."` |
| Disease detected + structured `fieldEvidence` provided | `ASSESSED` | `LOW \| MEDIUM \| HIGH \| CRITICAL` (computed strictly from field spread, affected leaf %, progression, and systemic involvement) | Explains observed leaf/reported-field scope and notes that field-wide confirmation requires physical scouting |

Notice:
- Dashboard summary `highSeverityCount` counts only predictions whose evidence-backed DB `severity` is `HIGH` or `CRITICAL` — never inflated by high-confidence leaf photos.
- Both `status`, `severity`, `basis`, `canDetermineFieldSeverity`, `message`, `confidenceNote`, and `evidenceSummary` are preserved on `Prediction.severityAssessment`.

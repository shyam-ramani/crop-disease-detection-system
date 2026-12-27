# Phase 7 — Risk rule registry

For: the agricultural reviewer and developers. Date: 26 December 2026. Registry version 1.0.0, all rules version 1.0.0.

**Five rules are active, for comparison only. Each compares a reading with a documented number. None may give a conclusion, because every one has
open conditions and no approval. A match is not a risk.**

Code: [rule_registry.py](../../../ai-service/app/services/disease_risk/rule_registry.py). Evidence:
[register](02_DISEASE_ENVIRONMENTAL_EVIDENCE_REGISTER.md).

## 1. The rules

| Rule | Entry | Condition | Evidence claim | Sources | Strength |
| --- | --- | --- | --- | --- | --- |
| `RISK-COT-BACTERIAL-BLIGHT` | COTTON_BACTERIAL_BLIGHT | Relative humidity ≥ 85 % | `COTTON_BACTERIAL_BLIGHT/favourable_conditions/1db9910b` | SRC_CICR, SRC_T_BLB | strong |
| `RISK-COT-TARGET-SPOT` | COTTON_TARGET_SPOT | Air 25 to 30 °C and relative humidity > 85 % | `COTTON_TARGET_SPOT/favourable_conditions/2cf0fad5` | SRC_CICR | supporting |
| `RISK-COT-ROOT-ROT` | COTTON_ROOT_ROT | Soil 35 to 39 °C | `COTTON_ROOT_ROT/favourable_conditions/c7049755` | SRC_CICR, SRC_T_ROOT | strong |
| `RISK-COT-ROOT-NEMATODES` | COTTON_ROOT_NEMATODES | Soil 28 to 32 °C | `COTTON_ROOT_NEMATODES/favourable_conditions/57bcff89` | SRC_CICR | supporting |
| `RISK-GNT-COLLAR-ROT` | GROUNDNUT_COLLAR_ROT | Soil 30 to 35 °C | `GROUNDNUT_COLLAR_ROT/favourable_conditions/27a1ca70` | SRC_T_CRP1, SRC_DGR_DIS | strong |

For all five:

| Property | Value |
| --- | --- |
| Area of the evidence | India including Gujarat. No number was measured in Gujarat or in a district |
| Verification | `NOT_EXPERT_APPROVED` |
| Effect | Comparison only |

"Strong" is the rating of the statement in the knowledge base: two independent sources stand behind it. It does not mean a strong risk.

## 2. Why none can give a conclusion

| Rule | Open conditions |
| --- | --- |
| Bacterial blight | `WARMTH_HAS_NO_AGREED_NUMBER`, `DURATION_NOT_STATED` |
| Target spot | `LEAF_WETNESS_HAS_NO_NUMBER`, `DURATION_NOT_STATED` |
| Root rot | `SOURCES_DISAGREE_ON_MOISTURE`, `DURATION_NOT_STATED` |
| Root nematodes | `SOIL_TYPE_NOT_KNOWN`, `DURATION_NOT_STATED` |
| Collar rot | `SOIL_MOISTURE_HAS_NO_USABLE_NUMBER`, `DURATION_NOT_STATED` |

## 3. When a rule may be added or completed

1. The statement is about this disease on this crop and stands in the knowledge base with a source that was read in full.
2. The number has a unit, and it is clear what was measured.
3. The evidence covers Gujarat, and a source places the disease there.
4. No open question exists between sources.
5. For a conclusion also: no open condition is left, a duration is stated and can be shown with stored readings, **and** an expert has approved
   the rule. The approval of a knowledge base entry is not enough.

A change of a number or condition needs a new rule version and a new registry version.

## 4. Protection

- At every request the exact statement is looked up again. If it was changed, removed, or has a new open question, the rule stops.
- The safety check compares every limit with the numbers in the statement. An invented number blocks the whole answer.
- A test makes sure that every knowledge base entry has either a rule or a written reason.

## 5. Questions for the reviewer

1. Are the five numbers suitable for Gujarat, and at which soil depth?
2. For how long must each condition last?
3. From how many hours is leaf wetness "long" for target spot?
4. Which soil moisture matters for root rot and collar rot, and how should it be measured?
5. Is a risk level useful for any of these diseases at all, and who would validate it?

# Phase 6 — Environmental interpretation rules

For: the agricultural reviewer and the project team. Date: 26 December 2026. Engine 1.0.0, knowledge base 1.3.0.

**There are three rules. Everything else answers `INSUFFICIENT_EVIDENCE`. No expert has approved a rule, and none of them says that a
disease is present or likely.**

Code: [rules.py](../../../ai-service/app/services/environmental_intelligence/rules.py).

## 1. When a rule may exist

All of these must be true:

1. A source itself pairs a word such as "high" with a number.
2. It is clear what was measured, and in which unit.
3. The statement is in the knowledge base, was read in full, and has no open question.
4. A source for it covers India including Gujarat.

## 2. The three rules

| | ENV-COT-RH-HIGH | ENV-COT-SOILT-HIGH | ENV-GNT-SOILT-HIGH |
| --- | --- | --- | --- |
| Crop | Cotton | Cotton | Groundnut |
| Parameter | Relative humidity | Soil temperature | Soil temperature |
| Range | 85 % and above | 35 to 39 °C | 30 to 35 °C |
| Result | `HIGH_HUMIDITY` | `HIGH_SOIL_TEMPERATURE` | `HIGH_SOIL_TEMPERATURE` |
| Evidence claims | `COTTON_BACTERIAL_BLIGHT/favourable_conditions/1db9910b`, `COTTON_TARGET_SPOT/favourable_conditions/2cf0fad5` | `COTTON_ROOT_ROT/favourable_conditions/c7049755` | `GROUNDNUT_COLLAR_ROT/favourable_conditions/27a1ca70` |
| Sources | `SRC_CICR`, `SRC_T_BLB` | `SRC_CICR`, `SRC_T_ROOT` | `SRC_T_CRP1`, `SRC_DGR_DIS` |
| Evidence strength | strong | strong | strong |
| Area | India including Gujarat | India including Gujarat | India including Gujarat |
| Approval | `NOT_EXPERT_APPROVED` | `NOT_EXPERT_APPROVED` | `NOT_EXPERT_APPROVED` |

"Strong" means that two independent sources stand behind the knowledge base statement. It does not mean that the rule was tested.

## 3. What each source really says

| Rule | Source wording | Weak point |
| --- | --- | --- |
| Cotton humidity | CICR: "high humidity (>85)". TNAU: "Relative humidity of 85 per cent" | Other passages use 65 to 90, above 75 or above 80 percent |
| Cotton soil | TNAU: "High soil temperature (35-39 °C)". CICR: "Soil temperatures rising between 35 °C and 39 °C" | The word "high" is only in TNAU, from Tamil Nadu |
| Groundnut soil | TNAU: "High soil temperature (30-35 °C)". ICAR-DGR: "develops best at temperature between 31 and 35 °C" | The word "high" is only in TNAU. ICAR-DGR does not say that it means the soil |

Limits that hold for all three, and are sent with every result:

- The texts describe what suits a disease. Only the word and the number are used. "High" does not mean harmful for the crop.
- One reading describes one place at one moment.
- No number was measured for Gujarat, and no source gives the depth of the soil measurement.
- The sources give ranges. Cotton soil of 41 °C is not described, but that does not mean it is normal.

## 4. What is not described, and why

| Parameter | Crop | Reason |
| --- | --- | --- |
| Air temperature | Both | Numbers belong to single diseases. No source gives a warm or cool range that holds for the crop in Gujarat |
| Relative humidity | Groundnut | The reviewed statement only says "high humidity". ICAR-DGR has the number 80, but it is not in the knowledge base |
| Soil temperature 28 to 32 °C | Cotton | The word "warm" is ours. CICR gives this only as the range in which nematodes multiply fastest |
| Soil moisture | Both | 15 to 20 percent and 16 percent exist, but no source says by volume or by weight |
| Light | Both | No number in any source of the knowledge base |
| Leaf wetness | Both | Only words such as "long". Sources mean hours of wetness, and a sensor gives a momentary value |
| Any | Another state | The evidence was reviewed for Gujarat only (`REGION_NOT_COVERED`) |

## 5. Safety net

At every request the engine looks up the exact statement again. If it was changed, removed, given an open question, or lost its source,
the rule stops with `EVIDENCE_WITHDRAWN` until somebody has looked at it.

An evidence ID can hold the name of a disease, because the source text is filed there. Every answer with evidence says that this does not
mean that the disease is present. **Do not show the evidence IDs to farmers.**

## 6. Questions for the reviewer

1. Are the three words and ranges suitable for Gujarat, and at which soil depth?
2. From which value should humidity be called high for cotton and for groundnut?
3. Which source gives suitable air temperature, soil moisture and light ranges for each crop stage in Gujarat?
4. May ICAR-DGR's 80 percent be added to the groundnut entries of the knowledge base?

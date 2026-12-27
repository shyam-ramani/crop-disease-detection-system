"""Describes a value with the words that the sources use, for example "high soil temperature". A description is not a verdict.

A rule exists only where a source itself pairs a word with a number for a clearly named measurement. Cotton soil of 28 to 32 °C has
no rule: there the word "warm" is ours, and the source only gives the range in which nematodes multiply fastest.
Every rule repeats the knowledge base statement word for word. If the statement changes, or gets an open question, the rule stops working
until somebody has looked at it again.

The statements come from texts about conditions that suit certain diseases. This module uses only the word and the number. It
must never say, or let the caller conclude, that a disease is present or likely: that needs far more than one reading.
"""

from dataclasses import dataclass
from typing import List, Optional, Tuple

from app.schemas.environment import Interpretation
from app.services.claims import SCOPE_ORDER, Claim, condition_claim
from app.services.environmental_intelligence.quality import Checked
from app.services.knowledge import KnowledgeBase


@dataclass(frozen=True)
class Rule:
    rule_id: str
    crop: str
    parameter: str
    measurement_type: str
    unit: str
    lowest: float  # both limits belong to the range
    highest: Optional[float]
    condition: str
    text: str
    statements: Tuple[Tuple[str, str], ...]  # knowledge base entry, exact text
    limitations: Tuple[str, ...]


_WORD_ONLY = "High is the word of the sources. It does not say whether the value is good or bad for the crop."
_ONE_MOMENT = "One reading describes one place at one moment, not the whole field or the whole day."
_NOT_LOCAL = "The evidence covers India including Gujarat, but the number was not measured for Gujarat."
_ONLY_THIS_RANGE = "The sources give a range, so hotter soil is not described either. That does not mean it is normal."
_DEPTH = "The sources do not give the depth of the soil measurement."
_COMMON = (_WORD_ONLY, _ONE_MOMENT, _NOT_LOCAL)
_SOIL = _COMMON + (_ONLY_THIS_RANGE, _DEPTH)

RULES = (
    Rule("ENV-COT-RH-HIGH", "cotton", "relative_humidity", "RELATIVE_HUMIDITY", "percent", 85, None, "HIGH_HUMIDITY",
         "The relative humidity is high. The sources for cotton speak of high humidity at about 85 percent or more.",
         (("COTTON_BACTERIAL_BLIGHT", "Warm, humid weather: relative humidity near or above 85 percent"),
          ("COTTON_TARGET_SPOT", "25 to 30 C, humidity above 85 percent and long leaf wetness")),
         _COMMON + ("Sources do not agree on where high humidity begins. Other passages use 65 to 90, above 75 or above 80 percent.",)),
    Rule("ENV-COT-SOILT-HIGH", "cotton", "soil_temperature", "SOIL_TEMPERATURE", "celsius", 35, 39, "HIGH_SOIL_TEMPERATURE",
         "The soil temperature is high. For cotton, a source calls 35 to 39 °C a high soil temperature.",
         (("COTTON_ROOT_ROT", "Hot soil of about 35 to 39 C"),),
         _SOIL + ("The word high comes from TNAU in Tamil Nadu. ICAR-CICR gives the same soil range without that word.",)),
    Rule("ENV-GNT-SOILT-HIGH", "groundnut", "soil_temperature", "SOIL_TEMPERATURE", "celsius", 30, 35, "HIGH_SOIL_TEMPERATURE",
         "The soil temperature is high. For groundnut, a source calls 30 to 35 °C a high soil temperature.",
         (("GROUNDNUT_COLLAR_ROT", "Hot soil, about 30 to 35 C, with low moisture"),),
         _SOIL + ("The word high comes from TNAU in Tamil Nadu. ICAR-DGR gives 31 to 35 °C, without that word and without "
                  "saying that it means the soil.",
                  "The sources name low moisture together with this range. Moisture is not judged here.")),
)

NOTHING_SAID = "Nothing is said about this value, because the evidence does not cover it."
NO_USABLE_READING = "There is no usable reading, so nothing is said about this parameter."


def claims_of(kb: KnowledgeBase, rule: Rule) -> Optional[List[Claim]]:
    """The claims behind a rule, or None if even one of them is gone, was changed or may not be used."""
    found = [condition_claim(kb, rule.crop, entry_id, text) for entry_id, text in rule.statements]
    return None if any(c is None or c.problem for c in found) else found


def _nothing(item: Checked, crop: str, reason: str, rule: Optional[Rule] = None) -> Interpretation:
    return Interpretation(
        parameters=[item.reading.parameter], sensor_id=item.reading.sensor_id, observed_value=item.value, unit=item.reading.unit,
        crop=crop, status="INSUFFICIENT_EVIDENCE", interpretation=NOTHING_SAID, reasons=[reason], rule_id=rule and rule.rule_id)


def describe(kb: Optional[KnowledgeBase], crop: str, item: Checked, region_covered: bool) -> Tuple[Interpretation, List[Claim]]:
    """One usable reading in, one description out. The caller must have checked that the reading is usable."""
    reading = item.reading
    rules = [r for r in RULES if (r.crop, r.parameter, r.measurement_type, r.unit)
             == (crop, reading.parameter, reading.measurement_type, reading.unit)]
    if not rules:
        return _nothing(item, crop, "NO_RULE_FOR_THIS_MEASUREMENT"), []
    if not region_covered:
        return _nothing(item, crop, "REGION_NOT_COVERED"), []
    rule = next((r for r in rules if r.lowest <= item.value and (r.highest is None or item.value <= r.highest)), None)
    if rule is None:
        return _nothing(item, crop, "VALUE_NOT_COVERED"), []
    claims = None if kb is None else claims_of(kb, rule)
    if not claims:
        return _nothing(item, crop, "KNOWLEDGE_UNAVAILABLE" if kb is None else "EVIDENCE_WITHDRAWN", rule), []
    return Interpretation(
        parameters=[rule.parameter], sensor_id=reading.sensor_id, observed_value=item.value, unit=rule.unit, crop=crop,
        status="DESCRIBED", condition=rule.condition, interpretation=rule.text, reasons=[], rule_id=rule.rule_id,
        evidence_claim_ids=[c.claim_id for c in claims], source_ids=list(dict.fromkeys(s for c in claims for s in c.source_ids)),
        # Several claims are only as local as the least local one. The first one is the main support, so it gives the strength.
        geographic_scope=max((c.scope for c in claims), key=SCOPE_ORDER.index), evidence_status=claims[0].strength,
        verification_status="NOT_EXPERT_APPROVED", limitations=list(rule.limitations)), claims

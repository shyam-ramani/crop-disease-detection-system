"""Every knowledge base entry, with its rule or with the reason why it has none.

A rule holds only numbers that stand in a knowledge base statement about this very disease. What the sources name but no reading can show
is listed as an open condition. While a rule has an open condition, or is not approved by an expert, it can never give a conclusion.

Reasons and source wording: docs/agricultural-intelligence/phase-7-disease-risk-scoring/02_DISEASE_ENVIRONMENTAL_EVIDENCE_REGISTER.md
"""

from dataclasses import dataclass
from typing import Dict, Optional, Tuple

REGISTRY_VERSION = "1.0.0"


@dataclass(frozen=True)
class Condition:
    parameter: str
    measurement_type: str
    unit: str
    lowest: float
    highest: Optional[float]  # belongs to the range
    lowest_included: bool = True

    def holds(self, value: float) -> bool:
        above = value >= self.lowest if self.lowest_included else value > self.lowest
        return above and (self.highest is None or value <= self.highest)


@dataclass(frozen=True)
class Rule:
    rule_id: str
    crop: str
    disease_id: str
    statement: str  # exact text of the favourable-conditions claim
    conditions: Tuple[Condition, ...]
    open_conditions: Tuple[Tuple[str, str], ...]  # code, text
    limitations: Tuple[str, ...]
    version: str = "1.0.0"
    expert_approved: bool = False


CONFLICT = "SOURCES_DISAGREE_ON_MOISTURE"  # the one open condition that is a conflict and not only a gap
_DURATION = ("DURATION_NOT_STATED", "The sources do not say for how long the conditions must last. One reading shows only one moment.")
_NOT_LOCAL = "The evidence covers India including Gujarat, but the numbers were not measured for Gujarat or for any district."
_AGENT = "Readings do not show whether the disease agent is in the field or whether the variety can be infected."
_DEPTH = "The sources do not give the depth of the soil measurement."
_COMMON = (_NOT_LOCAL, _AGENT)


def _soil(lowest: float, highest: float) -> Tuple[Condition, ...]:
    return (Condition("soil_temperature", "SOIL_TEMPERATURE", "celsius", lowest, highest),)


RULES: Dict[str, Rule] = {r.disease_id: r for r in (
    Rule("RISK-COT-BACTERIAL-BLIGHT", "cotton", "COTTON_BACTERIAL_BLIGHT",
         "Warm, humid weather: relative humidity near or above 85 percent",
         (Condition("relative_humidity", "RELATIVE_HUMIDITY", "percent", 85, None),),
         (("WARMTH_HAS_NO_AGREED_NUMBER",
           "The statement says warm weather without a number. The sources behind it differ: 25 to 35 or 30 to 40 °C."),
          _DURATION),
         _COMMON + ("High humidity alone says nothing about this disease.",)),
    Rule("RISK-COT-TARGET-SPOT", "cotton", "COTTON_TARGET_SPOT",
         "25 to 30 C, humidity above 85 percent and long leaf wetness",
         (Condition("air_temperature", "AIR_TEMPERATURE", "celsius", 25, 30),
          Condition("relative_humidity", "RELATIVE_HUMIDITY", "percent", 85, None, lowest_included=False)),
         (("LEAF_WETNESS_HAS_NO_NUMBER", "The source asks for long leaf wetness, but gives no hours."), _DURATION),
         _COMMON + ("One source only.", "The source describes the weather of August to October, not a single moment.")),
    Rule("RISK-COT-ROOT-ROT", "cotton", "COTTON_ROOT_ROT", "Hot soil of about 35 to 39 C", _soil(35, 39),
         ((CONFLICT, "One source names moisture that comes and goes, the other names dry soil after heavy rain."), _DURATION),
         _COMMON + (_DEPTH, "High soil temperature alone says nothing about this disease.",
                    "A national source rates this disease as minor in the zone that includes Gujarat.")),
    Rule("RISK-COT-ROOT-NEMATODES", "cotton", "COTTON_ROOT_NEMATODES",
         "Warm soil of 28 to 32 C; sandy soil for root-knot, finer soil for reniform", _soil(28, 32),
         (("SOIL_TYPE_NOT_KNOWN", "The soil type matters for the kind of nematode, and it is not part of the message."), _DURATION),
         _COMMON + (_DEPTH, "The range is the one in which the nematodes multiply fastest. It does not show that they are present.",
                    "One source only.")),
    Rule("RISK-GNT-COLLAR-ROT", "groundnut", "GROUNDNUT_COLLAR_ROT", "Hot soil, about 30 to 35 C, with low moisture", _soil(30, 35),
         (("SOIL_MOISTURE_HAS_NO_USABLE_NUMBER", "The sources name low soil moisture, but not how it is measured or where low begins."), _DURATION),
         _COMMON + (_DEPTH, "High soil temperature alone says nothing about this disease.",
                    "Only one of the two sources says that the temperature is that of the soil.")),
)}

# Entry: (evidence class, reason). Together with RULES this covers every entry of the knowledge base; a test makes sure of it.
NO_RULE: Dict[str, Tuple[str, str]] = {
    "COTTON_ALTERNARIA_LEAF_SPOT": ("INSUFFICIENT_EVIDENCE", "The sources give three different temperature ranges, humidity has no number, "
                                                             "and rain is not measured."),
    "COTTON_LEAF_CURL_DISEASE": ("GEOGRAPHICALLY_LIMITED", "No source places this disease in Gujarat."),
    "COTTON_FUSARIUM_WILT": ("GEOGRAPHICALLY_LIMITED", "The soil temperature comes only from Tamil Nadu."),
    "COTTON_VERTICILLIUM_WILT": ("GEOGRAPHICALLY_LIMITED", "The temperature comes only from Tamil Nadu."),
    "COTTON_LEAF_REDDENING": ("NOT_DISEASE_SPECIFIC", "This is a disorder of the plant, not an infection. Its source was not read in full."),
    "COTTON_LEAFHOPPER_INJURY": ("NOT_DISEASE_SPECIFIC", "This is insect damage. The statement has no number."),
    "COTTON_HERBICIDE_INJURY": ("NOT_DISEASE_SPECIFIC", "This is damage by a product, not a disease."),
    "COTTON_LEAF_VARIEGATION": ("NOT_DISEASE_SPECIFIC", "The cause is not established, so it does not count as a disease."),
    "COTTON_GREY_MILDEW": ("GEOGRAPHICALLY_LIMITED", "The sources place it only in the wider zone. Rain is not measured either."),
    "COTTON_CERCOSPORA_LEAF_SPOT": ("CONFLICTING_EVIDENCE", "One source names wet weather, others name drought."),
    "COTTON_MYROTHECIUM_LEAF_SPOT": ("INSUFFICIENT_EVIDENCE", "The statement has no number."),
    "COTTON_RUST": ("INSUFFICIENT_EVIDENCE", "The statement has no number."),
    "COTTON_ANTHRACNOSE": ("GEOGRAPHICALLY_LIMITED", "The conditions come only from a worldwide source."),
    "COTTON_BOLL_ROT_FUNGAL": ("INSUFFICIENT_EVIDENCE", "The statement names rain, crop density and nitrogen. None of them is measured."),
    "COTTON_BOLL_ROT_INTERNAL": ("INSUFFICIENT_EVIDENCE", "The statement has no number."),
    "COTTON_TOBACCO_STREAK_VIRUS": ("CONFLICTING_EVIDENCE", "One source names insects and weeds, the other cool and humid nights."),
    "COTTON_PARAWILT": ("NOT_DISEASE_SPECIFIC", "This is a disorder of the plant, not an infection. The statement has no number."),
    "GROUNDNUT_EARLY_LEAF_SPOT": ("INSUFFICIENT_EVIDENCE", "The statement has no number."),
    "GROUNDNUT_LATE_LEAF_SPOT": ("CONFLICTING_EVIDENCE", "One source gives 20 °C, the other 25 to 30 °C."),
    "GROUNDNUT_RUST": ("INSUFFICIENT_EVIDENCE", "The source gives a single temperature of about 20 °C, not a range. "
                                                 "Humidity and wetness have no number."),
    "GROUNDNUT_ALTERNARIA_LEAF_DISEASE": ("INSUFFICIENT_EVIDENCE", "The source gives only a lower limit of 20 °C, which almost every "
                                                                   "warm day passes. Humidity and wetness have no number."),
    "GROUNDNUT_ROSETTE": ("GEOGRAPHICALLY_LIMITED", "Our sources do not confirm this disease in India, and no conditions are recorded."),
    "GROUNDNUT_BUD_NECROSIS": ("INSUFFICIENT_EVIDENCE", "The statement is about the insect that carries the virus and has no number."),
    "GROUNDNUT_STEM_NECROSIS": ("UNVERIFIED", "The source was not read in full, and it names a weed and no weather."),
    "GROUNDNUT_PEANUT_CLUMP": ("INSUFFICIENT_EVIDENCE", "The statement names heavy rain, which is not measured."),
    "GROUNDNUT_PEANUT_MOTTLE": ("INSUFFICIENT_EVIDENCE", "No conditions are recorded."),
    "GROUNDNUT_STEM_ROT": ("INSUFFICIENT_EVIDENCE", "The sources differ, and it is not clear whether the temperature is "
                                                     "that of the air or the soil."),
    "GROUNDNUT_DRY_ROOT_ROT": ("GEOGRAPHICALLY_LIMITED", "The conditions come from other states of India."),
    "GROUNDNUT_AFLATOXIN_RISK": ("UNVERIFIED", "The source was read only in part. It is about drought, which is not measured."),
    "GROUNDNUT_IRON_CHLOROSIS": ("NOT_DISEASE_SPECIFIC", "This is a nutrient shortage, not an infection. It depends on lime in the soil."),
    "GROUNDNUT_WEB_BLOTCH": ("GEOGRAPHICALLY_LIMITED", "The conditions come only from the United States."),
    "GROUNDNUT_LEAF_SCORCH": ("GEOGRAPHICALLY_LIMITED", "The conditions come only from the United States."),
    "GROUNDNUT_ROOT_KNOT_NEMATODE": ("GEOGRAPHICALLY_LIMITED", "The conditions come only from the United States."),
}

STATUS_OF_CLASS = {
    "INSUFFICIENT_EVIDENCE": "INSUFFICIENT_EVIDENCE", "UNVERIFIED": "INSUFFICIENT_EVIDENCE", "CONFLICTING_EVIDENCE": "CONFLICTING_EVIDENCE",
    "GEOGRAPHICALLY_LIMITED": "GEOGRAPHIC_SCOPE_MISMATCH", "NOT_DISEASE_SPECIFIC": "UNSUPPORTED_DISEASE",
}

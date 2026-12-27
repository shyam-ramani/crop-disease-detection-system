"""Every fixed text of the engine. None of them says that a disease is present, absent, likely or unlikely."""

STATEMENT = ("This is not a disease diagnosis and not a risk level. It does not say that a disease is present, absent, likely or unlikely.")

EXPLANATIONS = {
    "ASSESSMENT_AVAILABLE": "Every condition of the approved rule was compared with the readings. Other causes and conditions were not looked at.",
    "REVIEW_REQUIRED": "No conclusion is given until an agricultural expert has looked at this.",
    "CONFLICTING_EVIDENCE": "The sources disagree on a condition that matters, so no conclusion is possible.",
    "INSUFFICIENT_EVIDENCE": "The evidence does not cover everything that is needed, so no conclusion is possible. "
                             "This does not mean that the risk is low.",
    "INSUFFICIENT_DATA": "A reading that is needed is missing or cannot be used. This does not mean that the risk is low.",
    "STALE_ENVIRONMENTAL_DATA": "A reading that is needed is too old to describe the present. This does not mean that the risk is low.",
    "INVALID_ENVIRONMENTAL_DATA": "A reading that is needed is not valid. This does not mean that the risk is low.",
    "GEOGRAPHIC_SCOPE_MISMATCH": "The evidence is not known to be valid for this place, so nothing is compared.",
    "UNSUPPORTED_DISEASE": "This is not a disease that the engine can look at for this crop.",
}

REASONS = {
    "NOT_IN_KNOWLEDGE_BASE": "No entry with this name exists for this crop. Labels of the photo model are not accepted.",
    "STATE_NOT_GIVEN": "The state of the farm is not given. The evidence was reviewed for Gujarat only.",
    "REGION_NOT_COVERED": "The evidence was reviewed for Gujarat only.",
    "GUJARAT_NOT_ESTABLISHED": "No source places this disease in Gujarat.",
    "EVIDENCE_WITHDRAWN": "The statement behind the rule was changed, removed or may no longer be used.",
    "EVIDENCE_CONFLICT": "The statement behind the rule now has an open question between sources.",
    "READING_MISSING": "There is no value for a parameter that is needed.",
    "READING_INVALID": "The reading of a parameter that is needed is not valid.",
    "READING_STALE": "The reading of a parameter that is needed is too old.",
    "READING_SUSPICIOUS": "The reading of a parameter that is needed is unusual or contradicts itself.",
    "READING_UNCALIBRATED": "The sensor for a parameter that is needed is not known to be calibrated.",
    "SENSORS_DISAGREE": "Several sensors measured this parameter. Some are inside the documented range and some are outside.",
    "NOT_EXPERT_APPROVED": "No expert has approved this rule.",
    "SAFETY_CHECK_FAILED": "The result did not pass the last safety check and was withheld.",
}

LIMITATIONS = [
    "No risk level and no probability is given, because no source and no validated model supports one.",
    "A value inside a documented range is not a warning, and a value outside it is not an all-clear.",
    "Rain, soil type, variety, crop stage, earlier crops, insects and weeds are not taken into account.",
    "No expert has approved a rule, and nothing was tested with real sensors or in a field in Gujarat.",
]

"""Last check before a result leaves the engine. It looks only at the finished response and at the original data, not at earlier decisions."""

import re
from typing import List

from app.schemas.disease_risk import DiseaseRiskResponse
from app.schemas.environment import EnvironmentalAssessmentResponse
from app.services.claims import LOCAL_SCOPES, condition_claim
from app.services.disease_risk.rule_registry import RULES
from app.services.knowledge import KnowledgeBase

_ADVICE = re.compile(r"\b(spray\w*|\w*icides?|dose|dosage|apply|treat(ment|ed|ing)?|neem|trichoderma|sulphur|copper)\b", re.I)
_CLAIM = re.compile(r"\b(probabilit\w+ of|outbreak|epidemic|will (occur|develop|spread)|has been (found|detected|confirmed)|"
                    r"high risk|safe from)\b", re.I)


def problems(kb: KnowledgeBase, environment: EnvironmentalAssessmentResponse, response: DiseaseRiskResponse, region: str) -> List[str]:
    """Every rule that the result breaks. One problem is enough to withhold all of it."""
    found = []
    usable = {q.reading_index for q in environment.sensor_quality if q.usable_for_interpretation}
    values = {r.reading_index: r for r in environment.sensor_readings}
    proven = {e.claim_id for e in response.evidence}
    state = ((environment.location and environment.location.state) or "").strip().casefold()
    for item in response.diseases:
        rule = RULES.get(item.disease_id)
        if item.conditions or item.environmental_match:
            claim = rule and condition_claim(kb, response.crop, rule.disease_id, rule.statement)
            if claim is None or claim.problem or claim.scope not in LOCAL_SCOPES:
                found.append("EVIDENCE_NOT_USABLE")
                continue
            if item.evidence_claim_ids != [claim.claim_id] or claim.claim_id not in proven or not set(item.source_ids) <= set(kb.sources):
                found.append("EVIDENCE_DOES_NOT_MATCH")
            if state != region.casefold():
                found.append("PLACE_NOT_ESTABLISHED")
            numbers = {float(n) for n in re.findall(r"\d+(?:\.\d+)?", claim.text)}
            for c in item.conditions:
                if not {n for n in (c.documented_lowest, c.documented_highest) if n is not None} <= numbers:
                    found.append("NUMBER_NOT_IN_EVIDENCE")
                if not set(c.reading_indexes) <= usable:
                    found.append("READING_NOT_USABLE")
                elif any((values[i].parameter, values[i].measurement_type, values[i].unit) != (c.parameter, c.measurement_type, c.unit)
                         for i in c.reading_indexes) or [values[i].value for i in c.reading_indexes] != c.observed_values:
                    found.append("READING_DOES_NOT_MATCH")
        concluded = item.status == "ASSESSMENT_AVAILABLE"
        if concluded and (rule is None or not rule.expert_approved or rule.open_conditions or item.verification_status != "EXPERT_APPROVED"):
            found.append("CONCLUSION_NOT_ALLOWED")
        if concluded != (item.environmental_match is not None):
            found.append("CONCLUSION_NOT_ALLOWED")
        texts = [item.explanation, *item.limitations, *(n.message for n in item.reasons + item.open_conditions)]
        found += [code for code, bad in (("ADVICE_TEXT", _ADVICE), ("RISK_TEXT", _CLAIM)) if any(bad.search(t) for t in texts)]
    return sorted(set(found))

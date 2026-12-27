"""Compares readings with one rule. It reads the quality marks of the environmental assessment and never judges a reading again."""

from typing import List, Tuple

from app.schemas.disease_risk import ConditionResult, DiseaseAssessment
from app.schemas.environment import EnvironmentalAssessmentResponse, Notice
from app.services.claims import LOCAL_SCOPES, KNOWN_IN_GUJARAT, Claim, condition_claim
from app.services.disease_risk import messages
from app.services.disease_risk.rule_registry import CONFLICT, NO_RULE, RULES, STATUS_OF_CLASS, Condition, Rule
from app.services.knowledge import KnowledgeBase

# If several readings are unusable, the first status found here is reported.
_DATA_STATUS = (("READING_INVALID", "INVALID_ENVIRONMENTAL_DATA"), ("READING_STALE", "STALE_ENVIRONMENTAL_DATA"),
                ("READING_MISSING", "INSUFFICIENT_DATA"), ("READING_SUSPICIOUS", "INSUFFICIENT_DATA"),
                ("READING_UNCALIBRATED", "INSUFFICIENT_DATA"), ("SENSORS_DISAGREE", "INSUFFICIENT_DATA"))


def _notices(codes: List[str]) -> List[Notice]:
    return [Notice(code=c, message=messages.REASONS[c]) for c in dict.fromkeys(codes)]


def _result(disease_id: str, status: str, codes: List[str], **more) -> DiseaseAssessment:
    return DiseaseAssessment(disease_id=disease_id, status=status, reasons=_notices(codes) + more.pop("extra", []),
                             explanation=messages.EXPLANATIONS[status], **more)


def withheld(disease_id: str) -> DiseaseAssessment:
    """What is left of a result that did not pass the safety check."""
    return _result(disease_id, "REVIEW_REQUIRED", ["SAFETY_CHECK_FAILED"])


def _compare(condition: Condition, environment: EnvironmentalAssessmentResponse, claim_id: str) -> ConditionResult:
    current = [(q, r) for q, r in zip(environment.sensor_quality, environment.sensor_readings, strict=True)
               if q.parameter == condition.parameter and q.is_current]
    # The type and the unit must be those of the source: soil water by volume says nothing about soil water by mass.
    usable = [(q, r) for q, r in current if q.usable_for_interpretation
              and (r.measurement_type, r.unit) == (condition.measurement_type, condition.unit)]
    inside = {condition.holds(r.value) for _, r in usable}
    if len(inside) == 1:
        result, reasons = "INSIDE_DOCUMENTED_RANGE" if inside.pop() else "OUTSIDE_DOCUMENTED_RANGE", []
    elif inside:
        result, reasons = "NOT_COMPARED", ["SENSORS_DISAGREE"]
    else:
        result, reasons = "NOT_COMPARED", sorted({f"READING_{q.status}" for q, _ in current if q.status != "VALID"}) or ["READING_MISSING"]
    return ConditionResult(
        parameter=condition.parameter, measurement_type=condition.measurement_type, unit=condition.unit,
        documented_lowest=condition.lowest, documented_highest=condition.highest, lowest_included=condition.lowest_included,
        result=result, reading_indexes=[q.reading_index for q, _ in usable], observed_values=[r.value for _, r in usable],
        reasons=reasons, evidence_claim_id=claim_id)


def _apply(rule: Rule, claim: Claim, environment: EnvironmentalAssessmentResponse) -> DiseaseAssessment:
    compared = [_compare(c, environment, claim.claim_id) for c in rule.conditions]
    codes = [code for c in compared for code in c.reasons]
    still_open = [Notice(code=code, message=text) for code, text in rule.open_conditions]
    match = None
    if codes:
        status = next(s for code, s in _DATA_STATUS if code in codes)
    elif still_open:
        status = "CONFLICTING_EVIDENCE" if any(n.code == CONFLICT for n in still_open) else "INSUFFICIENT_EVIDENCE"
    elif not rule.expert_approved:
        status, codes = "REVIEW_REQUIRED", ["NOT_EXPERT_APPROVED"]
    else:
        status = "ASSESSMENT_AVAILABLE"
        every = all(c.result == "INSIDE_DOCUMENTED_RANGE" for c in compared)
        match = "ALL_DOCUMENTED_CONDITIONS_PRESENT" if every else "NOT_ALL_DOCUMENTED_CONDITIONS_PRESENT"
    return _result(
        rule.disease_id, status, codes, extra=still_open, environmental_match=match, conditions=compared, open_conditions=still_open,
        evidence_class="USABLE_FOR_EXPERIMENTAL_RULE", rule_id=rule.rule_id, rule_version=rule.version,
        evidence_claim_ids=[claim.claim_id], source_ids=list(claim.source_ids), geographic_scope=claim.scope, evidence_status=claim.strength,
        verification_status="EXPERT_APPROVED" if rule.expert_approved else "NOT_EXPERT_APPROVED", limitations=list(rule.limitations))


def assess_disease(kb: KnowledgeBase, environment: EnvironmentalAssessmentResponse, disease_id: str,
                   place_problem: str) -> Tuple[DiseaseAssessment, List[Claim]]:
    """place_problem is empty if the farm lies in the area for which the evidence was reviewed."""
    entry = kb.entries.get(disease_id)
    if entry is None or entry["crop"] != environment.crop:
        return _result(disease_id, "UNSUPPORTED_DISEASE", ["NOT_IN_KNOWLEDGE_BASE"]), []
    rule = RULES.get(disease_id)
    if rule is None:
        # An entry that nobody has classified yet counts as insufficient, never as harmless.
        kind, why = NO_RULE.get(disease_id, ("INSUFFICIENT_EVIDENCE", "Nobody has looked at the evidence for this entry yet."))
        return _result(disease_id, STATUS_OF_CLASS[kind], [], extra=[Notice(code=kind, message=why)], evidence_class=kind), []
    known = {"evidence_class": "USABLE_FOR_EXPERIMENTAL_RULE", "rule_id": rule.rule_id, "rule_version": rule.version}
    if place_problem:
        return _result(disease_id, "GEOGRAPHIC_SCOPE_MISMATCH", [place_problem], **known), []
    if entry["geographic_evidence"]["gujarat"] not in KNOWN_IN_GUJARAT:
        return _result(disease_id, "GEOGRAPHIC_SCOPE_MISMATCH", ["GUJARAT_NOT_ESTABLISHED"], **known), []
    claim = condition_claim(kb, rule.crop, rule.disease_id, rule.statement)
    if claim is not None and claim.strength == "conflicting":
        return _result(disease_id, "CONFLICTING_EVIDENCE", ["EVIDENCE_CONFLICT"], **known), []
    if claim is None or claim.problem or claim.scope not in LOCAL_SCOPES:
        return _result(disease_id, "INSUFFICIENT_EVIDENCE", ["EVIDENCE_WITHDRAWN"], **known), []
    return _apply(rule, claim, environment), [claim]

"""Last check before an advisory leaves the service. It works everything out again and trusts no earlier step, no model and no web page."""

from typing import Any, Dict, List, Optional

from app.schemas.advisory import Action, AdvisoryRequest, AdvisoryResponse, SourcedStatement, WeatherReport
from app.services.agentic_advisory import prediction_context
from app.services.agentic_advisory.knowledge_retrieval import DETAILS, retrieve
from app.services.agentic_advisory.soil_agent import assess, usable
from app.services.agentic_advisory.source_verification import evidence_state
from app.services.agentic_advisory.texts import TEXTS
from app.services.claims import Claim
from app.services.knowledge import KnowledgeBase
from app.services.recommendation_engine.eligibility import entry_blockers
from app.services.recommendation_engine.safety import product_names, text_problems


def _action_problems(kb: KnowledgeBase, item: Action, claim: Optional[Any], language: str, in_soil: bool, soil: set, approved: bool) -> List[str]:
    if claim is None:
        return ["UNKNOWN_CLAIM"]
    found = []
    if item.original_text != claim.text or item.action not in (claim.text, DETAILS[claim.claim_id].get(language)):
        found.append("TEXT_CHANGED")
    if text_problems(item.original_text, product_names(kb)) or text_problems(item.action, product_names(kb)):
        found.append("CHEMICAL_OR_DOSE")
    if item.source_ids != list(claim.source_ids):
        found.append("SOURCES_DO_NOT_MATCH")
    if item.evidence_state not in (evidence_state(kb, claim), "EXPERT_REVIEW_REQUIRED") or item.applicability != claim.scope or item.category != claim.category:
        found.append("EVIDENCE_RAISED")
    needed = set(DETAILS[claim.claim_id]["soil"])
    if bool(needed) != in_soil or not needed <= soil:
        found.append("SOIL_ADVICE_WITHOUT_SOIL_TEST")
    if not approved and not item.requires_expert_review:
        found.append("REVIEW_NOT_MARKED")
    fixed = {t[language] for group in ("why", "notes") for t in TEXTS[group].values()}
    if not {item.why_it_matters, *(c.message for c in item.conditions)} <= fixed:
        found.append("TEXT_CHANGED")
    return found


def problems(kb: KnowledgeBase, entry: Dict[str, Any], request: AdvisoryRequest, response: AdvisoryResponse, weather: Optional[WeatherReport],
             research_mode: bool) -> List[str]:
    """Every rule that is broken. One is enough to withhold all steps. `weather` is what the weather tool really returned."""
    found: List[str] = []
    p = request.prediction
    decision = prediction_context.check(kb, request, response.generated_at)
    if decision.entry is None and not prediction_context.draft_allowed(decision):
        found.append("PREDICTION_NOT_ELIGIBLE")
    if (response.prediction_id, response.crop, response.disease, response.model_version) != (p.prediction_id, p.crop, p.disease, p.model_version) or entry["crop"] != p.crop:
        found.append("PREDICTION_CHANGED")
    if entry["disease_id"] not in kb.index["model_class_map"][p.crop][p.disease]["disease_ids"] or response.disease_name != entry["display_name"]:
        found.append("PREDICTION_CHANGED")
    approved = not entry_blockers(entry)
    if response.status != ("AVAILABLE" if approved else "DRAFT_FOR_EXPERT_REVIEW") or (not approved and not research_mode):
        found.append("NOT_APPROVED")
    if not approved and not response.expert_review_required:
        found.append("REVIEW_NOT_MARKED")

    evidence = retrieve(kb, entry)
    steps = {c.claim_id: c for c in evidence.steps}
    report = assess(request.farm_context, response.generated_at.date())
    if response.soil != report:
        found.append("SOIL_VALUE_INVENTED")
    groups = ((response.immediate_actions, False), (response.prevention_steps, False), (response.soil_management, True))
    actions = [a for items, _ in groups for a in items]
    for items, in_soil in groups:
        for item in items:
            found += _action_problems(kb, item, steps.get(item.claim_id), response.language, in_soil, usable(report), approved)
    if len({a.claim_id for a in actions}) != len(actions):
        found.append("REPEATED_ADVICE")

    section, plan = response.weather_precautions, response.monitoring_plan
    if section.report != weather or (section.status == "AVAILABLE") != (weather is not None) or (weather is None and section.documented_conditions):
        found.append("WEATHER_INVENTED")
    known: Dict[str, Claim] = {c.claim_id: c for c in (*evidence.signs, *evidence.stages, *evidence.conditions)}
    statements: List[SourcedStatement] = [*section.documented_conditions, *(plan.signs_to_look_for + plan.documented_stage if plan else [])]
    for s in statements:
        claim = known.get(s.claim_id)
        if claim is None or s.text != claim.text or s.source_ids != list(claim.source_ids) or s.evidence_state != evidence_state(kb, claim):
            found.append("STATEMENT_NOT_SOURCED")

    used = {i for item in (*actions, *statements) for i in item.source_ids}
    if {s.source_id for s in response.sources} != used or any(
            s.source_id not in kb.sources or (s.url, s.title, s.organisation, s.published or None) != tuple(
                kb.sources[s.source_id][k] or None for k in ("url", "title", "organisation", "published")) for s in response.sources):
        found.append("SOURCE_INVENTED")
    if response.treatment_information.items or any(r.used_for_advice for r in response.research_candidates):
        found.append("CHEMICAL_OR_DOSE")
    return sorted(set(found))

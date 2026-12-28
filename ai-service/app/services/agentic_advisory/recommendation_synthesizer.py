"""Puts checked claims into the sections of the advisory. It copies text and never writes any."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set

from app.schemas.advisory import Action, MonitoringPlan, Note, SourcedStatement, TreatmentInformation
from app.services.agentic_advisory.knowledge_retrieval import DETAILS, Evidence
from app.services.agentic_advisory.source_verification import evidence_state
from app.services.agentic_advisory.texts import TEXTS, note, text
from app.services.claims import Claim
from app.services.knowledge import KnowledgeBase
from app.services.recommendation_engine import messages
from app.services.recommendation_engine.eligibility import entry_blockers

_PERIOD = {"SOWING": "BEFORE_SOWING", "HARVEST": "AFTER_HARVEST"}  # every other stage is GROWING


@dataclass
class Sections:
    immediate: List[Action] = field(default_factory=list)
    prevention: List[Action] = field(default_factory=list)
    soil: List[Action] = field(default_factory=list)

    @property
    def all(self) -> List[Action]:
        return [*self.immediate, *self.prevention, *self.soil]


def time_relevance(claim_id: str, stage: Optional[str]) -> str:
    if stage is None:
        return "STAGE_NOT_KNOWN"
    return "NOW" if _PERIOD.get(stage, "GROWING") in DETAILS[claim_id]["when"] else "ANOTHER_STAGE"


def _action(kb: KnowledgeBase, entry: Dict[str, Any], claim: Any, stage: Optional[str], language: str, links: Dict[str, str]) -> Action:
    # An approval alone is not enough: a problem that is not established in Gujarat still needs an expert.
    approved, dead = not entry_blockers(entry), [s for s in claim.source_ids if links.get(s) == "NOT_FOUND"]
    draft = DETAILS[claim.claim_id].get(language)
    codes = [*([] if approved else ["NOT_APPROVED"]), "NOT_DISTRICT_SPECIFIC", *(["NO_AMOUNT"] if DETAILS[claim.claim_id]["soil"] else []),
             *(["LINK_NOT_FOUND"] if dead else [])]
    return Action(
        claim_id=claim.claim_id, action=draft or claim.text, original_text=claim.text,
        translation="ORIGINAL" if language == "en" else "DRAFT_NOT_REVIEWED" if draft else "NOT_TRANSLATED", category=claim.category,
        why_it_matters=text("why", claim.field, language), applicability=claim.scope,
        evidence_state="EXPERT_REVIEW_REQUIRED" if len(dead) == len(claim.source_ids) else evidence_state(kb, claim), source_ids=list(claim.source_ids),
        conditions=[note("notes", c, language) for c in codes], time_relevance=time_relevance(claim.claim_id, stage),
        requires_expert_review=not approved or bool(dead) or language != "en")


def soil_missing(claim_id: str, soil: Set[str]) -> bool:
    return not set(DETAILS[claim_id]["soil"]) <= soil


def sections(kb: KnowledgeBase, entry: Dict[str, Any], steps: List[Any], stage: Optional[str], soil: Set[str], language: str,
             links: Dict[str, str]) -> Sections:
    out = Sections()
    for claim in steps:
        if soil_missing(claim.claim_id, soil):
            continue
        action = _action(kb, entry, claim, stage, language, links)
        if DETAILS[claim.claim_id]["soil"]:
            out.soil.append(action)
        elif action.time_relevance == "NOW" and action.category in ("FIELD_SANITATION", "MONITORING"):
            out.immediate.append(action)
        else:
            out.prevention.append(action)
    return out


def statement(kb: KnowledgeBase, claim: Claim) -> SourcedStatement:
    return SourcedStatement(claim_id=claim.claim_id, text=claim.text, applicability=claim.scope, evidence_state=evidence_state(kb, claim),
                            source_ids=list(claim.source_ids))


def monitoring(kb: KnowledgeBase, evidence: Evidence, language: str) -> MonitoringPlan:
    return MonitoringPlan(
        signs_to_look_for=[statement(kb, c) for c in evidence.signs], documented_stage=[statement(kb, c) for c in evidence.stages],
        # Only a sourced step may name a rhythm. Otherwise none is invented.
        how_often="SEE_ACTIONS" if any(c.category == "MONITORING" for c in evidence.steps) else "NOT_ESTABLISHED",
        get_help_when=[t[language] for t in TEXTS["help"].values()])


def treatment(requested: bool, language: str) -> TreatmentInformation:
    status = "CHEMICAL_VERIFICATION_REQUIRED" if requested else "NOT_REQUESTED"
    return TreatmentInformation(status=status, message=text("treatment", status, language))


def notes(codes: List[str], language: str) -> List[Note]:
    return [note("warnings", c, language) if c in TEXTS["warnings"] else Note(code=c, message=messages.WARNINGS[c]) for c in dict.fromkeys(codes)]

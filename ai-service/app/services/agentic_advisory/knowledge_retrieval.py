"""Finds the claims of one knowledge base entry. It reuses the rules of the recommendation engine and adds no new claim."""

import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from app.services import claims
from app.services.claims import Claim
from app.services.knowledge import KnowledgeBase
from app.services.recommendation_engine import evidence
from app.services.recommendation_engine.builder import ENABLED
from app.services.recommendation_engine.safety import product_names, text_problems

# For each usable claim: when in the season it can be done, which soil values it needs, and a draft Gujarati text.
with open(os.path.join(os.path.dirname(__file__), "data", "claim_details.json"), encoding="utf-8") as _f:
    _FILE = json.load(_f)
DETAILS: Dict[str, Dict[str, Any]] = _FILE["claims"]
WEATHER_STATEMENTS = frozenset(_FILE["weather_statements"])
HELD_BACK: Dict[str, str] = {k: v["reason"] for k, v in _FILE["held_back"].items()}  # a check against the source found a difference


@dataclass
class Evidence:
    steps: List[evidence.Claim] = field(default_factory=list)
    signs: List[Claim] = field(default_factory=list)
    conditions: List[Claim] = field(default_factory=list)  # about weather only
    stages: List[Claim] = field(default_factory=list)
    withheld: List[Tuple[str, str]] = field(default_factory=list)  # claim id, reason


def _reason(claim: Claim) -> Optional[str]:
    return "CONFLICTING" if claim.strength == "conflicting" else claim.problem


def _statements(kb: KnowledgeBase, entry: Dict[str, Any], name: str, found: Evidence) -> List[Claim]:
    usable = []
    for point in entry[name]["points"]:
        claim = claims.trace(kb, entry["disease_id"], name, point)
        if _reason(claim):
            found.withheld.append((claim.claim_id, _reason(claim)))
        else:
            usable.append(claim)
    return usable


def retrieve(kb: KnowledgeBase, entry: Dict[str, Any]) -> Evidence:
    found, products = Evidence(), product_names(kb)
    for claim in evidence.claims_for(kb, entry):
        problem = _reason(claim)
        if problem is None and (claim.category not in ENABLED or text_problems(claim.text, products)):
            problem = "NOT_SUITABLE_AS_ADVICE"
        problem = problem or HELD_BACK.get(claim.claim_id)
        if problem is None and claim.claim_id not in DETAILS:
            problem = "NOT_CLASSIFIED"
        if problem:
            found.withheld.append((claim.claim_id, problem))
        else:
            found.steps.append(claim)
    found.signs = _statements(kb, entry, "early_symptoms", found)
    found.conditions = [c for c in _statements(kb, entry, "favourable_conditions", found) if c.claim_id in WEATHER_STATEMENTS]
    found.stages = _statements(kb, entry, "growth_stage_relevance", found)
    return found

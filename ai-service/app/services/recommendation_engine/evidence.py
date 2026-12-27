"""Turns knowledge base points into traceable claims and says which of them may support a recommendation.

The knowledge base gives its points no id, so the id is worked out from the entry, the field and the text. If the text
changes, the id changes too, and the claim is held back until someone has classified it again in claim_categories.json.
"""

import json
import os
from dataclasses import dataclass, replace
from typing import Any, Dict, List, Optional

from app.services import claims
from app.services.claims import LOCAL_SCOPES, SCOPE_ORDER, claim_id
from app.services.knowledge import KnowledgeBase

# Biological, neem and chemical text is left out on purpose: the knowledge base never clears it for farmers.
FIELDS = ("prevention", "cultural")

with open(os.path.join(os.path.dirname(__file__), "claim_categories.json"), encoding="utf-8") as _f:
    CATEGORIES: Dict[str, Optional[str]] = {k: v["category"] for k, v in json.load(_f)["claims"].items()}


@dataclass(frozen=True)
class Claim(claims.Claim):
    category: Optional[str]


def _claim(kb: KnowledgeBase, entry: Dict[str, Any], field: str, point: Dict[str, Any]) -> Claim:
    base = claims.trace(kb, entry["disease_id"], field, point)
    claim = Claim(**vars(base), category=CATEGORIES.get(base.claim_id))
    if claim.problem is None and claim.claim_id not in CATEGORIES:
        return replace(claim, problem="NOT_CLASSIFIED")
    if claim.problem is None and claim.category is None:
        return replace(claim, problem="NOT_SUITABLE_AS_ADVICE")
    return claim


def shared_scope(claims: List[Claim]) -> str:
    """Several claims with the same text are only as local as the least local one."""
    return max((c.scope for c in claims), key=SCOPE_ORDER.index)


def claims_for(kb: KnowledgeBase, entry: Dict[str, Any]) -> List[Claim]:
    points = {"prevention": entry["prevention"]["points"], "cultural": entry["management"]["cultural"]["points"]}
    return [_claim(kb, entry, field, p) for field in FIELDS for p in points[field]]

"""Builds recommendation items. The advice is always the exact text of a knowledge base claim; nothing is written here."""

from typing import Any, Dict, List, Tuple

from app.schemas.evidence import ClaimEvidence
from app.schemas.recommendation import RecommendationItem
from app.services.claims import proof
from app.services.knowledge import KnowledgeBase
from app.services.recommendation_engine import messages
from app.services.recommendation_engine.evidence import Claim, shared_scope

# The order in which a farmer sees them. BIOLOGICAL and CHEMICAL are off: nothing in the knowledge base clears them for farmers.
ENABLED = ("MONITORING", "FIELD_SANITATION", "WATER_MANAGEMENT", "CULTURAL_PRACTICE", "NUTRITION")


def build(kb: KnowledgeBase, entry: Dict[str, Any], claims: List[Claim]) -> Tuple[List[RecommendationItem], List[ClaimEvidence]]:
    """One item for each different text. The order depends only on the category and the knowledge base."""
    usable = [c for c in claims if c.problem is None and c.category in ENABLED]
    usable.sort(key=lambda c: ENABLED.index(c.category))  # stable, so the knowledge base order is kept inside a category
    groups: Dict[str, List[Claim]] = {}
    for c in usable:
        groups.setdefault(" ".join(c.text.casefold().split()), []).append(c)

    items = []
    for same in groups.values():
        first, scope = same[0], shared_scope(same)
        items.append(RecommendationItem(
            recommendation_type=first.category, title=messages.TITLES[first.category],
            description=messages.description(first.field, entry["display_name"]), action=first.text,
            reason=messages.REASONS[scope], evidence_claim_ids=[c.claim_id for c in same],
            source_ids=list(dict.fromkeys(s for c in same for s in c.source_ids)),
            geographic_applicability=scope, safety_notes=messages.SAFETY_NOTES))
    return items, [proof(kb, c) for c in usable]

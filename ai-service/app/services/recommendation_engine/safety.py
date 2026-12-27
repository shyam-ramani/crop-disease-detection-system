"""Last check before advice leaves the engine. It trusts nothing that the earlier steps decided.

The main rule needs no word list: advice must be, word for word, a usable claim of this approved entry. The word checks
are a second net for the case that a bad claim reaches the knowledge base.
"""

import re
from typing import Any, Dict, List, Set

from app.schemas.evidence import ClaimEvidence
from app.schemas.recommendation import RecommendationItem
from app.services.knowledge import KnowledgeBase
from app.services.recommendation_engine.builder import ENABLED
from app.services.recommendation_engine.eligibility import entry_blockers
from app.services.recommendation_engine.evidence import LOCAL_SCOPES, claims_for, shared_scope

_CHEMICAL = re.compile(
    r"\w+(conazole|strobin|cloprid|methoxam|thiuron|phos|pyrifos|methrin|bendazim|cozeb|oxystrobin)\b|"
    r"\b(\w*icides?|spray\w*|copper oxychloride|sulphate|sulphur|streptomycin|2,4-d|dicamba|thiram|captan|fipronil|carboxin|"
    r"neem|trichoderma|pseudomonas|bacillus|purpureocillium)\b", re.I)
_DOSE = re.compile(r"\d\s*(%|percent|g|gm|ml|kg|mg|l|cc|ppm|litres?|liters?|grams?|kilos?|sachets?|tablets?)\b|\d\s*%", re.I)
_SCHEDULE = re.compile(r"\b(\d+\s*(day|dose|application|time|round)s?|repeat\w*|twice|daily|again after)\b", re.I)
_PROMISE = re.compile(r"\b(cures?|cured|guarantee\w*|always works|completely|100\s*percent|eliminates?|eradicates?|certain to|proven)\b", re.I)


def product_names(kb: KnowledgeBase) -> Set[str]:
    """First word of every ingredient stored in the knowledge base, so a new product is covered without a code change."""
    return {part.split()[0].lower() for e in kb.entries.values() for o in e["management"]["chemical"]["options"]
            for part in o["product"].split(" + ")}


def text_problems(text: str, products: Set[str]) -> List[str]:
    found = [code for code, pattern in (("CHEMICAL_TEXT", _CHEMICAL), ("DOSE", _DOSE), ("SCHEDULE", _SCHEDULE), ("PROMISE", _PROMISE))
             if pattern.search(text)]
    if products & set(re.findall(r"[a-z][a-z0-9-]*", text.lower())):
        found.append("STORED_PRODUCT")
    return found


def problems(kb: KnowledgeBase, entry: Dict[str, Any], items: List[RecommendationItem], evidence: List[ClaimEvidence]) -> List[str]:
    """Every rule that the advice breaks. One problem is enough to withhold all of it."""
    found = [f"ENTRY_{b}" for b in entry_blockers(entry)]
    claims = {c.claim_id: c for c in claims_for(kb, entry)}
    products = product_names(kb)
    if len({i.action for i in items}) != len(items):
        found.append("REPEATED_ADVICE")
    if {e.claim_id for e in evidence} != {c for i in items for c in i.evidence_claim_ids}:
        found.append("EVIDENCE_DOES_NOT_MATCH")
    for item in items:
        used = [claims.get(c) for c in item.evidence_claim_ids]
        if not used or None in used:
            found.append("UNKNOWN_CLAIM")
            continue
        if any(c.problem or c.text.casefold().split() != item.action.casefold().split() for c in used):
            found.append("NOT_A_USABLE_CLAIM")
        if set(item.source_ids) != {s for c in used for s in c.source_ids} or not set(item.source_ids) <= set(kb.sources):
            found.append("SOURCES_DO_NOT_MATCH")
        if item.recommendation_type not in ENABLED or any(c.category != item.recommendation_type for c in used):
            found.append("CATEGORY_NOT_ALLOWED")
        if item.geographic_applicability not in LOCAL_SCOPES or shared_scope(used) != item.geographic_applicability:
            found.append("PLACE_NOT_ESTABLISHED")
        found += text_problems(item.action, products)
        # Our own fixed notes may say "do not use any product", so they are checked against the product list only.
        if "STORED_PRODUCT" in text_problems(" ".join([item.title, item.description, item.reason, *item.safety_notes]), products):
            found.append("STORED_PRODUCT")
    return sorted(set(found))

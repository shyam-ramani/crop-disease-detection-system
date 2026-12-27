"""Traces a knowledge base point to its sources: which claim, how strong, for which area, and what speaks against using it.

Shared by the recommendation engine and by environmental intelligence, so that neither needs the other.
"""

import hashlib
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from app.schemas.evidence import ClaimEvidence, SourceReference
from app.services.knowledge import KnowledgeBase

LOCAL_SCOPES = ("GUJARAT", "INDIA_INCLUDING_GUJARAT")
_SCOPES = {"gujarat": "GUJARAT", "india_including_gujarat": "INDIA_INCLUDING_GUJARAT",
           "india_not_gujarat_specific": "INDIA_GUJARAT_UNCLEAR", "worldwide": "INTERNATIONAL_ONLY", "other_country": "INTERNATIONAL_ONLY"}
KNOWN_IN_GUJARAT = ("field_record", "named_by_source")  # values of geographic_evidence.gujarat
SCOPE_ORDER = ("GUJARAT", "INDIA_INCLUDING_GUJARAT", "INDIA_GUJARAT_UNCLEAR", "INTERNATIONAL_ONLY")


@dataclass(frozen=True)
class Claim:
    claim_id: str
    entry_id: str
    field: str
    text: str
    source_ids: tuple
    strength: str
    scope: str
    problem: Optional[str]  # why it may not be used; None if it may


def claim_id(entry_id: str, field: str, text: str) -> str:
    return f"{entry_id}/{field}/{hashlib.sha256(text.encode('utf-8')).hexdigest()[:8]}"


def _strength(point: Dict[str, Any], full: List[Dict[str, Any]]) -> str:
    """Same answer as claim_strength() in ml/knowledge_base/validation/validate_kb.py."""
    if not point["sources"]:
        return "unverified"
    if point.get("review_reason") == "conflicting_sources":
        return "conflicting"
    if not full:
        return "insufficient"
    if any(b["source_id"] not in a.get("shares_content_with", []) for n, a in enumerate(full) for b in full[n + 1:]):
        return "strong"
    return "indirect" if all(s["evidence_region"] == "other_country" for s in full) else "supporting"


def trace(kb: KnowledgeBase, entry_id: str, field: str, point: Dict[str, Any]) -> Claim:
    known = [kb.sources[s] for s in dict.fromkeys(point["sources"]) if s in kb.sources]
    full = [s for s in known if s["read_level"] == "full_text"]
    # Only a source that we read in full, and that sells nothing, can say where a claim applies.
    trusted = [s for s in full if s["evidence_quality"] != "commercial_reference"]
    scope = min((_SCOPES[s["evidence_region"]] for s in trusted), key=SCOPE_ORDER.index, default="NOT_ESTABLISHED")
    if point["basis"] != "source" or not point["sources"]:
        problem = "NO_SOURCE"
    elif len(known) != len(set(point["sources"])):
        problem = "UNKNOWN_SOURCE"
    elif "review_note" in point:
        problem = "OPEN_QUESTION"
    elif not full:
        problem = "NOT_READ_IN_FULL"
    elif not trusted:
        problem = "COMMERCIAL_SOURCE_ONLY"
    elif scope not in LOCAL_SCOPES:
        problem = "GUJARAT_UNCLEAR"
    else:
        problem = None
    return Claim(claim_id(entry_id, field, point["text"]), entry_id, field, point["text"],
                 tuple(dict.fromkeys(point["sources"])), _strength(point, full), scope, problem)


def condition_claim(kb: KnowledgeBase, crop: str, entry_id: str, text: str) -> Optional[Claim]:
    """The favourable-conditions statement with exactly this text, or None if the entry of this crop no longer has it."""
    entry = kb.entries.get(entry_id)
    if entry is None or entry["crop"] != crop:
        return None
    point = next((p for p in entry["favourable_conditions"]["points"] if p["text"] == text), None)
    return trace(kb, entry_id, "favourable_conditions", point) if point else None


def proof(kb: KnowledgeBase, claim: Claim) -> ClaimEvidence:
    return ClaimEvidence(
        claim_id=claim.claim_id, knowledge_entry_id=claim.entry_id, strength=claim.strength, geographic_applicability=claim.scope,
        sources=[SourceReference(source_id=s, publisher=kb.sources[s]["organisation"], url=kb.sources[s]["url"])
                 for s in claim.source_ids])

"""How a response points to the evidence behind it. Shared by recommendations and environmental assessments."""

from typing import List, Literal

from pydantic import BaseModel

GeographicScope = Literal["GUJARAT", "INDIA_INCLUDING_GUJARAT", "INDIA_GUJARAT_UNCLEAR", "INTERNATIONAL_ONLY", "NOT_ESTABLISHED"]
ClaimStrength = Literal["strong", "supporting", "indirect", "conflicting", "insufficient", "unverified"]


class SourceReference(BaseModel):
    source_id: str
    publisher: str
    url: str


class ClaimEvidence(BaseModel):
    claim_id: str
    knowledge_entry_id: str
    strength: ClaimStrength
    geographic_applicability: GeographicScope
    sources: List[SourceReference]

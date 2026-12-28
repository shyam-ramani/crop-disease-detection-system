"""How good is the evidence behind a claim? Fixed rules only. No model and no web page can raise a grade."""

from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, FrozenSet, List
from urllib.parse import urlsplit

from app.schemas.advisory import Source
from app.services.agentic_advisory import safe_http
from app.services.claims import KNOWN_IN_GUJARAT, LOCAL_SCOPES, Claim
from app.services.knowledge import KnowledgeBase

_checks = ThreadPoolExecutor(max_workers=3, thread_name_prefix="advisory-link")
_CLASSES = {
    "national_research_institute": "A_OFFICIAL", "government_regulator": "A_OFFICIAL", "government_project_report": "A_OFFICIAL",
    "peer_reviewed_study": "B_PEER_REVIEWED", "peer_reviewed_review": "B_PEER_REVIEWED",
    "state_agricultural_university": "C_UNIVERSITY_OR_TECHNICAL", "international_research_institute": "C_UNIVERSITY_OR_TECHNICAL",
    "doctoral_thesis": "C_UNIVERSITY_OR_TECHNICAL", "intergovernmental_database": "C_UNIVERSITY_OR_TECHNICAL",
    "state_extension": "D_EXTENSION", "national_extension": "D_EXTENSION", "international_extension": "D_EXTENSION",
    "commercial_reference": "E_COMMERCIAL_OR_NEWS", "news_analysis": "E_COMMERCIAL_OR_NEWS"}


class _NoAnswer(Exception):
    pass


def source_class(source: Dict[str, Any]) -> str:
    """An unknown kind counts as unverified."""
    quality = source["evidence_quality"]
    return "E_COMMERCIAL_OR_NEWS" if quality.startswith("trade_press") else _CLASSES.get(quality, "F_UNVERIFIED")


def evidence_state(kb: KnowledgeBase, claim: Claim) -> str:
    """VERIFIED_OFFICIAL means that an official source says it. It does not mean that an expert approved it for a farmer."""
    if claim.strength == "conflicting":
        return "CONFLICTING"
    if claim.problem in ("NO_SOURCE", "UNKNOWN_SOURCE"):
        return "UNVERIFIED"
    if claim.problem == "OPEN_QUESTION":
        return "EXPERT_REVIEW_REQUIRED"
    if claim.problem in ("NOT_READ_IN_FULL", "COMMERCIAL_SOURCE_ONLY"):
        return "INSUFFICIENT"
    # A national source is not enough when no source shows the problem in Gujarat.
    seen = kb.entries[claim.claim_id.split("/")[0]]["geographic_evidence"]["gujarat"]
    if claim.scope not in LOCAL_SCOPES or seen not in KNOWN_IN_GUJARAT:
        return "PARTIALLY_SUPPORTED"
    read = [kb.sources[s] for s in claim.source_ids if kb.sources[s]["read_level"] == "full_text"]
    return "VERIFIED_OFFICIAL" if any(source_class(s) == "A_OFFICIAL" for s in read) else "SUPPORTED"


def citation(source: Dict[str, Any], link_now: str = "NOT_CHECKED") -> Source:
    """Every value is copied from the source register. A missing date stays empty."""
    return Source(source_id=source["source_id"], title=source["title"], organisation=source["organisation"], url=source["url"],
                  published=source["published"] or None, read_on=source["accessed"], source_class=source_class(source), crop=source["crop"],
                  region=source["geography"], limitations=source["limitations"], link_now=link_now)


def register_hosts(kb: KnowledgeBase) -> FrozenSet[str]:
    """Hosts of the sources that the team has read and registered. Nothing else can be opened."""
    return frozenset(filter(None, ((urlsplit(s["url"]).hostname or "").lower() for s in kb.sources.values())))


def link_status(url: str, hosts: FrozenSet[str], deadline: float) -> str:
    """Only whether the page still answers. An open page does not prove that it still says the same."""
    try:
        safe_http.get(url, hosts, deadline, cut=True)
        return "OPENS"
    except safe_http.FetchError as exc:
        return "NOT_FOUND" if exc.code == "NOT_FOUND" else "NOT_REACHED"


def check_links(kb: KnowledgeBase, source_ids: List[str], hosts: FrozenSet[str], cache: Any, deadline: float) -> Dict[str, str]:
    """A site that did not answer is asked again next time. Only a clear answer is remembered."""
    def ask(source_id: str) -> str:
        status = link_status(kb.sources[source_id]["url"], hosts, deadline)
        if status == "NOT_REACHED":
            raise _NoAnswer
        return status

    def status(source_id: str) -> str:
        try:
            return cache.get_or_make(source_id, lambda: ask(source_id))[0]
        except _NoAnswer:
            return "NOT_REACHED"

    # At the same time, so that one slow site does not use up the time of the others.
    return dict(zip(source_ids, _checks.map(status, source_ids)))

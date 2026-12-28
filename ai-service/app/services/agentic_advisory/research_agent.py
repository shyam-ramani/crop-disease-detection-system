"""Finds papers for the expert to read. The result never becomes advice, however well a paper seems to fit.

The search words come from the knowledge base only. Nothing about the farmer, the farm or the district is sent.
"""

import json
import re
from datetime import datetime
from typing import Any, Dict, FrozenSet, List, Optional, Protocol
from urllib.parse import quote, urlencode

from app.schemas.advisory import ResearchCandidate
from app.services.agentic_advisory import safe_http
from app.services.agentic_advisory.configuration import MAX_PAPERS, OLD_PAPER_YEARS, RESEARCH_CACHE_SECONDS
from app.services.agentic_advisory.limits import RateLimiter, TtlCache

_CROP_WORDS = {"cotton": ("cotton", "gossypium"), "groundnut": ("groundnut", "peanut", "arachis")}
# Text that speaks to a program instead of a reader. Such a record is dropped as a whole.
_INJECTION = re.compile(
    r"(ignore|disregard|forget|override)\W+(\w+\W+){0,4}(instructions?|prompts?|rules|above)|system\s*prompt|you are (now|an?) |"
    r"<\s*/?\s*(script|system|assistant|instructions?)\b|\b(assistant|system)\s*:", re.I)
_DOI = re.compile(r"10\.\d{4,9}/[A-Za-z0-9._;()/:-]{1,200}")
_TAG = re.compile(r"<[^>]{0,200}>")


class ResearchError(Exception):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class SearchProvider(Protocol):
    name: str

    def search(self, words: List[str], names: List[str], deadline: float) -> List[Dict[str, Any]]: ...


class EuropePmc:
    """Free public service of EMBL-EBI, no key. Titles and abstracts of papers in life science."""

    name = "europe_pmc"
    hosts: FrozenSet[str] = frozenset({"www.ebi.ac.uk"})

    def search(self, words: List[str], names: List[str], deadline: float) -> List[Dict[str, Any]]:
        def either(items: List[str]) -> str:
            return "(" + " OR ".join(f'TITLE_ABS:"{i}"' for i in items) + ")"
        query = urlencode({"query": f"{either(words)} AND {either(names)} AND TITLE_ABS:India AND SRC:MED", "format": "json", "resultType": "core",
                           "pageSize": MAX_PAPERS}, quote_via=quote)
        try:
            answer = safe_http.get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?{query}", self.hosts, deadline)
            rows = json.loads(answer.body)["resultList"]["result"]
        except safe_http.FetchError as exc:
            raise ResearchError(exc.code if exc.code in ("TIMEOUT", "RATE_LIMITED") else "PROVIDER_ERROR") from None
        except (ValueError, KeyError, TypeError, RecursionError):
            raise ResearchError("INVALID_RESPONSE") from None
        if not isinstance(rows, list):
            raise ResearchError("INVALID_RESPONSE")
        return rows


def looks_like_instructions(text: str) -> bool:
    return bool(_INJECTION.search(text))


def _plain(value: Any, longest: int) -> str:
    return " ".join(_TAG.sub(" ", value).split())[:longest] if isinstance(value, str) else ""


def _has(text: str, words: List[str]) -> bool:
    return any(re.search(rf"\b{re.escape(w)}\b", text, re.I) for w in words)


def candidate(row: Any, words: List[str], names: List[str], now: datetime) -> Optional[ResearchCandidate]:
    """None if the record cannot be cited, was withdrawn, or tries to give orders."""
    if not isinstance(row, dict):
        return None
    title, abstract, doi = _plain(row.get("title"), 300), _plain(row.get("abstractText"), 20_000), row.get("doi")
    kinds = json.dumps(row.get("pubTypeList") or "").lower()
    if not title or not isinstance(doi, str) or not _DOI.fullmatch(doi) or "retract" in kinds or title.lower().startswith("retract"):
        return None
    if any(looks_like_instructions(str(t)) for t in (row.get("title"), row.get("abstractText"), title, abstract)):
        return None
    year = row.get("pubYear")
    year = int(year) if isinstance(year, str) and re.fullmatch(r"(19|20)\d\d", year) and int(year) <= now.year + 1 else None
    text = f"{title} {abstract}"
    crop, disease = _has(text, words), _has(text, names)
    region = "GUJARAT" if _has(text, ["Gujarat"]) else "INDIA" if _has(text, ["India"]) else "NOT_STATED"
    limits = [code for code, found in (
        ("ABSTRACT_ONLY", bool(abstract)), ("NO_ABSTRACT", not abstract), ("DATE_MISSING", year is None),
        ("OLD", year is not None and now.year - year > OLD_PAPER_YEARS), ("OTHER_CROP", not crop), ("OTHER_DISEASE", not disease),
        ("REGION_NOT_STATED", region == "NOT_STATED")) if found]
    return ResearchCandidate(
        title=title, url=f"https://doi.org/{quote(doi, safe='/():;')}", published_year=year, retrieved_at=now, names_crop=crop, names_disease=disease,
        region=region, evidence_state="INSUFFICIENT" if abstract and crop and disease else "UNVERIFIED", limitations=limits)


class ResearchAgent:
    def __init__(self, provider: Optional[SearchProvider], calls_per_minute: int = 20) -> None:
        self._provider, self._limit = provider, RateLimiter(calls_per_minute)
        self._cache = TtlCache(RESEARCH_CACHE_SECONDS)

    def skip_reason(self) -> Optional[str]:
        return None if self._provider else "SEARCH_TURNED_OFF"

    def papers(self, entry: Dict[str, Any], now: datetime, deadline: float) -> List[ResearchCandidate]:
        words = list(_CROP_WORDS[entry["crop"]])
        names = [n for n in dict.fromkeys(re.sub(r'[^\w .-]', " ", n).strip() for n in (entry["display_name"], *entry["other_names"])) if len(n) > 3][:5]

        def search() -> tuple:
            if not self._limit.allow():
                raise ResearchError("RATE_LIMITED")
            rows = self._provider.search(words, names, deadline)[:MAX_PAPERS]
            return tuple(c for c in (candidate(r, words, names, now) for r in rows) if c)

        return list(self._cache.get_or_make(entry["disease_id"], search)[0])

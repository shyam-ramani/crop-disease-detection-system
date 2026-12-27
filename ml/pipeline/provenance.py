"""What we know about the origin and licence of a dataset. The program never turns 'unknown' into 'allowed'.

This is a record for people. It is not legal advice, and no status here means that commercial use is approved.
"""

import re

UNKNOWN = "LICENSE_STATUS_UNKNOWN"
CONFLICT = "LICENSE_CONFLICT"
RESTRICTED = "LICENSE_RESTRICTED"
NEEDS_REVIEW = "LICENSE_REQUIRES_REVIEW"
STATED = "LICENSE_STATED_NOT_REVIEWED"
PROJECT_MADE = "LICENSE_PROJECT_GENERATED"

# From the project's draft data policy. A lawyer has not confirmed this list.
OPEN = {"cc0-1.0", "cc-by-4.0"}
_EMPTY = {"", "unknown", "none", "not stated", "n/a"}


def normalise(licence) -> str:
    text = re.sub(r"[^a-z0-9.]+", "-", str(licence or "").lower()).strip("-")
    return "" if text.replace("-", " ") in _EMPTY else text


def licence_status(statements: list, synthetic) -> str:
    names = [normalise(s["licence"]) for s in statements]
    if not names or "" in names:
        return UNKNOWN
    if set(names) == {"project-generated"}:
        return PROJECT_MADE if synthetic is True else NEEDS_REVIEW
    if len(set(names)) > 1:
        return CONFLICT
    if names[0] in OPEN:
        return STATED
    words = set(names[0].split("-"))
    if words & {"nc", "nd", "noncommercial", "academic", "research"}:
        return RESTRICTED
    return NEEDS_REVIEW


def findings(record: dict) -> list:
    """Licence and origin problems as (severity, code, source, detail)."""
    out = []
    for s in record["sources"]:
        name, status = s["source_id"], s["licence_status"]
        if status not in (STATED, PROJECT_MADE):
            out.append(("review", status.lower(), name, f"licence statements: {[x['licence'] for x in s['licence_statements']]}"))
        elif status == STATED:
            out.append(("warning", status.lower(), name, "stated by the publisher; no legal review is recorded"))
        if s["synthetic"] == "unknown":
            out.append(("review", "synthetic_status_unknown", name, "say whether the pictures are artificial"))
        if s["synthetic"] is not True:
            if s["origin"]["url"] == "unknown" and s["origin"]["authors"] == "unknown":
                out.append(("review", "origin_unknown", name, "neither a page nor an author is recorded"))
            missing = [k for k, v in s["collection"].items() if v == "unknown"]
            if missing:
                out.append(("warning", "collection_facts_unknown", name, ", ".join(missing)))
    kinds = {s["synthetic"] for s in record["sources"]}
    if {True, False} <= kinds and not record["allow_synthetic_with_real"]:
        out.append(("error", "synthetic_mixed_with_real", "", "allow_synthetic_with_real is not set"))
    return out

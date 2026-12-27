"""Write the inventory, claim register and source register from the knowledge base files.

Run from the repository root: python ml/knowledge_base/validation/kb_report.py
"""

import csv
import io
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validate_kb as V  # noqa: E402

OUT = os.path.join(V.KB_DIR, "..", "..", "docs", "agricultural-intelligence", "phase-2-knowledge-base-completion")
GUJARAT = {"field_record": "Supported", "named_by_source": "Supported", "old_record": "Unclear", "wider_area_only": "Unclear", "none_found": "Not established"}


def claims_of(entry: dict) -> list:
    """(topic, point) for the cause, every information point and every look-alike. Hidden chemicals are not claims here."""
    cause = {"text": entry["causal_agent"]["name"], "sources": entry["causal_agent"]["sources"]}
    return ([("cause", cause)] + [(name, p) for name, _, ps in V.fields_of(entry) for p in ps]
            + [(f"lookalike {x['disease_id']}", x["how_to_tell"]) for x in entry["lookalikes"]])


def tables(kb: dict) -> dict:
    sources = {s["source_id"]: s for s in kb["register"]["sources"]}
    entries = {e["disease_id"]: e for e in kb["entries"].values()}
    order = [i for c in V.CROPS for i in kb["index"]["entries"][c]]
    inventory, register = [], []
    use = {i: Counter() for i in sources}
    for i in order:
        e = entries[i]
        ready, found = V.readiness(e, sources), claims_of(e)
        strength = Counter(V.claim_strength(p, sources) for _, p in found)
        inventory.append({
            "disease_id": i, "crop": e["crop"], "name": e["display_name"], "category": e["category"], "review_status": e["review_status"],
            "content_complete": "yes" if ready["content_complete"] else "no: " + ", ".join(ready["missing"]),
            "evidence": {"research_verified": "Verified", "source_supported": "Partial", "not_available": "Unverified"}[e["evidence_level"]],
            "expert_status": "Approved" if ready["expert_approved"] else "Pending",
            "sources": len(e["references"]), "claims": len(found), **{k: strength[k] for k in ("strong", "supporting", "indirect", "conflicting", "insufficient", "unverified")},
            "gujarat": GUJARAT[e["geographic_evidence"]["gujarat"]], "gujarat_evidence": e["geographic_evidence"]["gujarat"], "india_evidence": e["geographic_evidence"]["india"],
            "relevance": e["regional_guidance"]["relevance"], "confirmation": e["diagnosis"]["confirmation"], "labels": ";".join(e["diagnosis"]["labels"]),
            "gaps": "; ".join(g["topic"] for g in e["gaps"]), "display_blockers": ";".join(ready["display_blockers"])})
        for topic, p in found:
            level = V.claim_strength(p, sources)
            for s in p["sources"]:
                use[s][level] += 1
            register.append({"disease_id": i, "topic": topic, "claim": p["text"], "strength": level, "sources": ";".join(p["sources"]),
                             "where": " | ".join(e["evidence_locations"][s] for s in p["sources"]), "open_reason": p.get("review_reason", ""), "open_question": p.get("review_note", "")})
    source_rows = [{"source_id": i, "title": s["title"], "publisher": s["organisation"], "published": s["published"], "type": s["evidence_quality"], "url": s["url"],
                    "crop": s["crop"], "region": s["evidence_region"], "read": s["read_level"], "review_status": s["review_status"], "licence": s["licence"],
                    "link": s["link_check"], "entries": len(s["diseases"]) if s["used"] else 0, "claims": sum(use[i].values()), "conflicting_claims": use[i]["conflicting"],
                    "repeats": ";".join(s.get("shares_content_with", [])), "limitations": s["limitations"]} for i, s in sources.items()]
    return {"KNOWLEDGE_INVENTORY.csv": inventory, "CLAIM_REGISTER.csv": register, "SOURCE_REGISTER.csv": source_rows}


def as_csv(rows: list) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def main() -> int:
    kb = V.load()
    if V.validate(kb, V.approved_model_classes()):
        print("The knowledge base is not valid. Run validate_kb.py first.")
        return 1
    result = tables(kb)
    for name, rows in result.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="") as f:
            f.write(as_csv(rows))
        print(name, len(rows))
    print("claims", dict(Counter(r["strength"] for r in result["CLAIM_REGISTER.csv"])))
    for key in ("gujarat", "gujarat_evidence", "india_evidence", "evidence", "relevance", "confirmation", "review_status"):
        print(key, dict(Counter(r[key] for r in result["KNOWLEDGE_INVENTORY.csv"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())

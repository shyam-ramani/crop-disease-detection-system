"""One review record for each entry of the knowledge base: what the sources support, what is open, and what an expert has decided.

It reads the knowledge base and never changes it. An approval here does not make an entry visible to farmers.
"""

from collections import Counter

from ml.field_validation.expert_review.materials import RISK_RULES
from ml.field_validation.expert_review.records import APPROVED, PENDING, decide
from ml.knowledge_base.validation import kb_report, validate_kb as V

# These points come from the photo classes. An approval of the text does not settle them.
_CLASS_NOTES = {
    "label_disputed": "The photo class {0} may show another virus, and no source confirms rosette in India. Both doubts stay visible.",
    "broad_class": "The photo class {0} does not say which nutrient is short. No nutrient may be named from it, also not iron.",
    "combined_class": "The photo class {0} does not separate early from late leaf spot. It is not split without evidence.",
}
_IDENTITY = "The photo label is not defined by its dataset, and the cause is not established. This doubt stays visible."


def _strengths(points: list, sources: dict) -> str:
    found = Counter(V.claim_strength(p, sources) for p in points)
    return ", ".join(f"{found[k]} {k}" for k in ("strong", "supporting", "indirect", "conflicting", "insufficient", "unverified") if found[k]) or "no statement"


def stays_open(entry: dict, class_map: dict) -> list:
    notes = [_CLASS_NOTES[m["status"]].format(c) for c, m in class_map[entry["crop"]].items() if entry["disease_id"] in m["disease_ids"] and m["status"] in _CLASS_NOTES]
    return notes + ([_IDENTITY] if entry["causal_agent"]["verification_status"] != "verified" and "Cause not established" in {
        m["note"] for m in class_map[entry["crop"]].values() if entry["disease_id"] in m["disease_ids"]} else [])


def content_problems(entry: dict, sources: dict) -> list:
    """What an expert has to settle before an approval of this entry could mean anything."""
    found, geo = {V.claim_strength(p, sources) for _, p in kb_report.claims_of(entry)}, entry["geographic_evidence"]["gujarat"]
    checks = (("MISSING_SOURCE", "unverified" in found), ("UNSUPPORTED_CLAIM", "insufficient" in found), ("UNRESOLVED_CONFLICT", "conflicting" in found),
              ("MISSING_CONTENT", bool(V.missing_topics(entry))),
              ("GEOGRAPHIC_OVERCLAIM", geo in ("none_found", "old_record") and entry["regional_guidance"]["relevance"] in ("high", "medium", "low")),
              ("NO_EVIDENCE_FROM_GUJARAT", geo not in V.IN_GUJARAT))
    return [code for code, there in checks if there]


def decision(entry: dict, states: dict, policy) -> dict:
    """The decision of the reviewers. An approval for Gujarat stays open while the knowledge base holds no evidence from there."""
    found = decide(("kb_entry", entry["disease_id"]), states, policy)
    if found["state"] == APPROVED and entry["geographic_evidence"]["gujarat"] not in V.IN_GUJARAT:
        found.update(state=PENDING, blocked_by=["GEOGRAPHIC_OVERCLAIM"], districts=[], valid_until="", reviewed_on="")
    return found


def records(kb: dict, states: dict, policy) -> list:
    sources, class_map, out = {s["source_id"]: s for s in kb["register"]["sources"]}, kb["index"]["model_class_map"], []
    entries = {e["disease_id"]: e for e in kb["entries"].values()}
    for i in (i for crop in V.CROPS for i in kb["index"]["entries"][crop]):
        e, rule = entries[i], RISK_RULES.RULES.get(i)
        claims, geo, d = kb_report.claims_of(e), e["geographic_evidence"], decision(e, states, policy)
        symptoms = [p for t, p in claims if t.startswith("symptoms.") or t in ("early_symptoms", "advanced_symptoms")]
        conflicts = Counter(t for t, p in claims if p.get("review_reason") == "conflicting_sources")
        out.append({
            "entry_id": i, "crop": e["crop"], "condition": e["display_name"], "kb_version": kb["index"]["kb_version"],
            "symptoms_support": _strengths(symptoms, sources), "symptoms_correct": "expert decides",
            "cause": e["causal_agent"]["name"], "cause_support": f"{e['causal_agent']['verification_status']}; {_strengths([p for t, p in claims if t == 'cause'], sources)}",
            "geographic_applicability": " / ".join(p["text"] for p in e["regional_guidance"]["points"]),
            "gujarat_relevance": e["regional_guidance"]["relevance"], "gujarat_evidence": geo["gujarat"], "india_relevance": geo["india"],
            "environmental_evidence": f"{rule.rule_id}: comparison only, {len(rule.open_conditions)} open conditions" if rule else ": ".join(RISK_RULES.NO_RULE[i]),
            "contradictions": "; ".join(f"{t} ({n})" for t, n in conflicts.items()) or "none recorded",
            "missing_content": ", ".join(V.missing_topics(e)) or "none", "open_points": " ".join(stays_open(e, class_map)) or "none",
            "content_problems": ";".join(content_problems(e, sources)) or "none",
            "expert_review_status": d["state"], "blocked_by": ";".join(d["blocked_by"]), "approval_scope": ";".join(d["districts"]) or "none",
            "review_date": d["reviewed_on"] or "none", "review_again": d["valid_until"] or "first review needed"})
    return out


def markdown(rows: list, crop: str) -> str:
    """The short table of the document. The full records are in the CSV file."""
    plain = lambda text: text.replace("_", " ")  # noqa: E731
    weather = lambda text: "compared, not complete" if text.startswith("RISK-") else plain(text.partition(":")[0]).lower()  # noqa: E731
    lines = ["| Entry | Symptoms | Cause | Gujarat evidence; relevance | India | Weather | Contradictions | Missing | Expert review |", "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    lines += [f"| {r['condition']}<br>`{r['entry_id']}` | {r['symptoms_support']} | {plain(r['cause_support'].partition(';')[0])} | {plain(r['gujarat_evidence'])}; {plain(r['gujarat_relevance'])} | "
              f"{plain(r['india_relevance'])} | {weather(r['environmental_evidence'])} | {plain(r['contradictions'])} | {plain(r['missing_content'])} | `{r['expert_review_status']}` |"
              for r in rows if r["crop"] == crop]
    return "\n".join(lines)

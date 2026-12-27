"""Validate the disease knowledge base. Uses only the Python standard library.

Run from the repository root: python ml/knowledge_base/validation/validate_kb.py

A valid entry is only well formed. readiness() answers the other questions separately: is it complete, is the evidence strong,
is it known in Gujarat, has an expert approved it, and may a farmer see it.
"""

import csv
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import date

KB_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REGISTRY = os.path.join(KB_DIR, "..", "..", "ai-service", "model_registry.json")
TRACKER = os.path.join(KB_DIR, "..", "..", "docs", "agricultural-intelligence", "expert-validation", "KB_ENTRY_REVIEW_TRACKER.csv")
CROPS = ("cotton", "groundnut")
FIELDS = ("early_symptoms", "advanced_symptoms", "disease_development", "spread_mechanisms",
          "favourable_conditions", "growth_stage_relevance", "prevention")
EMPTY = ("not_available", "not_applicable")
VERIFY_FIRST = "EXPERT_VERIFICATION_REQUIRED"
LABEL_SOURCES = {"SRC_CIBRC", "SRC_CIBBIO"}  # official Indian label lists
# Doses go out of date and are unsafe without the current label, so none are stored.
DOSE = re.compile(r"\d\s*(g|gm|ml|kg|mg|l|cc|ppm|litres?|grams?)\b\s*(/|per\b|a\.?i|of\b)|\d\s*ppm\b", re.I)
STRENGTH = re.compile(r"\d+(\.\d+)? g/l(?= \+| [A-Z]{2}$)")  # part of a product name, e.g. "133 g/l SE"
# Pesticide names belong only under management.chemical, where they stay hidden from farmers.
PESTICIDE = re.compile(r"\b(\w+(conazole|strobin|cloprid|methoxam|thiuron|phos|fipronil|pyrifos|cypermethrin)|carbendazim|mancozeb|metiram|"
                       r"propineb|captan|captafol|thiram|carboxin|chlorothalonil|streptomycin|sulphur|copper oxychloride|fipronil|"
                       r"flonicamid|dinotefuran|spinetoram|carbofuran|fenamiphos|aldicarb|oxamyl|flusilazole|kresoxim|fluxapyroxad|metalaxyl|"
                       r"thiophanate|hexaconazole|validamycin|kasugamycin|tetracycline|dimethoate|acephate|acetamiprid|profenofos|quinalphos|"
                       r"monocrotophos|chlorantraniliprole|diafenthiuron|bordeaux|zineb|ziram)\b", re.I)
SCHEDULE = re.compile(r"\b\d+\s*days?\b", re.I)  # a spray timetable is a treatment instruction
LOCAL_REGIONS = ("gujarat", "india_including_gujarat")
IN_GUJARAT = ("field_record", "named_by_source")
LABEL_MAX_AGE_DAYS = 365  # a product may be shown only if its official label was checked within a year of this release
# Advice depends on the place, so advice that rests only on foreign sources must say so.
PLACE_BOUND = ("favourable_conditions", "growth_stage_relevance", "prevention", "management.cultural", "management.biological", "management.organic")
SAYS_WHERE = re.compile(r"United States|Africa|Kenya|Texas|Florida|Bangladesh")
_TYPES = {"object": dict, "array": list, "string": str, "null": type(None), "boolean": bool}


def check_schema(value, schema: dict, root: dict, path: str = "$") -> list:
    """Check the JSON Schema keywords that our schema files use."""
    unknown = set(schema) - {"$schema", "$defs", "$ref", "title", "type", "enum", "const", "pattern", "minLength",
                             "required", "properties", "additionalProperties", "items", "minItems", "uniqueItems"}
    if unknown:
        raise ValueError(f"schema keyword not supported by this validator: {sorted(unknown)}")
    if "$ref" in schema:
        schema = root["$defs"][schema["$ref"].rsplit("/", 1)[1]]
    if "type" in schema:
        types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(isinstance(value, _TYPES[t]) for t in types):
            return [f"{path}: expected {' or '.join(types)}"]
    errors = []
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: {value!r} is not an allowed value")
    if "const" in schema and value != schema["const"]:
        errors.append(f"{path}: must be {schema['const']!r}")
    if isinstance(value, str):
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errors.append(f"{path}: {value!r} has the wrong format")
        if len(value.strip()) < schema.get("minLength", 0):
            errors.append(f"{path}: text is too short")
    elif isinstance(value, dict):
        props = schema.get("properties", {})
        errors += [f"{path}: missing '{k}'" for k in schema.get("required", []) if k not in value]
        if schema.get("additionalProperties") is False:
            errors += [f"{path}: unknown field '{k}'" for k in value if k not in props]
        for k in value.keys() & props.keys():
            errors += check_schema(value[k], props[k], root, f"{path}.{k}")
    elif isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errors.append(f"{path}: needs at least {schema['minItems']} item(s)")
        if schema.get("uniqueItems") and len({json.dumps(v, sort_keys=True) for v in value}) != len(value):
            errors.append(f"{path}: repeated items")
        for i, v in enumerate(value):
            errors += check_schema(v, schema.get("items", {}), root, f"{path}[{i}]")
    return errors


def fields_of(entry: dict) -> list:
    """Every (name, status, points) block in one entry."""
    blocks = [(f"symptoms.{k}", v) for k, v in entry["symptoms"].items()]
    blocks += [(k, entry[k]) for k in FIELDS]
    blocks += [(f"management.{k}", entry["management"][k]) for k in ("cultural", "biological", "organic")]
    region = entry["regional_guidance"]
    return [(n, b["status"], b["points"]) for n, b in blocks] + [
        ("regional_guidance", region["verification_status"], region["points"])]


def core_topics(entry: dict) -> dict:
    """The points behind each topic a complete entry must cover."""
    m, points = entry["management"], lambda *fields: [p for f in fields for p in f["points"]]
    return {"symptoms": points(*entry["symptoms"].values()), "early_signs": points(entry["early_symptoms"]),
            "development_or_spread": points(entry["disease_development"], entry["spread_mechanisms"]),
            "conditions": points(entry["favourable_conditions"]), "crop_stage": points(entry["growth_stage_relevance"]),
            "prevention": points(entry["prevention"]), "management": points(m["cultural"], m["biological"], m["organic"])}


def missing_topics(entry: dict) -> list:
    cause = ["cause"] if entry["causal_agent"]["verification_status"] == "not_available" else []
    return cause + [t for t, points in core_topics(entry).items() if not points]


def expected_levels(entry: dict) -> tuple:
    """(evidence_level, review_status) that the content supports. Expert approval is never inferred from research."""
    cause = entry["causal_agent"]["verification_status"]
    disputed = entry["image_classification"]["status"] == "existing_label_disputed"
    signs = (entry["early_symptoms"]["status"], entry["advanced_symptoms"]["status"])
    verified = cause == "verified" and "verified" in signs and not disputed
    level = "not_available" if cause == "not_available" else "research_verified" if verified else "source_supported"
    if entry["expert_review"]["status"] == "approved":
        return level, "EXPERT_APPROVED"
    if disputed:
        return level, "EXPERT_REVIEW_REQUIRED"
    if missing_topics(entry):
        return level, "INCOMPLETE"
    return level, "RESEARCH_VERIFIED" if verified else "EXPERT_REVIEW_REQUIRED"


def independent(ids: list, sources: dict) -> bool:
    """True if two of these sources were read in full and do not repeat each other."""
    full = [i for i in dict.fromkeys(ids) if i in sources and sources[i]["used"] and sources[i]["read_level"] == "full_text"]
    return any(b not in sources[a].get("shares_content_with", []) for n, a in enumerate(full) for b in full[n + 1:])


def _texts(value, skip=()):
    """Every piece of text inside a value."""
    if isinstance(value, dict):
        for k, v in value.items():
            if k not in skip:
                yield from _texts(v, skip)
    elif isinstance(value, list):
        for v in value:
            yield from _texts(v, skip)
    elif isinstance(value, str):
        yield value


def expected_labels(entry: dict) -> list:
    """What a reader must be told about a photo result, worked out from the entry."""
    topics = {g["topic"] for g in entry["gaps"]}
    lab = entry["diagnosis"]["confirmation"] == "laboratory_required"
    return (["POSSIBLE_SYMPTOM_MATCH"] + ["DIFFERENTIAL_DIAGNOSIS_REQUIRED"] * bool(entry["lookalikes"])
            + ["LABORATORY_CONFIRMATION_REQUIRED" if lab else "EXPERT_CONFIRMATION_RECOMMENDED"]
            + ["GEOGRAPHIC_APPLICABILITY_UNCERTAIN"] * (entry["geographic_evidence"]["gujarat"] not in IN_GUJARAT)
            + ["LABEL_IDENTITY_UNCONFIRMED"] * ("label_identity" in topics))


def _place_errors(entry: dict, sources: dict) -> list:
    """The claimed place must match where the sources come from. A gap in our reading is never written as absence."""
    geo, relevance, errors = entry["geographic_evidence"], entry["regional_guidance"]["relevance"], []
    cited = {s for p in entry["regional_guidance"]["points"] for s in p["sources"]}
    errors += [f"geographic_evidence: {s} is not cited in regional_guidance" for s in geo["sources"] if s not in cited]
    regions = {sources[s]["evidence_region"] for s in geo["sources"] if s in sources}
    if geo["gujarat"] != "none_found" and not regions & set(LOCAL_REGIONS):
        errors.append("geographic_evidence: no source covers Gujarat")
    if (geo["gujarat"] == "none_found") != (relevance in ("unverified", "not_reported")) and geo["gujarat"] != "old_record":
        errors.append("regional_guidance: relevance does not match geographic_evidence")
    if geo["gujarat"] == "old_record" and relevance != "unverified":
        errors.append("regional_guidance: an old record does not show relevance today")
    if geo["india"] != "documented" and geo["gujarat"] != "none_found":
        errors.append("geographic_evidence: a Gujarat record means India is documented")
    if geo["india"] == "documented" and not regions:
        errors.append("geographic_evidence: 'documented' needs a source")
    if geo["prevalence"] == "some_local_figures" and geo["gujarat"] != "field_record":
        errors.append("geographic_evidence: local figures need a field record")
    if geo["gujarat"] not in IN_GUJARAT and "gujarat_distribution" not in {g["topic"] for g in entry["gaps"]}:
        errors.append("gujarat_distribution: must be listed in gaps")
    return errors


def _label_is_current(option: dict, released: str) -> bool:
    checked = option.get("label_checked_on")
    return bool(checked) and 0 <= (date.fromisoformat(released) - date.fromisoformat(checked)).days <= LABEL_MAX_AGE_DAYS


def _status_errors(name: str, status: str, points: list, sources: dict) -> list:
    if status in EMPTY:
        return [f"{name}: status is {status} but it has content"] if points else []
    if not points:
        return [f"{name}: status is {status} but it is empty"]
    if status == "verified" and not all(independent(p["sources"], sources) for p in points):
        return [f"{name}: 'verified' needs two fully read sources that are independent, for every point"]
    if status == "partially_verified" and not any(p["sources"] for p in points):
        return [f"{name}: 'partially_verified' needs at least one source"]
    return []


def check_entry(entry: dict, sources: dict, all_ids: set, model_classes: dict, released: str) -> list:
    """Rules a schema cannot express. The entry must already match the schema."""
    errors = []
    blocks = fields_of(entry)
    points = [p for _, _, ps in blocks for p in ps] + [x["how_to_tell"] for x in entry["lookalikes"]] + entry["diagnosis"]["extra_checks"]
    for name, status, ps in blocks:
        errors += _status_errors(name, status, ps, sources)
    for p in points:
        if (p["basis"] == "source") != bool(p["sources"]):
            errors.append(f"'{p['text']}': a source point needs sources and project guidance must have none")
        if ("review_note" in p) != ("review_reason" in p):
            errors.append(f"'{p['text']}': a review note needs a review_reason, and the other way round")
    for name, _, ps in blocks:
        errors += [f"'{p['text']}': rests only on foreign sources, so it must say so" for p in ps
                   if name in PLACE_BOUND and p["sources"] and not p.get("review_note") and not SAYS_WHERE.search(p["text"])
                   and all(s in sources and sources[s]["evidence_region"] == "other_country" for s in p["sources"])]
    errors += _place_errors(entry, sources)
    if entry["diagnosis"]["labels"] != expected_labels(entry):
        errors.append(f"diagnosis: labels must be {expected_labels(entry)}")
    if not entry["disease_id"].startswith(entry["crop"].upper() + "_"):
        errors.append("disease_id does not match crop")

    agent = entry["causal_agent"]
    if agent["verification_status"] == "verified" and not independent(agent["sources"], sources):
        errors.append("causal_agent: 'verified' needs two fully read sources that are independent")

    chem = entry["management"]["chemical"]
    if chem["options"] and entry["image_classification"]["status"] == "existing_label_disputed":
        errors.append("chemical: not allowed while the model label is disputed")
    if bool(chem["options"]) != (chem["status"] == "pending_expert_review"):
        errors.append("chemical: options and status disagree")
    for o in chem["options"]:
        if not o["sources"] and o["registration_status"] != "not_checked":
            errors.append(f"chemical '{o['product']}': no source")
        if o["registration_status"] == "registered_crop_and_disease" and not LABEL_SOURCES & set(o["sources"]):
            errors.append(f"chemical '{o['product']}': registration needs an official label list")
        if o["show_to_farmer"] and (entry["expert_review"]["status"] != "approved"
                                    or o["registration_status"] != "registered_crop_and_disease"):
            errors.append(f"chemical '{o['product']}': must stay hidden from farmers")
        if o["show_to_farmer"] and not _label_is_current(o, released):
            errors.append(f"chemical '{o['product']}': its current label has not been checked")
    texts = [p["text"] for p in points] + [t for o in chem["options"] for t in (STRENGTH.sub("", o["product"]), o["use"], o.get("note", ""))]
    # The API returns every other field too, such as notes and gaps, so they are checked as well.
    served = [s for s in _texts(entry, skip=("chemical", "references", "sources"))]
    errors += [f"dose found in '{t}'" for t in dict.fromkeys(texts + served) if DOSE.search(t)]
    errors += [f"pesticide named outside management.chemical: '{t}'" for t in served if PESTICIDE.search(t)]
    errors += [f"treatment timetable in '{p['text']}'" for name, _, ps in blocks if name.startswith("management.")
               for p in ps if SCHEDULE.search(p["text"])]

    topics = {g["topic"] for g in entry["gaps"]}
    unsourced = [t for t, ps in core_topics(entry).items() if not any(p["sources"] for p in ps)]
    errors += [f"{t}: no source supports it, so it must be listed in gaps" for t in missing_topics(entry) + unsourced if t not in topics]
    if not entry["lookalikes"] and "differential_diagnosis" not in topics:
        errors.append("differential_diagnosis: without look-alikes it must be listed in gaps")
    if entry["image_classification"]["status"] == "existing_label_disputed" and "label_identity" not in topics:
        errors.append("label_identity: a disputed label must be listed in gaps")
    level, review_status = expected_levels(entry)
    if entry["evidence_level"] != level:
        errors.append(f"evidence_level must be {level}")
    if entry["review_status"] not in (review_status, "DRAFT", "REJECTED"):
        errors.append(f"review_status must be {review_status}")

    errors += [f"source {s} is about {sources[s]['crop']}, not {entry['crop']}" for s in entry["references"]
               if s in sources and sources[s]["crop"] not in (entry["crop"], "both")]
    cited = {s for p in points for s in p["sources"]} | set(agent["sources"]) | {s for o in chem["options"] for s in o["sources"]}
    refs = set(entry["references"])
    errors += [f"unknown source {s}" for s in sorted((cited | refs) - sources.keys())]
    errors += [f"rejected source {s} is used" for s in sorted((cited | refs) & {i for i, s in sources.items() if not s["used"]})]
    errors += [f"{s} is cited but not in references" for s in sorted(cited - refs)]
    errors += [f"{s} is in references but never cited" for s in sorted(refs - cited)]
    if set(entry["evidence_locations"]) != refs or not all(isinstance(v, str) and len(v) >= 5 for v in entry["evidence_locations"].values()):
        errors.append("evidence_locations must say where to look in each reference")
    for x in entry["lookalikes"]:
        if x["disease_id"] not in all_ids or x["disease_id"] == entry["disease_id"]:
            errors.append(f"look-alike {x['disease_id']} is not another entry")

    image, known = entry["image_classification"], model_classes[entry["crop"]]
    if (image["status"] in ("supported_by_existing_model", "existing_label_disputed")) != (image["model_class"] is not None):
        errors.append("image_classification: status and model_class disagree")
    if image["model_class"] is not None and image["model_class"] not in known:
        errors.append(f"image_classification: {image['model_class']} is not a class of the {entry['crop']} model")
    review = entry["expert_review"]
    if (review["status"] == "pending") != (review["reviewer"] is None) or bool(review["reviewer"]) != bool(review["reviewed_on"]):
        errors.append("expert_review: a decision needs a named reviewer and a date")
    return errors


def check_source(s: dict) -> list:
    """The review status must agree with how the source was read and whether it is used."""
    status, errors = s["review_status"], []
    if (status == "rejected") == s["used"]:
        errors.append(f"source {s['source_id']}: only a rejected source may be unused")
    if status == "verified" and s["read_level"] != "full_text":
        errors.append(f"source {s['source_id']}: 'verified' needs the full text")
    if s["commercial_reuse"] == "allowed_with_credit" and not re.fullmatch(r"CC BY \d\.\d", s["licence"]):
        errors.append(f"source {s['source_id']}: licence does not allow commercial reuse")
    return errors


def _duplicate_errors(entries: dict, sources: list) -> list:
    """The same disease or source stored twice, and names that point to two diseases of one crop."""
    errors, owners, look = [], defaultdict(set), {e["disease_id"]: {x["disease_id"] for x in e["lookalikes"]} for e in entries.values()}
    for e in entries.values():
        for kind, value in (("name", e["display_name"]), ("scientific name", e["scientific_name"])):
            if value:
                owners[(kind, e["crop"], value.lower())].add(e["disease_id"])
        for value in [e["display_name"], *e["other_names"]]:
            owners[("common name", e["crop"], value.lower())].add(e["disease_id"])
    for (kind, crop, value), ids in sorted(owners.items()):
        if len(ids) > 1 and (kind != "common name" or any(b not in look[a] for a in ids for b in ids - {a})):
            errors.append(f"{kind} '{value}' belongs to more than one {crop} entry: {sorted(ids)}")
    for field in ("url", "title"):
        seen = Counter(s[field].lower().rstrip("/") for s in sources)
        errors += [f"two sources have the same {field}: {v}" for v, n in seen.items() if n > 1]
    return errors


def check_approvals(entries: dict, tracker: list) -> list:
    """An approval in an entry counts only if the review tracker holds the signed record behind it."""
    rows, errors = {r["disease_id"]: r for r in tracker}, []
    for e in (e for e in entries.values() if e["expert_review"]["status"] == "approved"):
        r = rows.get(e["disease_id"], {})
        if not (r.get("expert_review_status") == "approved" and all(r.get(k) for k in ("signed_record_id", "kb_version", "area_covered"))
                and r.get("reviewer_id") == e["expert_review"]["reviewer"] and r.get("decided_on") == e["expert_review"]["reviewed_on"]):
            errors.append(f"{e['disease_id']}: marked approved, but the review tracker has no matching signed record")
    return errors


def claim_strength(point: dict, sources: dict) -> str:
    """How well one claim is supported. Agreement between sources is not expert approval."""
    if not point["sources"]:
        return "unverified"
    if point.get("review_reason") == "conflicting_sources":
        return "conflicting"
    used = [sources[s] for s in point["sources"]]
    if all(s["read_level"] != "full_text" for s in used):
        return "insufficient"
    if independent(point["sources"], sources):
        return "strong"
    return "indirect" if all(s["evidence_region"] == "other_country" for s in used) else "supporting"


def display_blockers(entry: dict) -> list:
    """Why a farmer may not see this entry yet. An empty list means it may be shown."""
    checks = (("NO_EXPERT_APPROVAL", entry["expert_review"]["status"] != "approved" or not entry["expert_review"]["reviewer"]
               or entry["review_status"] != "EXPERT_APPROVED"),
              ("LABEL_IDENTITY_UNCONFIRMED", "LABEL_IDENTITY_UNCONFIRMED" in entry["diagnosis"]["labels"]))
    return [code for code, blocked in checks if blocked]


def readiness(entry: dict, sources: dict) -> dict:
    """Separate answers. None of them follows from another, and none follows from the entry being valid."""
    claims = [claim_strength(p, sources) for _, _, ps in fields_of(entry) for p in ps]
    return {"content_complete": not missing_topics(entry), "missing": missing_topics(entry),
            "evidence_complete": entry["evidence_level"] == "research_verified" and not {"unverified", "insufficient", "conflicting"} & set(claims),
            "known_in_gujarat": entry["geographic_evidence"]["gujarat"] in IN_GUJARAT,
            "expert_approved": entry["expert_review"]["status"] == "approved", "display_blockers": display_blockers(entry)}


def read_tracker(path: str = TRACKER) -> list:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _read(*parts: str):
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return json.load(f)


def load(kb_dir: str = KB_DIR) -> dict:
    entries = {}
    for crop in CROPS:
        for name in sorted(os.listdir(os.path.join(kb_dir, crop))):
            if name.endswith(".json"):
                entries[f"{crop}/{name}"] = _read(kb_dir, crop, name)
    return {"index": _read(kb_dir, "index.json"), "register": _read(kb_dir, "sources", "sources.json"), "entries": entries}


def validate(kb: dict, model_classes: dict) -> list:
    """Return every problem found, as text. An empty list means the knowledge base is valid."""
    disease_schema, source_schema = _read(KB_DIR, "schema", "disease.schema.json"), _read(KB_DIR, "schema", "sources.schema.json")
    index, register, entries = kb["index"], kb["register"], kb["entries"]
    errors = [f"sources.json {e}" for e in check_schema(register, source_schema, source_schema)]
    for name, entry in entries.items():
        errors += [f"{name} {e}" for e in check_schema(entry, disease_schema, disease_schema)]
    if errors:
        return errors  # the rules below assume the structure is right

    source_list = register["sources"]
    sources = {s["source_id"]: s for s in source_list}
    errors += [f"source {i} is listed twice" for i, n in Counter(s["source_id"] for s in source_list).items() if n > 1]
    errors += [e for s in source_list for e in check_source(s)]
    errors += [f"source {i}: shares_content_with must name another source, and both must list each other" for i, s in sources.items()
               for o in s.get("shares_content_with", []) if o == i or i not in sources.get(o, {}).get("shares_content_with", [])]
    ids = Counter(e["disease_id"] for e in entries.values())
    errors += [f"{i} is used by {n} files" for i, n in ids.items() if n > 1]
    for name, entry in entries.items():
        if name != f"{entry['crop']}/{entry['disease_id'].lower()}.json":
            errors.append(f"{name}: file name does not match its crop and disease_id")
        errors += [f"{name}: {e}" for e in check_entry(entry, sources, set(ids), model_classes, index["released"])]
    errors += _duplicate_errors(entries, source_list)
    by_id = {e["disease_id"]: e for e in entries.values()}
    for i, e in by_id.items():
        for x in e["lookalikes"]:
            other = by_id.get(x["disease_id"])
            if other and other["crop"] != e["crop"]:
                errors.append(f"{i}: look-alike {x['disease_id']} is on another crop")
            elif other and i not in {y["disease_id"] for y in other["lookalikes"]}:
                errors.append(f"{x['disease_id']}: {i} lists it as a look-alike, so it must list {i} too")
    for i, s in sources.items():
        if s["used"] and s["diseases"] != sorted(d for d, e in by_id.items() if i in e["references"]):
            errors.append(f"source {i}: diseases must list exactly the entries that cite it")
    cited = {s for e in entries.values() for s in e["references"]}
    errors += [f"source {i} is marked used but nothing cites it" for i, s in sources.items() if s["used"] and i not in cited]

    if index["kb_version"] != register["kb_version"]:
        errors.append("index.json and sources.json have different versions")
    if index["expert_review_status"] != "pending" and any(e["expert_review"]["status"] != "approved" for e in entries.values()):
        errors.append("index.json claims expert review that the entries do not have")
    for crop in CROPS:
        listed = index["entries"][crop]
        on_disk = {e["disease_id"] for e in entries.values() if e["crop"] == crop}
        if set(listed) != on_disk or len(listed) != len(on_disk):
            errors.append(f"index.json: {crop} list does not match the files")
        mapping = index["model_class_map"][crop]
        if set(mapping) != set(model_classes[crop]):
            errors.append(f"index.json: {crop} class map does not match the approved model")
        for cls, m in mapping.items():
            errors += [f"index.json: {cls} maps to unknown entry {i}" for i in m["disease_ids"] if i not in on_disk]
            if (m["status"] == "healthy_class") != (not m["disease_ids"]):
                errors.append(f"index.json: {cls} has the wrong status")
            if (m["status"] == "label_disputed") != (m.get("diagnosis_status") == VERIFY_FIRST):
                errors.append(f"index.json: a disputed class must be marked {VERIFY_FIRST}, and only that class")
        for e in entries.values():
            cls = e["image_classification"]["model_class"]
            if e["crop"] == crop and cls and e["disease_id"] not in mapping.get(cls, {"disease_ids": []})["disease_ids"]:
                errors.append(f"{e['disease_id']}: index.json does not map {cls} to it")
    return errors


def approved_model_classes(path: str = REGISTRY) -> dict:
    return {crop: m["class_names"] for crop, m in _read(path)["models"].items()}


def main() -> int:
    kb = load()
    errors = validate(kb, approved_model_classes()) + check_approvals(kb["entries"], read_tracker())
    for e in errors:
        print("ERROR", e)
    entries = kb["entries"]
    print(f"{len(entries)} entries, {len(kb['register']['sources'])} sources, {len(errors)} errors")
    if not errors:
        sources = {s["source_id"]: s for s in kb["register"]["sources"]}
        r = [readiness(e, sources) for e in entries.values()]
        print(f"content complete {sum(x['content_complete'] for x in r)}, evidence complete {sum(x['evidence_complete'] for x in r)}, "
              f"known in Gujarat {sum(x['known_in_gujarat'] for x in r)}, expert approved {sum(x['expert_approved'] for x in r)}, "
              f"may be shown to farmers {sum(not x['display_blockers'] for x in r)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

"""What can be reviewed, with the checksum of its present content. A review counts only for exactly the content the reviewer saw."""

import ast
from dataclasses import asdict

from ml.field_validation.common import items, service_module
from ml.knowledge_base.validation import validate_kb as V
from ml.pipeline.common import ROOT, sha256_data, sha256_file

RISK_RULES = service_module("disease_risk/rule_registry.py")
_DESCRIPTIONS = ROOT / "ai-service" / "app" / "services" / "environmental_intelligence" / "rules.py"
_REVIEW_STATE = {"expert_review", "review_status", "last_reviewed"}  # these change when a review is recorded, not when the content changes


def kb_entries(kb: dict) -> dict:
    return {("kb_entry", e["disease_id"]): {"crop": e["crop"], "version": kb["index"]["kb_version"],
                                            "sha256": sha256_data({k: v for k, v in e.items() if k not in _REVIEW_STATE})} for e in kb["entries"].values()}


def risk_rules() -> dict:
    return {("risk_rule", r.rule_id): {"crop": r.crop, "version": r.version, "sha256": sha256_data({k: v for k, v in asdict(r).items() if k != "expert_approved"})}
            for r in RISK_RULES.RULES.values()}


def environment_descriptions() -> dict:
    """The descriptions of Phase 6. Their file needs the libraries of the service, so it is only read as text."""
    tree, digest = ast.parse(_DESCRIPTIONS.read_text(encoding="utf-8")), sha256_file(_DESCRIPTIONS)
    calls = [c for c in ast.walk(tree) if isinstance(c, ast.Call) and getattr(c.func, "id", "") == "Rule"]
    return {("environment_description", c.args[0].value): {"crop": c.args[1].value, "version": digest[:12], "sha256": digest} for c in calls}


def observations(rows: list, images: list) -> dict:
    """For an observation the reviewer sees its photos. Their checksums come from the photo table."""
    known = {i["image_id"]: i["original_sha256"] for i in images}
    return {("observation", o["observation_id"]): {"crop": o["crop"], "version": None, "district": o["district"], "sha256": sha256_data(
        {"observation_id": o["observation_id"], "photos": sorted(known.get(i, "missing") for i in items(o["image_ids"]))})} for o in rows}


def everything(dataset=None, kb: dict = None) -> dict:
    found = {**kb_entries(kb or V.load()), **risk_rules(), **environment_descriptions()}
    return found if dataset is None else {**found, **observations(dataset["observations"], dataset.photos["image_metadata"])}

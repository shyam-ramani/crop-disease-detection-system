"""The review policy: how many reviewers, who may judge what, and for how long. People decide this; the program has no numbers of its own."""

from dataclasses import dataclass, field
from pathlib import Path

from ml.field_validation.common import day
from ml.field_validation.expert_review.identity import refusal
from ml.field_validation.schemas import TABLES
from ml.pipeline.common import PipelineError, check_keys, read_json

TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "review_policy.json"
CATEGORIES = tuple(TABLES["expert_reviews"]["category"]["values"])
SUBJECTS = tuple(TABLES["expert_reviews"]["subject_type"]["values"])
ROLES = tuple(TABLES["reviewers"]["role"]["values"])


@dataclass(frozen=True)
class Policy:
    """`missing` lists why the policy is not in force. While it is not empty, nothing can be approved."""

    missing: tuple
    minimum: int = 0
    needed: dict = field(default_factory=dict)
    roles: dict = field(default_factory=dict)
    exclude_conflicts: bool = True
    valid_days: int = 0
    adjudicators: tuple = ()

    @property
    def in_force(self) -> bool:
        return not self.missing


def _is_number(v) -> bool:
    return type(v) is int and v >= 1


def _is_map(v, keys, values) -> bool:
    return isinstance(v, dict) and set(v) == set(keys) and all(isinstance(x, list) and x and not set(x) - set(values) for x in v.values())


_RULES = {
    "minimum_independent_reviewers": _is_number,
    "categories_needed": lambda v: _is_map(v, SUBJECTS, CATEGORIES) and "disease_identity" in v["observation"],
    "roles_allowed": lambda v: _is_map(v, CATEGORIES, ROLES),
    "conflict_of_interest": lambda v: v in ("exclude", "disclose"),
    "approval_valid_days": _is_number,
    "adjudicator_roles": lambda v: isinstance(v, list) and bool(v) and not set(v) - set(ROLES),
}


def load_proposals() -> dict:
    """The suggestions of the template, for preparing forms. They decide nothing."""
    return {name: rule["proposal"] for name, rule in read_json(TEMPLATE)["rules"].items()}


def load(login, path: Path = TEMPLATE) -> Policy:
    data = check_keys(read_json(path), {"status", "policy_version", "approved_by", "approved_on", "approval_reference", "rules"}, {"note"}, "review policy")
    rules = check_keys(data["rules"], set(_RULES), set(), "review policy rules")
    agreed = {}
    for name, rule in rules.items():
        agreed[name] = check_keys(rule, {"agreed", "proposal", "why"}, set(), f"rule '{name}'")["agreed"]
        if agreed[name] is not None and not _RULES[name](agreed[name]):
            raise PipelineError("invalid_policy", f"Rule '{name}': the agreed value is not valid.")
    if data["status"] not in ("POLICY_NOT_APPROVED", "POLICY_APPROVED"):
        raise PipelineError("invalid_policy", "status is POLICY_NOT_APPROVED or POLICY_APPROVED.")
    missing = [f"{name} is not agreed" for name, value in agreed.items() if value is None]
    if data["status"] != "POLICY_APPROVED" or not data["approved_by"] or not day(data["approved_on"] or ""):
        missing.append("the project lead has not approved the policy")
    else:
        why = refusal(login, data, data["approved_by"], "review_policy")
        if why:
            missing.append(f"the approval of the policy does not count: {why}")
    if missing:
        return Policy(tuple(missing))
    return Policy((), agreed["minimum_independent_reviewers"], agreed["categories_needed"], agreed["roles_allowed"],
                  agreed["conflict_of_interest"] == "exclude", agreed["approval_valid_days"], tuple(agreed["adjudicator_roles"]))

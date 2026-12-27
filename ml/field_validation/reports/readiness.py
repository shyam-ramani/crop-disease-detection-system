"""Run every check on a dataset folder and sum up, in separate answers, what is proven and what is missing."""

from collections import Counter
from datetime import datetime
from pathlib import Path

from ml.experiments.e6_field_collection.field_dataset import PERMISSION
from ml.field_validation.analysis import independence
from ml.field_validation.collection.dataset import Dataset
from ml.field_validation.common import REAL, Problems
from ml.field_validation.expert_review import knowledge, materials, policy as policies, records
from ml.field_validation.expert_review.records import APPROVED, CONFLICT
from ml.field_validation.reports import gates
from ml.field_validation.schemas import TABLES
from ml.field_validation.validation import environment, observations, tables
from ml.knowledge_base.validation import validate_kb as V
from ml.pipeline.common import CROPS, SERVICE_REGISTRY, read_json


class Inspection:
    """Everything that is known about one folder at one moment. Without a folder: the state of the project as it is today."""

    def __init__(self, folder, login, now: datetime, policy_file: Path = None) -> None:
        self.now, self.login, self.kb, self.problems, self.usable, self.states = now, login, V.load(), Problems(), [], {}
        self.dataset = d = Dataset(folder) if folder else None
        own = d and d.folder / "review_policy.json"
        self.policy = policies.load(login, policy_file or (own if own and own.is_file() else policies.TEMPLATE))
        self.materials = materials.everything(d, self.kb)
        if d is None:
            self.decisions = self._decisions()
            return
        for name in TABLES:
            if name not in ("reviewers", "expert_reviews"):  # those two are checked together with the reviews
                self.problems += tables.check(name, d.headers[name], d[name], d.origin, now)
        found, self.states = records.states(d, self.policy, self.materials, login, now)
        self.problems += found
        self.decisions = self._decisions()
        if "wrong_columns" not in self.problems.codes():
            self.problems += observations.check(d, self.decisions)
            self.problems += environment.check(d)
            self.usable = environment.usable(d, self.problems)

    def _decisions(self) -> dict:
        """One decision for everything that can be reviewed: entries, risk rules, descriptions and observations."""
        return {subject: records.decide(subject, self.states, self.policy) for subject in self.materials}

    @property
    def real(self) -> bool:
        """Is there at least one real observation? Test rows never count as field data."""
        return self.dataset is not None and self.dataset.origin == REAL and bool(self.dataset["observations"])

    def knowledge(self) -> list:
        return knowledge.records(self.kb, self.states, self.policy)

    def summary(self) -> dict:
        d = self.dataset
        kinds = Counter((o["crop"], observations.case_type(o)) for o in d["observations"])
        return {"data_origin": d.origin, "observations": len(d["observations"]), "cases": {f"{crop}/{kind}": n for (crop, kind), n in sorted(kinds.items())},
                "farm_groups": len({o["farm_group_id"] for o in d["observations"]}), "districts": sorted({o["district"] for o in d["observations"]}),
                "field_surveys": len(d["field_surveys"]), "reviews": len(d["expert_reviews"]), "readings": len(d["environment_readings"]), "usable_readings": len(self.usable),
                "review_policy": "IN_FORCE" if self.policy.in_force else "POLICY_NOT_APPROVED",
                "empty_or_unknown": {name: {c: n for c in TABLES[name] if (n := sum(r[c] in ("", "unknown") for r in d[name]))} for name in TABLES if d[name]}, "problems": len(self.problems),
                "problems_by_code": dict(Counter(p["code"] for p in self.problems))}


def _count(rows: list, good) -> tuple:
    """(all good?, how many). None if there is nothing to look at."""
    n = sum(bool(good(r)) for r in rows)
    return (n == len(rows) if rows else None), f"{n} of {len(rows)}"


def facts(i: Inspection, results: dict, subject: dict) -> dict:
    """What the data say about each measured gate item: (True, False or None, text). None means that nothing was measured."""
    crop, out = subject.get("crop"), {"real_data": i.real}
    out["knowledge_base_review"] = _count([r for r in i.knowledge() if crop in (None, r["crop"])], lambda r: r["expert_review_status"] == APPROVED)
    if i.dataset is None:
        return out
    d, images, farm = i.dataset, i.dataset.photos["image_metadata"], {o["farm_id"]: o["farm_group_id"] for o in i.dataset["observations"]}
    no_consent = {p["where"] for p in i.problems if p["code"] in ("missing_consent", "consent_withdrawn")}
    rows = {(f"{table}:{r[key]}", r["farm_id"]) for table, name, key in (("observations", "observations", "observation_id"), ("field_surveys", "field_surveys", "survey_id"),
                                                                          ("environment_series", "environment_readings", "environment_series_id")) for r in d[name]}
    refused, parts = {farm_id for where, farm_id in rows if where in no_consent}, {r["dataset_partition"] for r in images}
    # plants of other crops are no part of a release, and nobody could approve them: reviewers are named for cotton and groundnut only
    labels = [i.decisions["observation", o["observation_id"]] for o in d["observations"] if o["crop"] in CROPS and crop in (None, o["crop"])]
    disputes = [x for subject, x in i.decisions.items() if len(x["reviewers"]) > 1 and crop in (None, i.materials[subject]["crop"])]
    shared = {k: v for k, v in independence.shared_groups([{**r, "part": r["dataset_partition"], "farm_group": farm.get(r["farm_id"], "")} for r in images]).items() if v}
    registered = read_json(SERVICE_REGISTRY)["models"].get(crop, {}).get("checkpoint_sha256")
    out.update(
        farmer_consent=_count(sorted({farm_id for _, farm_id in rows}), lambda farm_id: farm_id not in refused),
        image_use_permission=_count(images, lambda r: r["image_permission"] in PERMISSION and r["consent_status"] == "verified"),
        reviewer_qualification=_count([p for p in d["reviewers"] if p["credentials_status"] != "declined"], lambda p: i.policy.in_force and p["credentials_status"] == "verified" and p["qualification"]),
        disease_label_review=_count(labels, lambda s: s["state"] == APPROVED),
        disagreement_resolution=_count(disputes, lambda x: x["state"] != CONFLICT),
        leakage_review=(not shared, f"in more than one part: {shared}" if shared else f"{len(images)} photos") if {"test", "field_holdout"} & parts else (None, "no photo is in a test part"))
    tested = results.get(crop, {}).get("checkpoint_sha256") if results.get("data_origin") == REAL else None
    if tested:
        out["approved_model_version"] = subject.get("checkpoint_sha256") == tested == registered, "the approved file must be the tested file and the one listed in the service"
        out["independent_test_data"] = results["photos_known_to_the_model"] == 0, f"{results['photos_known_to_the_model']} test photos are known to the model"
    return out


def statuses(i: Inspection, gate_result: dict, results: dict) -> dict:
    """Four separate answers. None of them follows from another, and none follows from working software."""
    done = {kind: _count([x for (k, _), x in i.decisions.items() if k == kind], lambda x: x["state"] == APPROVED)[1] for kind in ("risk_rule", "environment_description")}
    entries = _count(i.knowledge(), lambda r: r["expert_review_status"] == APPROVED)[1]
    return {"expert_approval": f"{entries} knowledge base entries, {done['risk_rule']} risk rules, {done['environment_description']} weather descriptions", "gujarat_field_data": f"{len(i.dataset['observations'])} observations" if i.real else "NONE",
            "model_validation_in_gujarat": "MEASURED" if i.real and results.get("data_origin") == REAL else "NOT_DONE", "field_collection": gate_result["field_collection"],
            "production_release": gate_result["production_release"]}

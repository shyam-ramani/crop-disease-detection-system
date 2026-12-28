"""The decisions on X3 of 28 December 2026: what is open must stop the work."""

import csv
import json

import numpy as np
import pytest
from sklearn.metrics import f1_score, recall_score

from ml.cloud import data, evaluate, registry, x3
from ml.cloud.tests.helpers import CLASSES, SOURCE, gates, request, store, training_photos, validated
from ml.experiments.v3_shared_x3 import manifests
from ml.pipeline import approval
from ml.pipeline.common import ROOT, PipelineError, read_json

TEMPLATES = ROOT / "ml/cloud/templates"
RECORD = read_json(ROOT / "ml/cloud/governance/x3.json")


def code(work):
    with pytest.raises(PipelineError) as e:
        work()
    return e.value.code


def test_conditional_approval_does_not_open_the_training(tmp_path):
    assert manifests.plan()["status"] == RECORD["training"] == "CONDITIONALLY_APPROVED_RESEARCH_ONLY"
    assert code(lambda: data.register_x3(store(tmp_path), "1", "D1", "Test", read_json(TEMPLATES / "x3_source.json"))) == "plan_not_approved"


def test_approvers_with_a_placeholder_approve_nothing(tmp_path):
    from ml.pipeline.storage import LocalStorage
    storage, form = LocalStorage(tmp_path / "r"), read_json(TEMPLATES / "approvers.json")
    storage.put_json("approvers.json", form)
    for who, role in (("project-lead", "release_approver"), ("member-2", "reviewer")):
        assert code(lambda: approval.authorised(storage, who, role)) == "invalid_config"
    assert not any("release_manager" in p["roles"] for p in form["approvers"])


def test_seven_gates_and_all_limits_wait_for_the_project_lead():
    shipped = read_json(TEMPLATES / "gates.json")
    assert [g["gate"] for g in RECORD["gates"]] == list(range(1, 8)) and all(g["status"] != "PASS" for g in RECORD["gates"])
    assert {g["metric"] for g in shipped["gates"]} == {x["metric"] for x in RECORD["limits"]} == set(evaluate.NEEDED)
    assert all(g["threshold"] is None for g in shipped["gates"]) and code(lambda: evaluate.check_gates(shipped)) == "gates_not_agreed"


def test_baseline_values_come_from_the_saved_predictions():
    with open(ROOT / RECORD["v1_baseline"]["source"], encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["model"] == "V1"]
    named = lambda q: np.mean([float(r["top1_confidence"]) >= 0.7 for r in q])  # noqa: E731
    f1, low, ece, unknown, wrong, sure = [], [], [], [], [], []
    for crop, other in (("cotton", "groundnut"), ("groundnut", "cotton")):
        mine = [r for r in rows if r["chosen_crop"] == crop]
        new = [r for r in mine if r["photos_of"].startswith("new source") and (r["photos_of"].endswith("(V1 only)") or "17011709" in r["photos_of"] or "6hm6" in r["photos_of"])]
        y, p, c = [r["publisher_label"] for r in new], [r["top1"] for r in new], np.array([float(r["top1_confidence"]) for r in new])
        right, bins = np.array(y) == np.array(p), np.minimum((c * 10).astype(int), 9)
        f1.append(f1_score(y, p, labels=sorted(set(y)), average="macro", zero_division=0))
        low.append(min(recall_score(y, p, labels=sorted(set(y)), average=None, zero_division=0)))
        ece.append(sum((bins == b).mean() * abs(c[bins == b].mean() - right[bins == b].mean()) for b in set(bins)))
        unknown.append(named([r for r in mine if r["photos_of"] == "unknown disease"]))
        wrong.append(named([r for r in mine if r["actual_crop"] == other]))
        sure += right[c >= 0.9].tolist()
    measured = {"summary.unseen_macro_f1": min(f1), "summary.unseen_lowest_class_recall": min(low), "summary.unseen_ece": max(ece), "summary.unknown_accepted": max(unknown),
                "summary.wrong_crop_accepted": max(wrong), "summary.high_confidence_precision": np.mean(sure)}
    assert {k: round(float(v), 4) for k, v in measured.items()} == {x["metric"]: x["v1_measured"] for x in RECORD["limits"] if x["v1_measured"] is not None}


def test_all_21_trainings_have_valid_settings():
    runs = [(e, s) for e in manifests.plan()["experiments"] for s in ((43, 44) if e == "X3-F" else (42,))]
    assert len(runs) * 3 == 21 and len({json.dumps(x3.settings(e, s), sort_keys=True) for e, s in runs}) == 7


def test_a_fold_without_some_classes_can_be_prepared_only_with_the_locked_plan(tmp_path):
    folder = tmp_path / "photos"
    photos = training_photos(folder, (2, 1), CLASSES[4:13])
    for name, plan in (("fold", "v3_shared_x3"), ("loose", None)):
        storage, report = validated(tmp_path, photos, folder, dataset_id=name, locked_plan=plan, sources=[SOURCE])
        assert report["status"] == "REQUIRES_REVIEW"
        from ml.pipeline import validation
        validation.review(storage, name, "1", "rev", [f["code"] for f in report["findings"] if f["severity"] == "review"], "test", f"{name} 1")
        registry.create(storage, request(version=name, dataset={"id": name, "version": "1"}, gates=gates(),
                                         **({"recipe": {"plan": plan, "experiment": "X3-A"}} if plan else {})))
    assert code(lambda: registry.confirm_data(storage, "test-model", "loose")) == "class_without_photos"
    assert registry.confirm_data(storage, "test-model", "fold")["state"] == "DATA_VALIDATED"


def test_x3_can_not_be_approved_for_the_service():
    answer = registry.service_compatibility(CLASSES, "efficientnet_b0")
    assert not answer["compatible"] and any("one model per crop" in r for r in answer["reasons"])

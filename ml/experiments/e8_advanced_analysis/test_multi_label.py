import json
import os

import numpy as np
import pytest
import torch

from ml.experiments.e8_advanced_analysis import multi_label as M
from ml.experiments.e8_advanced_analysis.photos import rows

NAMES = ["healthy", "rust", "leaf_spot"]
NAN = float("nan")


def test_each_disease_is_measured_alone():
    labels = [[0, 1, 1], [0, 1, 0], [1, 0, 0], [0, 0, 1]]
    scores = [[.1, .9, .8], [.1, .2, .9], [.9, .1, .1], [.1, .1, .9]]
    r = M.measure(labels, scores, NAMES, [.5] * 3)
    assert r["per_disease"]["rust"] == {"photos": 4, "seen": 2, "precision": 1.0, "recall": 0.5, "f1": pytest.approx(2 / 3)}
    assert r["per_disease"]["leaf_spot"]["precision"] == pytest.approx(2 / 3) and r["per_disease"]["leaf_spot"]["recall"] == 1.0
    assert r["all_right"] == 0.75 and r["photos_with_several"] == 1 and r["all_right_with_several"] == 1.0


def test_an_unknown_label_is_not_a_no():
    r = M.measure([[0, NAN, 1]], [[.1, .9, .9]], NAMES, [.5] * 3)
    assert r["per_disease"]["rust"] == {"photos": 0, "seen": 0, "precision": None, "recall": None, "f1": None}
    assert r["all_right"] is None and r["macro_f1"] == 1.0


def test_the_loss_ignores_unknown_labels():
    logits = torch.zeros(1, 3, requires_grad=True)
    M.loss(logits, torch.tensor([[0.0, NAN, 1.0]])).backward()
    assert logits.grad[0, 1] == 0 and logits.grad[0, 0] > 0 > logits.grad[0, 2]
    with pytest.raises(ValueError):
        M.loss(logits, torch.full((1, 3), NAN))


def test_scores_do_not_compete():
    head = M.SeparateScores(2, 3)
    with torch.no_grad():
        head.score.weight.zero_()
        head.score.bias.copy_(torch.tensor([3.0, 3.0, -3.0]))
    assert (torch.sigmoid(head(torch.ones(1, 2)))[0, :2] > 0.9).all()


def test_contradicting_and_missing_labels_are_reported():
    problems = M.check_labels([[1, 1, 0], [NAN, NAN, NAN], [0, 1, 0]], NAMES)
    assert any("photo 0: healthy and diseased" in p for p in problems) and any("photo 1: no label" in p for p in problems)
    with pytest.raises(ValueError):
        M.check_labels([[0, 2, 0]], NAMES)
    assert M.together([[0, 1, 1], [0, 1, 0]]).tolist() == [[0, 0, 0], [0, 2, 1], [0, 1, 1]]


def test_the_present_labels_cannot_teach_several_diseases():
    data = rows("ml", "experiments", "e1", "data", "cotton", "metadata.csv")
    names = sorted({r["unified_class"] for r in data})
    labels = np.array([[float(r["unified_class"] == n) for n in names] for r in data])
    assert len({r["sha256"] for r in data}) == len(data), "a photo appears under two names"
    assert M.check_labels(labels, names) == ["no photo has two diseases, so finding several diseases cannot be learned or measured"]


@pytest.mark.parametrize("name", ["familiarity_results.json", "comparison_results.json"])
def test_the_limits_of_the_service_come_from_the_measurements(name):
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, name), encoding="utf-8") as f:
        measured = json.load(f)
    with open(os.path.join(here, "..", "..", "..", "ai-service", "app", "services", "image_analysis", "limits.json"), encoding="utf-8") as f:
        used = json.load(f)
    assert used["status"] == measured["limit_status"] == "NOT_APPROVED"
    if name.startswith("comparison"):
        assert used["comparison"] == measured["limits"]
    else:
        assert used["familiarity"]["min"] == {r["crop"]: round(r["limit"], 4) for r in measured["results"] if r["score"] == "energy (used)"}

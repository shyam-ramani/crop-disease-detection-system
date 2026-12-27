"""Tests for the arithmetic of ml/evaluation/analyse_healthy_threshold.py, with made-up answers."""

import sys
from pathlib import Path

import pytest

pytest.importorskip("scipy")
sys.path.insert(0, str(Path(__file__).parents[2] / "evaluation"))
import analyse_healthy_threshold as H  # noqa: E402


def photo(truth, label, confidence, accepted=True, group=None):
    return {"truth": truth, "label": label, "confidence": confidence, "accepted": accepted, "group": group or object()}


ROWS = [photo("healthy", "healthy", 0.97), photo("healthy", "healthy", 0.82), photo("healthy", "rust", 0.99), photo("healthy", "healthy", 0.99, accepted=False),
        photo("early_leaf_spot", "healthy", 0.75), photo("rust", "healthy", 0.96), photo("rust", "rust", 0.72), photo("rust", "rust", 0.99, accepted=False)]


def numbers(table):
    return [table[k]["k"] for k in ("sick_shown_as_healthy", "healthy_kept", "healthy_shown_as_sick", "no_answer")]


def test_a_healthy_limit_changes_only_the_label_healthy():
    assert numbers(H.at_limit(ROWS, 0.70)) == [2, 2, 1, 2]
    assert numbers(H.at_limit(ROWS, 0.90)) == [1, 1, 1, 4]
    low, high = H.at_limit(ROWS, 0.70), H.at_limit(ROWS, 0.90)
    assert low["correct_disease_held_back"] == high["correct_disease_held_back"] == 1  # held back by another rule already
    assert (low["of_these_doubtful_labels"], high["of_these_doubtful_labels"]) == (1, 0)
    assert H.at_limit(ROWS, 0.90, every_label=True)["correct_disease_held_back"] == 2
    assert (high["sick_among_healthy_answers"]["k"], high["sick_among_healthy_answers"]["n"]) == (1, 2)


def test_extra_cost_counts_healthy_photos_lost_for_each_sick_photo_saved():
    table = {f"{t:.2f}": H.at_limit(ROWS, t) for t in (0.70, 0.80, 0.90)}
    assert H.extra_cost(table) == {"0.70->0.80": {"sick_saved": 1, "healthy_lost": 0, "lost_per_saved": 0.0},
                                   "0.80->0.90": {"sick_saved": 0, "healthy_lost": 1, "lost_per_saved": None}}


def test_intervals():
    assert H.exact_interval(0, 0) is None and H.exact_interval(0, 100) == [0.0, 0.0362]
    alone = H.grouped_interval([True] * 10 + [False] * 90, [True] * 100, range(100))
    together = H.grouped_interval([True] * 10 + [False] * 90, [True] * 100, [i // 10 for i in range(100)])
    assert together[1] > alone[1]


def test_missing_stored_answers_are_reported_as_blocked(monkeypatch, tmp_path):
    monkeypatch.setattr(H, "RUNS", str(tmp_path))
    with pytest.raises(SystemExit, match="BLOCKED"):
        H.report()

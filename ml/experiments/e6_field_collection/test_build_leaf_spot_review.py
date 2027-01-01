"""Tests for the blinded leaf spot review. All photos are generated noise, not plants."""

import random
import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import build_leaf_spot_review as L  # noqa: E402
import field_dataset as F  # noqa: E402
from test_field_dataset import _answer, _photo  # noqa: E402

EARLY = "GROUNDNUT_EARLY_LEAF_SPOT"


@pytest.fixture
def made(tmp_path, monkeypatch):
    """A made-up stand-in for the dataset and for V1's stored answers."""
    rows, answers, n = [], [], 0

    def add(label, called, count, names=(), split="test", **changes):
        nonlocal n
        for i in range(count):
            n += 1
            rel = f"raw/SECRET_{label}/{names[i] if names else f'SECRET_{n}.jpg'}"
            _photo(tmp_path / rel, n, gps=True)
            rows.append({"original_image_path": rel.replace("/", "\\"), "crop": "groundnut", "unified_class": label, "source_dataset": L.SOURCE, "sha256": str(n),
                         "dup_group_id": f"G{n}", "split": split, "is_augmented": "False", "license": "CC BY 4.0 (test)", **changes})
            if split == "test":
                answers.append({"photo_set": "labelled", "photo_crop": "groundnut", "photo_path": rows[-1]["original_image_path"], "label": called,
                                "model": "SECRET_MODEL", "confidence": "0.91", "status": "ACCEPTED"})

    add("early_leaf_spot", "", 5, names=list(L.NAMED), split="train")
    add("early_leaf_spot", "healthy", 4)
    rows[-1]["dup_group_id"] = rows[-2]["dup_group_id"]  # a near copy: only one of the two is shown
    for label, count in (("early_leaf_spot", 15), ("healthy", 8), ("late_leaf_spot", 8)):
        add(label, label, count)
    add("early_leaf_spot", "healthy", 1, license="CC BY-NC 4.0")
    for path, table in (("ml/datasets/processed/groundnut", rows), ("ml/experiments/e1/data/groundnut", rows)):
        (tmp_path / path).mkdir(parents=True)
        F.write_table(tmp_path / path / "metadata.csv", rows[0], table)
    (tmp_path / L.V1_ANSWERS).parent.mkdir(parents=True)
    F.write_table(tmp_path / L.V1_ANSWERS, answers[0], answers)
    monkeypatch.setattr(L, "ROOT", tmp_path)
    out = L.build(tmp_path / "package", tmp_path / "key", random.Random(5))
    assert out["photos_by_reason"] == {"no_clear_spots_seen": 4, "shows_a_wooden_post": 1, "v1_called_it_healthy": 3, "random_comparison": 24}
    return tmp_path


def test_reviewers_see_neither_labels_nor_model_results(made):
    codes = []
    for reviewer in ("reviewer_1", "reviewer_2"):
        folder = made / "package" / reviewer
        assert {p.name for p in folder.iterdir()} == {"photos", "review_sheet.csv", "START_HERE.html", "leaf_questions.csv"}
        text = "".join(p.read_text(encoding="utf-8") for p in folder.iterdir() if p.is_file())
        for word in ("SECRET", "LEAF_0", "IMG_", "early_leaf_spot</td", "v1_called", "random_comparison", "wooden", "published", "doubt", "ACCEPTED", str(made)):
            assert word not in text, word
        _, questions = F.read_table(folder / "leaf_questions.csv")
        _, sheet = F.read_table(folder / "review_sheet.csv")
        assert [q["case_id"] for q in questions] == [s["case_id"] for s in sheet] and len(sheet) == 32
        assert not any(v for q in questions for k, v in q.items() if k != "case_id") and not any(s["crop_type"] for s in sheet)
        assert not any(Image.open(p).getexif() for p in (folder / "photos").iterdir())
        codes.append([s["case_id"] for s in sheet])
    assert not set(codes[0]) & set(codes[1])


def test_key_keeps_source_licence_split_and_original_label(made):
    _, key = F.read_table(made / "key" / "why_chosen_and_source.csv")
    assert len({k["original_sha256"] for k in key}) == 32 and {k["licence"] for k in key} == {"CC BY 4.0"}
    assert {k["v1_split"] for k in key if k["why_chosen"] == "no_clear_spots_seen"} == {"train"}
    _, v1 = F.read_table(made / "key" / "v1_answers_open_after_review.csv")
    assert sum(a["gate_status"] == "not_run_v1_was_trained_on_it" for a in v1) == 5


def test_results_never_change_a_label_and_wait_for_both_experts(made):
    _, key = F.read_table(made / "key" / "why_chosen_and_source.csv")
    empty = L.results(made / "package", made / "key", made / "out0")
    assert {o for part in empty["outcomes"].values() for o in part} == {"review_not_finished"} and not empty["model_agrees"]
    disputed = [k["review_id"] for k in key if k["why_chosen"] == "v1_called_it_healthy"]
    first = {k["review_id"]: EARLY for k in key}
    _answer(made, "reviewer_1", "EXP_REV_01", first | {disputed[0]: "healthy", disputed[1]: "healthy"}, crop_seen="groundnut")
    _answer(made, "reviewer_2", "EXP_REV_02", first | {disputed[0]: "healthy"}, crop_seen="groundnut")
    path = made / "package" / "reviewer_1" / "leaf_questions.csv"
    _, questions = F.read_table(path)
    questions[0]["marks_visible"], questions[1]["marks_visible"] = "yes", "maybe"
    F.write_table(path, L.ANSWER_COLUMNS, questions)
    before = {p: p.read_bytes() for p in (made / "ml").rglob("*.csv")}
    s = L.results(made / "package", made / "key", made / "out")
    assert s["outcomes"]["v1_called_it_healthy/early_leaf_spot"] == {
        "both_say_something_else": 1, "experts_disagree": 1, "both_support_the_published_label": 1}
    assert s["leaf_question_problems"] == 1 and s["labels_changed"] == 0
    assert before == {p: p.read_bytes() for p in (made / "ml").rglob("*.csv")}
    _, rows = F.read_table(made / "out" / "leaf_spot_outcomes.csv")
    assert {r["label_changed_by_this_tool"] for r in rows} == {"no"} and sum(r["marks_visible_1"] == "yes" for r in rows) == 1


def test_package_and_results_stay_out_of_git_and_missing_answers_stop_the_build(made):
    (made / "repo" / ".git").mkdir(parents=True)
    with pytest.raises(SystemExit, match="inside a Git repository"):
        L.build(made / "repo" / "package", made / "key2")
    with pytest.raises(SystemExit, match="inside a Git repository"):
        L.results(made / "package", made / "key", made / "repo" / "out")
    (made / L.V1_ANSWERS).unlink()
    with pytest.raises(SystemExit, match="BLOCKED"):
        L.build(made / "package3", made / "key3")

"""Records and checks of datasets, and the X3 recipe."""

import time

import numpy as np
import pytest

from ml.cloud import checks, data, x3
from ml.cloud.tests.helpers import CLASSES, SOURCE, codes, declare, photo, reader, store, training_photos, validated
from ml.pipeline import datasets, validation
from ml.pipeline.common import PipelineError

FEW = [CLASSES[4], CLASSES[-1]]


def code(work):
    with pytest.raises(PipelineError) as e:
        work()
    return e.value.code


@pytest.fixture
def few(tmp_path):
    folder = tmp_path / "photos"
    return folder, training_photos(folder, (3, 1), FEW)


def check(tmp_path, folder, photos, **changes):
    storage, report = validated(tmp_path, photos, folder, classes=FEW, **changes)
    return storage, report


def quarantine(storage, report):
    rows = validation.latest(storage, report["dataset_id"], "1")[1]
    return {r["photo_id"]: r["reason"] for r in rows if r["usable"] == "False"}


def test_good_photos_pass(tmp_path, few):
    storage, report = check(tmp_path, *few)
    assert report["status"] == "VALIDATED" and report["usable_images"] == 8 and not report["quarantined"], report["findings"]
    assert report["class_counts"]["train"] == {c: 3 for c in FEW} and not codes(report, "review")
    assert not list((tmp_path / "storage" / "checks").iterdir())  # no copies stay behind


def test_a_version_is_never_replaced(tmp_path, few):
    storage, _ = check(tmp_path, *few)
    assert code(lambda: data.register(storage, declare(few[0], classes=FEW), few[1])) == "already_exists"


@pytest.mark.parametrize("change", [{"sha256": "x"}, {"part": "unseen_test"}, {"source_id": "other"}, {"group_id": ""}, {"augmented": "maybe"}, {"path": ""}])
def test_wrong_photo_lists_are_refused(tmp_path, few, change):
    few[1][0].update(change)
    assert code(lambda: data.register(store(tmp_path), declare(few[0], classes=FEW), few[1])) == "invalid_manifest"


def test_damaged_empty_missing_and_changed_photos(tmp_path, few):
    folder, photos = few
    photos += [photo(folder, 7001, FEW[0], "train", content=b"no picture"), photo(folder, 7002, FEW[0], "train", content=b""), photo(folder, 7003, FEW[0], "train"), photo(folder, 7004, FEW[0], "train")]
    (folder / "SYNTHETIC_7003.png").unlink()
    (folder / "SYNTHETIC_7004.png").write_bytes(b"other")
    storage, report = check(tmp_path, folder, photos)
    q = quarantine(storage, report)
    assert set(q) == {f"SYNTHETIC_700{i}" for i in (1, 2, 3, 4)} and q["SYNTHETIC_7002"] == "empty_file" and q["SYNTHETIC_7003"] == "not_found" and q["SYNTHETIC_7004"] == "photo_changed"
    assert report["status"] == "REJECTED" and "photo_changed" in codes(report, "error")


def test_labels_are_reported_but_never_changed(tmp_path, few):
    folder, photos = few
    photos += [photo(folder, 7001, "cotton/moon_disease", "train"), photo(folder, 7002, FEW[0], "train", crop="groundnut")]
    storage, report = check(tmp_path, folder, photos)
    assert {"unsupported_label", "crop_does_not_fit_label"} <= codes(report, "error")
    assert [r["label"] for r in datasets.load(storage, "synthetic", "1")[1]] == [p["label"] for p in photos]


def test_copies(tmp_path, few):
    folder, photos = few
    from PIL import Image
    first = (folder / photos[0]["path"]).read_bytes()
    photos += [photo(folder, 7001, FEW[0], "train", content=first), photo(folder, 7002, FEW[1], "train", content=(folder / photos[1]["path"]).read_bytes()),
               photo(folder, 7003, FEW[0], "val", content=(folder / photos[2]["path"]).read_bytes())]
    with Image.open(folder / photos[4]["path"]) as im:
        im.resize((90, 68)).save(folder / "small.png")
    photos.append(photo(folder, 7005, FEW[1], "val", content=(folder / "small.png").read_bytes()))
    storage, report = check(tmp_path, folder, photos)
    assert "same_photo_in_two_parts" in codes(report, "error") and {"same_photo_with_different_labels", "near_copy_in_two_parts"} <= codes(report, "review") and "exact_copy" in codes(report)
    assert quarantine(storage, report)["SYNTHETIC_7002"] == "same_photo_with_different_labels"


def test_groups_and_collections_in_two_parts(tmp_path, few):
    folder, photos = few
    photos += [photo(folder, 7001, FEW[0], "train", group="farm"), photo(folder, 7002, FEW[0], "val", group="farm"), photo(folder, 7003, FEW[0], "dev_test")]
    _, report = check(tmp_path, folder, photos)
    assert {"group_in_two_parts", "collection_in_training_and_test"} <= codes(report, "error")


def test_locked_test_photos_and_look_alikes(tmp_path, few):
    folder, photos = few
    first = validation.inspect_image((str(folder / photos[1]["path"]), photos[1]["sha256"], 10**8))
    locked = {photos[0]["sha256"]: ("unseen_test", None), "f" * 64: ("unknown_test", first["dhash"]), photos[2]["sha256"]: ("decision_first", None)}
    storage, report = check(tmp_path, folder, photos, locked=locked)
    assert {"locked_test_photo", "photo_waits_for_a_decision"} <= codes(report, "error") and "looks_like_locked_test_photo" in codes(report, "review")
    assert len(quarantine(storage, report)) == 3


def test_the_real_locked_list_is_used():
    locked = checks.locked_photos()
    assert len(locked) > 5000 and sum(h is not None for _, h in locked.values()) > 4000


def test_licence_doubts_need_a_person(tmp_path, few):
    source = {**SOURCE, "synthetic": False, "licence_statements": data._statements("CC BY 4.0 (record), CC BY-NC (article)")}
    assert [s["licence"] for s in source["licence_statements"]] == ["CC BY 4.0", "CC BY-NC"]
    storage, report = check(tmp_path, *few, sources=[source])
    assert report["status"] == "REQUIRES_REVIEW" and codes(report, "review")
    accepted = sorted(codes(report, "review"))
    assert code(lambda: validation.review(storage, "synthetic", "1", "boss", accepted, "ok", "synthetic 1")) == "not_authorised"
    assert validation.review(storage, "synthetic", "1", "rev", accepted, "ok", "synthetic 1")["status"] == "VALIDATED"
    assert code(lambda: checks.validate(storage, "synthetic", "1", reader(few[0]), {})) == "already_reviewed"


def test_connection_problems_are_no_result(tmp_path, few):
    storage = store(tmp_path)
    data.register(storage, declare(few[0], classes=FEW), few[1])

    class Broken:
        counts, asked = {}, 0

        def read(self, _):
            Broken.asked += 1
            time.sleep(0.05)
            raise PipelineError("source_unavailable", "x")
    assert code(lambda: checks.validate(storage, "synthetic", "1", Broken(), {}, workers=1)) == "source_unavailable" and Broken.asked < 4
    assert datasets.status(storage, "synthetic", "1")["status"] == "REGISTERED"


# ---- X3

def test_x3_training_list_stays_closed(tmp_path):
    assert code(lambda: data.register_x3(store(tmp_path), "1", "full", "Test", {"provider": "project"})) == "plan_not_approved"


def test_x3_list_after_approval(tmp_path, monkeypatch):
    from ml.experiments.v3_shared_x3 import manifests
    plan = {**manifests.plan(), "status": "APPROVED"}
    monkeypatch.setattr(manifests, "plan", lambda: plan)
    storage = store(tmp_path)
    remote = {"provider": "s3", "bucket": "b"}
    record = data.register_x3(storage, "1", "D1", "Test", remote)
    _, photos = datasets.load(storage, "x3-d1", "1")
    assert record["classes"] == CLASSES and record["locked_plan"] == "v3_shared_x3" and {p["part"] for p in photos} == {"train", "val", "dev_test"}
    assert photos[0]["path"] == f"{photos[0]['sha256'][:2]}/{photos[0]['sha256']}"
    assert len({s["licence_status"] for s in record["sources"]}) > 1  # sources with two different licence statements stand out


def test_x3_settings_come_from_the_plan():
    a, b = x3.settings("X3-A"), x3.settings("X3-B")
    assert {k for k in a if a[k] != b[k]} == {"sampling"} and x3.settings("X3-F", 44)["seed"] == 44
    assert code(lambda: x3.settings("X3-A", 7)) == "seed_not_in_plan" and code(lambda: x3.settings("X3-Z")) == "unknown_experiment"


def test_unknown_words_in_the_plan_stop_the_work():
    from ml.experiments.v3_shared_x3 import manifests
    plan = manifests.plan()
    plan["shared"]["augmentation"] = "a little"
    assert code(lambda: x3.settings("X3-A", plan=plan)) == "plan_not_understood"
    plan = manifests.plan()
    plan["preprocessing"]["steps"][2] = "shorter side to 300"
    assert code(lambda: x3.settings("X3-A", plan=plan)) == "plan_not_understood"


def test_preparation_is_the_same_for_training_and_use(tmp_path, monkeypatch):
    files = [(tmp_path / p["path"]).read_bytes() for p in training_photos(tmp_path, (1, 0), FEW)]
    assert x3.check_parity(files)["photos_compared"] == 3
    a, b = (x3.for_training(files[0], "light", [s]) for s in (1, 2))
    assert not np.array_equal(a, b) and np.array_equal(a, x3.for_training(files[0], "light", [1])) and a.flags.c_contiguous
    monkeypatch.setattr(x3, "v3_input", lambda im: im.resize((224, 224)))
    assert code(lambda: x3.check_parity(files)) == "preprocessing_differs"

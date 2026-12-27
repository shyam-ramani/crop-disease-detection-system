"""Groups, leakage, frozen splits and the separate door to the test photos. All pictures are SYNTHETIC."""

import shutil
from collections import defaultdict

import pytest

from ml.pipeline import datasets, splits, validation
from ml.pipeline.common import PipelineError
from ml.pipeline.tests import support as S
from ml.pipeline.tests.test_datasets import _Stop

ID = ("synthetic-test", "1")


@pytest.fixture(scope="module")
def farm_folder(tmp_path_factory):
    return S.make_manifest(tmp_path_factory.mktemp("farms") / "data", farms=8, per_farm=3)


@pytest.fixture
def farms(tmp_path, farm_folder):
    storage, report = S.checked(tmp_path, farm_folder, source={"manifest": "list.csv"})
    assert report["status"] == "VALIDATED"
    return storage


def rows_of(storage, version="split-1"):
    split = splits.load(storage, *ID, version)
    return [*split.learning()["train"], *split.learning()["val"], *split.test("t", "test")]


def test_farms_stay_together(farms):
    m = splits.freeze(farms, *ID)
    parts = defaultdict(set)
    for r in rows_of(farms):
        parts[r["farm_id"]].add(r["split"])
    assert len(parts) == 80 and all(len(p) == 1 for p in parts.values())
    assert m["grouping"]["farm_level_claims_allowed"] is True and m["grouping"]["potentially_leakage_prone"] is False
    for field in ("seed", "strategy", "dataset_version", "dataset_content_sha256", "class_distribution", "split_csv_sha256", "config_sha256"):
        assert m[field] is not None
    for c, n in m["class_distribution"].items():
        assert min(n.values()) >= 3 and 0.5 <= n["train"] / 24 <= 0.8, (c, n)


def test_without_groups_no_farm_claim(ready):
    m = splits.freeze(ready.storage, *ID)
    assert m["grouping"]["potentially_leakage_prone"] is True and m["grouping"]["farm_level_claims_allowed"] is False
    assert m["grouping"]["recorded_for_every_photo"] == [] and "nothing about new farms" in m["grouping"]["note"]
    assert all(n["train"] and n["val"] and n["test"] for n in m["class_distribution"].values())


def test_one_photo_without_a_farm_ends_the_farm_claim(tmp_path, farm_folder):
    root = shutil.copytree(farm_folder, tmp_path / "data")
    text = (root / "list.csv").read_text(encoding="utf-8")
    (root / "list.csv").write_text(text.replace(",farm-0-0,", ",,", 1), encoding="utf-8")
    storage, _ = S.checked(tmp_path, root, source={"manifest": "list.csv"})
    g = splits.freeze(storage, *ID)["grouping"]
    assert g["farm_level_claims_allowed"] is False and g["recorded_for_some_photos"] == ["farm_id"]


def test_same_input_gives_the_same_split(tmp_path, farm_folder):
    found = []
    for name, seed in (("a", 42), ("b", 42), ("c", 7)):
        storage, _ = S.checked(tmp_path / name, farm_folder, source={"manifest": "list.csv"})
        splits.freeze(storage, *ID, {"seed": seed})
        found.append({r["sha256"]: r["split"] for r in rows_of(storage)})
    assert found[0] == found[1] != found[2]


def test_near_copies_stay_together(tmp_path, pictures):
    root = shutil.copytree(pictures, tmp_path / "data")
    for i in range(12):
        S.picture(4000 + i, 4).resize((150, 150)).save(root / "healthy" / f"resized_{i}.jpg")
    storage, _ = S.checked(tmp_path, root)
    m = splits.freeze(storage, *ID)
    where = {r["path"]: r["split"] for r in rows_of(storage)}
    assert m["grouping"]["pairs_joined"]["near_copy"] == 12
    assert all(where[f"healthy/resized_{i}.jpg"] == where[f"healthy/SYNTHETIC_{i:03d}.png"] for i in range(12))


def test_similar_views_can_be_joined(ready, monkeypatch):
    seen = []

    def pairs(paths, limit):
        seen.append((len(paths), limit))
        yield from ((0, i) for i in range(1, 6))
    monkeypatch.setattr(splits, "_similar_pairs", pairs)
    m = splits.freeze(ready.storage, *ID, {"visual_similarity": 0.92})
    assert seen == [(120, 0.92)] and m["grouping"]["pairs_joined"]["similar_view"] == 5 and m["grouping"]["largest_group"] == 6


def test_frozen_split_is_never_replaced(ready):
    first = splits.freeze(ready.storage, *ID)
    assert splits.freeze(ready.storage, *ID) == first
    with _Stop("frozen_split_exists"):
        splits.freeze(ready.storage, *ID, {"seed": 1})
    assert splits.freeze(ready.storage, *ID, {"seed": 1, "split_version": "split-2"})["split_csv_sha256"] != first["split_csv_sha256"]
    path = ready.storage.local_path("datasets/synthetic-test/1/splits/split-1/split.csv")
    path.write_text(path.read_text(encoding="utf-8").replace(",test\n", ",train\n", 1), encoding="utf-8")
    with _Stop("frozen_split_changed"):
        splits.load(ready.storage, *ID, "split-1")
    with _Stop("frozen_split_changed"):
        splits.freeze(ready.storage, *ID)


def test_test_photos_have_their_own_door(ready):
    splits.freeze(ready.storage, *ID)
    split = splits.load(ready.storage, *ID, "split-1")
    learning = split.learning()
    assert set(learning) == {"train", "val"} and split.test_use() == []
    test = split.test("run-9", "evaluation")
    assert split.test_use() == ["run-9"]
    checks = [{r["sha256"] for r in part} for part in (learning["train"], learning["val"], test)]
    assert not (checks[0] & checks[1] or checks[0] & checks[2] or checks[1] & checks[2])


def test_only_validated_data_is_divided(tmp_path, pictures):
    storage, _ = S.registered(tmp_path, pictures)
    with _Stop("dataset_not_validated"):
        splits.freeze(storage, *ID)
    with _Stop("not_validated"):
        splits.preview(storage, *ID)
    validation.validate(storage, *ID)
    splits.preview(storage, *ID)
    assert not storage.exists("datasets/synthetic-test/1/splits"), "a preview saves nothing"


def test_too_few_groups_stop_the_split(tmp_path):
    root = S.make_manifest(tmp_path / "data", farms=2, per_farm=10)
    storage, _ = S.checked(tmp_path, root, source={"manifest": "list.csv"})
    with _Stop("class_too_small"):
        splits.freeze(storage, *ID)


def test_leakage_check_itself():
    row = {**dict.fromkeys(splits.SPLIT_FIELDS, ""), "source_id": "s", "class_name": "healthy", "sha256": "x"}
    rows = [{**row, "split": p, "group_id": f"g{i}", "sha256": str(i), "farm_id": "farm-1"} for i, p in enumerate(splits.PARTS)]
    with _Stop("leakage"):
        splits._check(rows, 1)
    for i, r in enumerate(rows):
        r["farm_id"] = str(i)
    assert splits._check(rows, 1) == {"healthy": {"train": 1, "val": 1, "test": 1}}


def test_old_split_is_imported_unchanged(ready):
    _, rows = validation.latest(ready.storage, *ID)
    parts = {r["sha256"]: splits.PARTS[i % 3] for i, r in enumerate(rows)}
    m = splits.import_existing(ready.storage, *ID, "old-1", parts, origin="tests")
    assert {r["sha256"]: r["split"] for r in rows_of(ready.storage, "old-1")} == parts and m["strategy"] == "imported: tests"
    assert m["grouping"]["groups_in_several_parts"] == 0
    with _Stop("invalid_split"):
        splits.import_existing(ready.storage, *ID, "old-2", {**parts, "0" * 64: "test"}, origin="tests")
    with _Stop("already_exists"):
        splits.import_existing(ready.storage, *ID, "old-1", {**parts, rows[0]["sha256"]: "test"}, origin="tests")


@pytest.mark.parametrize("bad", [{"shares": {"train": 0.9, "val": 0.2, "test": 0.1}}, {"shares": {"train": 1, "val": 0, "test": 0}}, {"seed": "1"}, {"sead": 1},
                                 {"visual_similarity": 1}, {"near_copy_bits": 40}, {"min_test_images_per_class": 0}, {"split_version": "../x"}])
def test_split_settings(bad):
    with pytest.raises(PipelineError):
        splits.config(bad)


def test_same_farm_name_in_two_sources_is_two_farms(tmp_path, farm_folder):
    other = S.make_folders(tmp_path / "other", per_class=1, start=700_000)
    with open(other / "list.csv", "w", encoding="utf-8") as f:
        f.write("path,label,farm_id\n" + "".join(f"{c}/SYNTHETIC_000.png,{c},farm-0-0\n" for c in S.CLASSES))
    d = S.declaration(farm_folder, source={"manifest": "list.csv"})
    d["sources"].append({**d["sources"][0], "source_id": "second", "path": str(other)})
    storage = S.LocalStorage(tmp_path / "w")
    datasets.register(storage, d)
    validation.validate(storage, *ID)
    assert splits.preview(storage, *ID)["grouping"]["groups"] == 81

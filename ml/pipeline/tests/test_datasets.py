"""Registration, file checks, classes, copies, origin and licence. All pictures are SYNTHETIC."""

import os
import shutil

import pytest
from PIL import Image

from ml.pipeline import datasets, validation
from ml.pipeline.common import PipelineError, sha256_file
from ml.pipeline.provenance import licence_status
from ml.pipeline.storage import DEFAULT_WORKSPACE, LocalStorage
from ml.pipeline.tests import support as S


@pytest.fixture
def data(tmp_path):
    return S.make_folders(tmp_path / "data", per_class=3)



class _Stop:
    """pytest.raises that also checks the stable code."""

    def __init__(self, code):
        self.code, self.inner = code, pytest.raises(PipelineError)

    def __enter__(self):
        self.info = self.inner.__enter__()
        return self.info

    def __exit__(self, *args):
        done = self.inner.__exit__(*args)
        assert self.info.value.code == self.code
        return done


def test_valid_dataset(tmp_path, data):
    before = {p: sha256_file(p) for p in data.rglob("*.png")}
    storage, report = S.checked(tmp_path, data)
    assert report["status"] == "VALIDATED" and report["usable_images"] == 30 and set(report["class_counts"]) == set(S.CLASSES)
    record, files = datasets.load(storage, "synthetic-test", "1")
    for field in ("dataset_id", "name", "crop", "class_labels", "version", "created_at", "image_count", "files_csv_sha256", "commercial_use"):
        assert record[field]
    source = record["sources"][0]
    assert source["storage_reference"] and source["licence_status"] == "LICENSE_PROJECT_GENERATED" and source["collection"]["geography"] == "unknown"
    assert {f["sha256"] for f in files} == set(before.values())
    assert {p: sha256_file(p) for p in data.rglob("*")if p.is_file()} == before, "originals must stay as they are"
    assert [e["status"] for e in storage.events("datasets/synthetic-test/1/events.jsonl")] == ["REGISTERED", "VALIDATING", "VALIDATED"]


def test_a_version_is_never_registered_twice(tmp_path, data):
    storage, _ = S.registered(tmp_path, data)
    with _Stop("already_exists"):
        datasets.register(storage, S.declaration(data))
    datasets.register(storage, S.declaration(data, version="2"))


def test_empty_dataset_is_rejected(tmp_path):
    (tmp_path / "data").mkdir()
    _, report = S.checked(tmp_path, tmp_path / "data")
    assert report["status"] == "REJECTED" and "no_usable_image" in S.codes(report, "error") and "empty_class_folder" in S.codes(report)


def test_missing_class_needs_a_person(tmp_path, data):
    shutil.rmtree(data / "healthy")
    _, report = S.checked(tmp_path, data)
    assert report["status"] == "REQUIRES_REVIEW" and S.codes(report, "review") == {"missing_class"}


def test_unknown_class_is_not_added(tmp_path, data):
    (data / "boll_rot").mkdir()
    S.picture(99_000).save(data / "boll_rot" / "a.png")
    _, report = S.checked(tmp_path, data)
    assert report["status"] == "REQUIRES_REVIEW" and "new_class" in S.codes(report, "review")
    assert "boll_rot" not in report["class_counts"] and report["class_mapping"]["class_names"] == S.CLASSES
    _, report = S.checked(tmp_path / "b", data, source={"class_map": {"boll_rot": "boll_rot"}})
    assert "new_class_in_class_map" in S.codes(report, "review"), "a declaration cannot add a class"


def test_class_of_the_other_crop_is_an_error(tmp_path, data):
    (data / "rosette_virus").mkdir()
    S.picture(99_000).save(data / "rosette_virus" / "a.png")
    _, report = S.checked(tmp_path, data)
    assert report["status"] == "REJECTED" and "class_of_other_crop" in S.codes(report, "error")


def test_other_spellings_of_a_class(tmp_path, data):
    (data / "Healthy Leaf").mkdir()
    (data / "BACTERIAL-blight").mkdir()
    S.picture(99_000).save(data / "Healthy Leaf" / "a.png")
    S.picture(99_001).save(data / "BACTERIAL-blight" / "a.png")
    _, report = S.checked(tmp_path, data)
    assert report["status"] == "VALIDATED" and {"several_names_for_one_class", "inconsistent_name"} <= S.codes(report, "warning")
    assert report["class_counts"]["healthy"] == report["class_counts"]["bacterial_blight"] == 4


def test_broken_and_foreign_files(tmp_path, data):
    folder = data / "healthy"
    whole = (folder / "SYNTHETIC_000.png").read_bytes()
    (folder / "cut.png").write_bytes(whole[: len(whole) // 2])
    (folder / "text.jpg").write_text("not a picture")
    (folder / "empty.png").write_bytes(b"")
    (folder / "program.py").write_text(f"open(r'{tmp_path / 'ran'}', 'w')")
    (folder / "archive.zip").write_bytes(b"PK\x03\x04")
    S.picture(99_000).save(folder / "animation.gif")
    S.picture(99_001).convert("RGB").save(folder / "really_jpeg.png", format="JPEG")
    _, report = S.checked(tmp_path, data)
    assert report["status"] == "REQUIRES_REVIEW" and S.codes(report, "review") == {"unreadable_image", "empty_file"}
    assert {"unsupported_file_type", "extension_does_not_match"} <= S.codes(report, "warning")
    assert next(f["count"] for f in report["findings"] if f["code"] == "unsupported_file_type") == 3
    assert report["usable_images"] == 31 and not (tmp_path / "ran").exists()


def test_two_picture_camera_files_are_read(tmp_path, data):
    first, second = S.picture(99_000, size=(200, 200)), S.picture(99_001, size=(200, 200))
    first.save(data / "healthy" / "phone.jpg", format="MPO", save_all=True, append_images=[second])
    _, report = S.checked(tmp_path, data)
    assert report["status"] == "VALIDATED" and report["formats"] == {"PNG": 30, "MPO": 1} and "extension_does_not_match" not in S.codes(report)


def test_size_limits(tmp_path, data):
    Image.new("RGB", (3000, 3000), (10, 90, 10)).save(data / "healthy" / "huge.png")
    storage = LocalStorage(tmp_path / "w")
    datasets.register(storage, S.declaration(data), limit={"max_pixels": 1_000_000})
    report = validation.validate(storage, "synthetic-test", "1")
    assert "too_many_pixels" in S.codes(report, "review") and report["usable_images"] == 30
    with _Stop("too_many_files"):
        datasets.register(LocalStorage(tmp_path / "x"), S.declaration(data), limit={"max_files": 5})
    with open(data / "healthy" / "large.png", "wb") as f:
        f.write(os.urandom(1_100_000))
    storage = LocalStorage(tmp_path / "y")
    datasets.register(storage, S.declaration(data), limit={"max_file_mb": 1})
    assert "file_too_large" in S.codes(validation.validate(storage, "synthetic-test", "1"), "review")


def test_quality_points_are_only_warnings(tmp_path, data):
    folder = data / "healthy"
    Image.new("RGB", (64, 64), (30, 120, 30)).save(folder / "plain.png")
    S.picture(99_000, size=(400, 60)).save(folder / "long.png")
    Image.new("RGB", (800, 800), (30, 120, 30)).save(folder / "large_plain.png")
    S.picture(99_001).convert("L").save(folder / "grey.png")
    _, report = S.checked(tmp_path, data)
    assert report["status"] == "VALIDATED"
    assert {"almost_one_colour", "possible_blur", "unusual_shape", "not_rgb", "very_small"} <= S.codes(report, "warning")
    assert any("non_leaf" in n for n in report["not_checked"])


def test_copies(tmp_path, data):
    folder = data / "healthy"
    shutil.copy(folder / "SYNTHETIC_000.png", folder / "same.png")
    S.picture(4000, 4).resize((200, 200)).save(folder / "resized.jpg")  # the class index of 'healthy' is 4
    S.picture(4001, 4).resize((90, 90)).save(data / "curl_virus" / "other_label.png")
    shutil.copy(folder / "SYNTHETIC_002.png", data / "curl_virus" / "conflict.png")
    storage, report = S.checked(tmp_path, data)
    assert {"exact_copy", "near_copy", "near_copy_with_different_label"} <= S.codes(report, "warning")
    assert report["status"] == "REQUIRES_REVIEW" and S.codes(report, "review") == {"same_photo_with_different_labels"}
    assert report["excluded_images"] == {"exact_copy": 1, "same_photo_with_different_labels": 2}


def test_every_pair_of_fingerprints_is_compared():
    hashes = [0] * 600 + [0b11111] + [0b111111]  # more than 500 equal ones: the older audit tool skips such groups
    pairs = set(validation.near_pairs(hashes, 5))
    assert len(pairs) == 600 * 599 // 2 + 600 + 1 and (0, 600) in pairs and (0, 601) not in pairs


# ---- origin and licence

@pytest.mark.parametrize("licences, synthetic, expected", [
    ([], False, "LICENSE_STATUS_UNKNOWN"), (["unknown"], False, "LICENSE_STATUS_UNKNOWN"), (["CC BY 4.0", ""], False, "LICENSE_STATUS_UNKNOWN"),
    (["CC BY 4.0"], False, "LICENSE_STATED_NOT_REVIEWED"), (["CC-BY-4.0", "cc by 4.0"], False, "LICENSE_STATED_NOT_REVIEWED"),
    (["CC BY 4.0", "CC BY-NC 4.0"], False, "LICENSE_CONFLICT"), (["CC BY-NC-ND 4.0"], False, "LICENSE_RESTRICTED"),
    (["free"], False, "LICENSE_REQUIRES_REVIEW"), (["CC BY-SA 4.0"], False, "LICENSE_REQUIRES_REVIEW"),
    (["project-generated"], True, "LICENSE_PROJECT_GENERATED"), (["project-generated"], False, "LICENSE_REQUIRES_REVIEW")])
def test_licence_status(licences, synthetic, expected):
    assert licence_status([{"where": "x", "licence": n} for n in licences], synthetic) == expected


@pytest.mark.parametrize("source, code", [
    ({"licence_statements": []}, "license_status_unknown"), ({"licence_statements": [{"where": "a", "licence": "CC BY 4.0"}, {"where": "b", "licence": "CC BY-NC 4.0"}]}, "license_conflict"),
    ({"origin": {}}, "origin_unknown"), ({"synthetic": "unknown"}, "synthetic_status_unknown")])
def test_unknown_origin_or_licence_is_never_accepted_silently(tmp_path, data, source, code):
    storage, report = S.checked(tmp_path, data, source={**S.REAL, **source})
    assert report["status"] == "REQUIRES_REVIEW" and code in S.codes(report, "review") and report["commercial_use"] == "NOT_APPROVED"
    assert datasets.load(storage, "synthetic-test", "1")[0]["commercial_use"] == "NOT_APPROVED"


def test_unknown_facts_stay_unknown(tmp_path, data):
    storage, report = S.checked(tmp_path, data, source=S.REAL)
    assert report["status"] == "VALIDATED" and {"license_stated_not_reviewed", "collection_facts_unknown"} <= S.codes(report, "warning")
    assert set(datasets.load(storage, "synthetic-test", "1")[0]["sources"][0]["collection"].values()) == {"unknown"}


def test_synthetic_and_real_photos_are_not_mixed(tmp_path, data):
    other = S.make_folders(tmp_path / "other", per_class=2, start=500_000)
    d = S.declaration(data)
    d["sources"].append({**d["sources"][0], **S.REAL, "source_id": "second", "path": str(other)})
    storage = LocalStorage(tmp_path / "w")
    datasets.register(storage, d)
    report = validation.validate(storage, "synthetic-test", "1")
    assert report["status"] == "REJECTED" and "synthetic_mixed_with_real" in S.codes(report, "error")
    datasets.register(storage, {**d, "version": "2", "allow_synthetic_with_real": True})
    assert validation.validate(storage, "synthetic-test", "2")["status"] == "VALIDATED"


# ---- untrusted input

@pytest.mark.parametrize("path", ["../secret.png", "a/../../secret.png", "/etc/x.png", "C:/x.png", "C:x.png", "\\\\server\\x.png", "photo.png:stream", "", "a\0.png"])
def test_paths_that_leave_the_folder(tmp_path, path):
    (tmp_path / "secret.png").write_bytes(b"x")
    (tmp_path / "data").mkdir()
    assert not datasets._inside(tmp_path / "data", path.replace("\\", "/"))


def test_unsafe_list_is_rejected(tmp_path):
    root = S.make_manifest(tmp_path / "data", farms=1, per_farm=1)
    S.picture(1).save(tmp_path / "secret.png")
    with open(root / "list.csv", "a", encoding="utf-8") as f:
        f.write("../secret.png,healthy,,\nphotos/none.png,healthy,,\n")
    storage, report = S.checked(tmp_path, root, source={"manifest": "list.csv"})
    assert report["status"] == "REJECTED" and "unsafe_path" in S.codes(report, "error") and "missing_file" in S.codes(report, "review")
    assert sha256_file(tmp_path / "secret.png") not in {f["sha256"] for f in datasets.load(storage, "synthetic-test", "1")[1]}
    with _Stop("unsafe_path"):
        datasets.register(LocalStorage(tmp_path / "w"), S.declaration(root, source={"manifest": "../list.csv"}))


def test_links_are_not_followed(tmp_path, data):
    outside = tmp_path / "outside"
    outside.mkdir()
    S.picture(5).save(outside / "secret.png")
    link = data / "healthy" / "link"
    if os.name == "nt":
        import _winapi
        _winapi.CreateJunction(str(outside), str(link))  # needs no special rights, unlike a symbolic link
    else:
        os.symlink(outside, link)
    storage, report = S.checked(tmp_path, data)
    assert report["status"] == "REJECTED" and "link" in S.codes(report, "error") and report["usable_images"] == 30
    assert not any("secret" in f["path"] for f in datasets.load(storage, "synthetic-test", "1")[1])
    assert not datasets._inside(data, "healthy/link/secret.png")
    with _Stop("source_not_found"):
        datasets.register(storage, S.declaration(link, version="2"))


@pytest.mark.parametrize("name", ["../x", "a/b", "a\\b", "", "A", "con", "nul.txt", "a..b", ".hidden", "x" * 65, None, 5])
def test_unsafe_names(tmp_path, data, name):
    with _Stop("invalid_name"):
        datasets.register(LocalStorage(tmp_path / "w"), {**S.declaration(data), "dataset_id": name})


def test_declaration_errors(tmp_path, data):
    storage = LocalStorage(tmp_path / "w")
    for change, code in (({"crop": "tomato"}, "unknown_crop"), ({"licence": "CC0"}, "invalid_config"), ({"submitted_by": " "}, "invalid_config"), ({"sources": []}, "invalid_config")):
        with _Stop(code):
            datasets.register(storage, {**S.declaration(data), **change})
    assert not storage.exists("datasets/synthetic-test")


def test_changed_records_and_photos_are_noticed(tmp_path, data):
    storage, _ = S.registered(tmp_path, data)
    S.picture(77).save(data / "healthy" / "SYNTHETIC_000.png")
    assert datasets.verify_files(storage, "synthetic-test", "1") == ["synthetic-pictures/healthy/SYNTHETIC_000.png"]
    report = validation.validate(storage, "synthetic-test", "1")
    assert report["status"] == "REJECTED" and "changed_after_registration" in S.codes(report, "error")
    with open(storage.local_path("datasets/synthetic-test/1/files.csv"), "a") as f:
        f.write("x\n")
    with _Stop("damaged_record"):
        datasets.load(storage, "synthetic-test", "1")


# ---- workspace

@pytest.mark.parametrize("place", ["ml/models", "ml/experiments/e4", "ai-service", "ml/pipeline", "ml/pipeline/workspace/below", "", ".."])
def test_workspace_cannot_be_a_project_folder(place):
    with _Stop("protected_location"):
        LocalStorage(DEFAULT_WORKSPACE.parents[2] / place)


def test_storage_rules(tmp_path):
    s = LocalStorage(tmp_path / "w")
    for bad in ("../x", "a/../../x", str(tmp_path / "y"), ""):
        with _Stop("path_outside_workspace"):
            s.put_json(bad, {})
    s.put_json("a/b.json", {"x": 1})
    s.put_json("a/b.json", {"x": 1})  # the same content again is harmless
    with _Stop("already_exists"):
        s.put_json("a/b.json", {"x": 2})
    assert s.get_json("a/b.json") == {"x": 1} and not list(s.root.rglob("*.tmp"))
    for i in range(3):
        s.append_event("h.jsonl", {"i": i})
    lines = s.local_path("h.jsonl").read_bytes().splitlines(keepends=True)
    for changed in ([lines[0], lines[2]], [lines[0].replace(b'"i":0', b'"i":7'), *lines[1:]], [*lines, b"{}\n"]):
        s.local_path("h.jsonl").write_bytes(b"".join(changed))
        with _Stop("history_changed"):
            s.events("h.jsonl")


# ---- review by a person

def test_dataset_review(tmp_path, data):
    storage, report = S.checked(tmp_path, data, source={**S.REAL, "licence_statements": []})
    accept = ["license_status_unknown"]
    with _Stop("no_approvers"):
        validation.review(storage, "synthetic-test", "1", "tester-data", accept, "TEST", "synthetic-test 1")
    S.name_people(storage)
    for who, points, why, confirm, code in (
            ("tester-review", accept, "TEST", "synthetic-test 1", "not_authorised"), ("tester-data", accept, "TEST", "yes", "not_confirmed"),
            ("tester-data", [], "TEST", "synthetic-test 1", "review_incomplete"), ("tester-data", accept, " ", "synthetic-test 1", "review_incomplete")):
        with _Stop(code):
            validation.review(storage, "synthetic-test", "1", who, points, why, confirm)
    done = validation.review(storage, "synthetic-test", "1", "tester-data", accept, "TEST", "synthetic-test 1")
    assert done["status"] == "VALIDATED" and done["review"]["scope"] == "research_training_only"
    assert datasets.load(storage, "synthetic-test", "1")[0]["sources"][0]["licence_status"] == "LICENSE_STATUS_UNKNOWN", "the licence stays unknown"
    with _Stop("already_reviewed"):
        validation.validate(storage, "synthetic-test", "1")


def test_submitter_and_rejected_data(tmp_path, data):
    storage, _ = S.checked(tmp_path, data, submitted_by="Test Data", source={**S.REAL, "licence_statements": []})
    S.name_people(storage)
    with _Stop("same_person"):
        validation.review(storage, "synthetic-test", "1", "tester-data", ["license_status_unknown"], "TEST", "synthetic-test 1")
    (tmp_path / "empty").mkdir()
    datasets.register(storage, S.declaration(tmp_path / "empty", version="2"))
    validation.validate(storage, "synthetic-test", "2")
    with _Stop("no_review_needed"):
        validation.review(storage, "synthetic-test", "2", "tester-data", ["no_usable_image"], "TEST", "synthetic-test 2")

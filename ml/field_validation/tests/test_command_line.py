"""The commands from the tables to the finished reports. Data, reviewers and answers are SYNTHETIC."""

import csv
import json
import shutil
import subprocess
import sys
from datetime import datetime

import pytest

from ml.evaluation.evaluate_photo_set import COLUMNS
from ml.experiments.e6_field_collection.field_dataset import write_table
from ml.field_validation import __main__ as cli
from ml.field_validation.schemas import TABLES
from ml.field_validation.tests.support import NOW, World, as_real
from ml.pipeline.common import ROOT, production_files, sha256_file
from ml.pipeline.tests.support import picture


def test_no_command_deploys_or_approves(capsys):
    commands = next(a for a in cli._parser()._actions if a.dest == "command").choices
    assert set(commands) == {"status", "gate-form", "init", "draft", "check", "knowledge", "disagreements", "photo-set", "evaluate", "sample-size", "review-sheet", "risk-evidence"}
    for word in ("deploy", "approve", "release", "enable-v2"):
        with pytest.raises(SystemExit):
            cli.main([word])
    capsys.readouterr()


def test_the_commands_on_a_test_dataset(tmp_path, capsys):
    before, data, out = production_files(), tmp_path / "data", tmp_path / "out"
    World(data).save()
    for command in ("check", "knowledge", "disagreements"):
        assert cli.main([command, "--data-dir", str(data), "--out", str(out)]) == 0
    assert cli.main(["gate-form", "--out", str(out)]) == 0
    capsys.readouterr()
    assert cli.main(["status", "--data-dir", str(data), "--gates", str(out / "approval_gates.json")]) == 0
    shown = json.loads(capsys.readouterr().out)
    assert shown["status"]["production_release"] == "BLOCKED" and shown["status"]["gujarat_field_data"] == "NONE" and shown["data"]["review_policy"] == "POLICY_NOT_APPROVED"
    assert {p.name for p in out.iterdir()} == {"problems.csv", "summary.json", "knowledge_review.csv", "knowledge_review.md", "disagreements.json", "disagreements.md", "approval_gates.json"}
    assert production_files() == before


def test_reports_stay_outside_the_dataset_and_results_need_clean_tables(tmp_path, capsys):
    world = World(tmp_path / "data")
    world.rows["observations"][0]["district"] = ""
    world.save()
    assert cli.main(["check", "--data-dir", str(world.folder), "--out", str(world.folder / "reports")]) == 1
    assert cli.main(["photo-set", "--data-dir", str(world.folder), "--out", str(tmp_path / "out")]) == 1
    assert "settle them first" in capsys.readouterr().err and not (tmp_path / "out").exists()


def test_reports_about_real_data_stay_outside_git(tmp_path, capsys):
    real, project = as_real(World(tmp_path / "data")).save(), tmp_path / "project"
    (project / ".git").mkdir(parents=True)
    assert cli.main(["check", "--data-dir", str(real.folder), "--out", str(project / "reports")]) == 1
    assert "outside Git" in capsys.readouterr().err and not (project / "reports").exists()


def test_the_command_line_accepts_no_signature(tmp_path, capsys):
    """Also a perfectly signed set of reviews approves nothing here, because the command line has no login system."""
    World(tmp_path / "data").confirm_all().save()
    assert cli.main(["check", "--data-dir", str(tmp_path / "data"), "--out", str(tmp_path / "out")]) == 0
    found = json.loads(capsys.readouterr().out)
    assert found["review_policy"] == "POLICY_NOT_APPROVED" and found["problems_by_code"]["label_not_verified"] == 6


def test_a_folder_without_tables_is_refused(tmp_path, capsys):
    assert cli.main(["status", "--data-dir", str(tmp_path)]) == 1 and "init" in capsys.readouterr().err


def test_it_runs_from_the_project_folder():
    done = subprocess.run([sys.executable, "-m", "ml.field_validation", "--help"], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0 and "No command collects data" in done.stdout


# ---- the whole way, with an invented login in place of the missing one

class _Clock(datetime):
    @classmethod
    def now(cls, tz=None):
        return NOW


@pytest.fixture
def world(tmp_path, monkeypatch):
    w = World(tmp_path / "data", label="COTTON_BACTERIAL_BLIGHT")
    for n, r in enumerate(w.rows["image_metadata"]):
        path = w.folder / r["image_relative_path"]
        path.parent.mkdir(parents=True, exist_ok=True)
        picture(9000 + n, n, (320, 320)).save(path, quality=95)
        r.update(dataset_partition="unassigned", original_sha256=sha256_file(path))
    monkeypatch.setattr(cli, "NoLogin", lambda: w.login)
    monkeypatch.setattr(cli, "datetime", _Clock)
    return w


def table(path) -> list:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def run_folder(folder, version, scored, label, **more):
    """A run of the table `scored` in the form that the evaluation tool writes. The answers are invented."""
    folder.mkdir()
    with open(folder / "predictions.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, ("photo_group", "status", "label", "confidence", "reasons"))
        writer.writeheader()
        writer.writerows({"photo_group": p["photo_id"], "status": "ACCEPTED", "label": label, "confidence": "0.93", "reasons": ""} for p in table(scored))
    (folder / "run.json").write_text(json.dumps({"run_id": f"photoset-20280109T201010Z-{version}", "version": version, "manifest_sha256": sha256_file(scored), "files_sha256": {
        f"ml\\models\\{crop}_efficientnet_b0_best.pt": f"{crop}-{version}" for crop in ("cotton", "groundnut")}, **more}), encoding="utf-8")
    return str(folder)


def test_from_the_tables_to_the_results(world, tmp_path, capsys):
    data, out = str(world.confirm_all().save().folder), tmp_path / "out"
    assert cli.main(["photo-set", "--data-dir", data, "--out", str(out)]) == 0
    photos = out / "photo_set.csv"
    assert len(table(photos)) == 12 and cli.main(["photo-set", "--data-dir", data, "--view", "leaf_lower", "--out", str(tmp_path / "lower")]) == 0 and table(tmp_path / "lower" / "photo_set.csv") == []
    runs = [run_folder(tmp_path / v, v, photos, label) for v, label in (("v1", "bacterial_blight"), ("v2", "healthy"))]
    assert cli.main(["evaluate", "--data-dir", data, "--photo-set", str(photos), "--run", runs[0], "--other-run", runs[1], "--out", str(out)]) == 0
    found = json.loads((out / "results.json").read_text(encoding="utf-8"))
    assert "TEST ROWS" in found["warning"] and found["evaluated_on"] == "2028-01-10"  # already the next day in India
    assert found["photos_known_to_the_model"] == 0 and found["left_out"] == {}
    assert found["cotton"]["what_people_see"]["right_name"]["k"] == 6 and found["cotton"]["checkpoint_sha256"] == "cotton-v1" and found["groundnut"]["result"] == "NOT_MEASURED"
    assert found["cotton"]["new_farm_claim"] == {"allowed": False, "reason": "TRAINING_FARMS_NOT_RECORDED"} and found["scenarios"]["cotton_as_groundnut"]["unsafe"]["share"] == 1
    assert found["compared_with"]["all_photos"]["difference"] == 1 and list(found["compared_with"]["classes"]) == ["cotton/bacterial_blight"]
    capsys.readouterr()
    assert cli.main(["status", "--data-dir", data, "--results", str(out / "results.json")]) == 0
    shown = json.loads(capsys.readouterr().out)["status"]
    assert (shown["gujarat_field_data"], shown["model_validation_in_gujarat"], shown["production_release"]) == ("NONE", "NOT_DONE", "BLOCKED")


@pytest.fixture
def with_wrong_photos(world, tmp_path):
    """The command `evaluate` with a second table: an animal, a chilli plant and a drawing, all invented."""
    data, out, second = str(world.confirm_all().save().folder), tmp_path / "out", tmp_path / "wrong.csv"
    assert cli.main(["photo-set", "--data-dir", data, "--out", str(out)]) == 0
    rows = [{**dict.fromkeys(COLUMNS, ""), "photo_id": name, "kind": kind, "category": what, "asked_crop": "cotton", "origin": origin, "place_id": name, "taken_on": "2027-08-01", "part": "development"}
            for name, kind, what, origin in (("A", "non_plant", "animals", "real"), ("B", "other_crop", "chilli", "real"), ("C", "non_plant", "animals", "drawing_or_screenshot"))]
    write_table(second, COLUMNS, rows)

    def evaluate(**changes):
        more = {"run_id": "photoset-20280102T100000Z-w", **changes}
        for name in ("first", "second"):
            shutil.rmtree(tmp_path / name, ignore_errors=True)
        photos = out / "photo_set.csv"
        runs = run_folder(tmp_path / "first", "v1", photos, "bacterial_blight"), run_folder(tmp_path / "second", "v1", second, "healthy", **more)
        code = cli.main(["evaluate", "--data-dir", data, "--photo-set", str(photos), "--run", runs[0], "--wrong-photos", str(second), "--wrong-photos-run", runs[1], "--out", str(out)])
        return json.loads((out / "results.json").read_text(encoding="utf-8")) if code == 0 else None
    return evaluate


def test_other_crops_and_photos_without_a_plant_are_reported_apart(with_wrong_photos):
    found = with_wrong_photos()
    apart = found["wrong_photos"]["scenarios"]
    assert [(apart[k]["photos"], apart[k]["unsafe"]["share"]) for k in ("non_leaf", "other_crop")] == [(1, 1), (1, 1)] and found["wrong_photos"]["not_real_photos_left_out"] == 1
    assert [found["scenarios"][k]["photos"] for k in ("non_leaf", "other_crop", "cotton_as_groundnut")] == [0, 0, 6]


def test_limits_must_be_older_than_the_first_run(with_wrong_photos):
    assert with_wrong_photos()["evaluated_on"] == "2028-01-02"  # the photo set was scored a week later
    assert with_wrong_photos(run_id="photoset-20280111T100000Z-w")["evaluated_on"] == "2028-01-10"
    assert with_wrong_photos(run_id="no-date")["evaluated_on"] == ""


@pytest.mark.parametrize("change,message", [({"manifest_sha256": "0" * 64}, "not the table that was scored"), ({"files_sha256": {"ml\\models\\cotton_efficientnet_b0_best.pt": "other"}}, "same model files")])
def test_a_changed_table_or_another_model_is_refused(with_wrong_photos, capsys, change, message):
    assert with_wrong_photos(**change) is None and message in capsys.readouterr().err


def test_the_second_table_needs_its_run(world, tmp_path, capsys):
    data = str(world.confirm_all().save().folder)
    assert cli.main(["evaluate", "--data-dir", data, "--photo-set", "p.csv", "--run", str(tmp_path), "--wrong-photos", "x.csv", "--out", str(tmp_path / "out")]) == 1
    assert "belong together" in capsys.readouterr().err


def test_photos_that_the_models_know_are_counted(world, tmp_path, monkeypatch):
    data, out = str(world.confirm_all().save().folder), tmp_path / "out"
    monkeypatch.setattr("ml.evaluation.evaluate_photo_set.known_photos", lambda: ({world.rows["image_metadata"][n]["original_sha256"] for n in (0, 3)}, []))
    assert cli.main(["photo-set", "--data-dir", data, "--out", str(out)]) == 0
    photos = out / "photo_set.csv"
    assert cli.main(["evaluate", "--data-dir", data, "--photo-set", str(photos), "--run", run_folder(tmp_path / "v1", "v1", photos, "healthy"), "--out", str(out)]) == 0
    assert json.loads((out / "results.json").read_text(encoding="utf-8"))["photos_known_to_the_model"] == 2


def test_the_model_must_have_scored_exactly_the_photos_that_the_experts_saw(world, tmp_path, capsys):
    data, out = str(world.confirm_all().save().folder), tmp_path / "out"
    assert cli.main(["photo-set", "--data-dir", data, "--out", str(out)]) == 0
    photos, first = out / "photo_set.csv", world.folder / world.rows["image_metadata"][0]["image_relative_path"]
    original, wanted = first.read_bytes(), table(photos)

    def evaluate(*more):
        code = cli.main(["evaluate", "--data-dir", data, "--photo-set", str(photos), "--run", str(tmp_path / "run"), *more, "--out", str(out)])
        return code, capsys.readouterr().err
    run_folder(tmp_path / "run", "v1", photos, "healthy")
    assert evaluate()[0] == 0
    picture(1, 1, (320, 320)).save(first, quality=95)  # the photo is edited after the review
    assert evaluate()[0] == 1 and cli.main(["photo-set", "--data-dir", data, "--out", str(tmp_path / "again")]) == 1 and "IMG_SYN_0001 is missing, or it is not the file" in capsys.readouterr().err
    first.write_bytes(original)
    other = run_folder(tmp_path / "other", "v2", photos, "healthy", manifest_sha256="0" * 64)
    assert "not the table that was scored" in evaluate("--other-run", other)[1]
    write_table(photos, COLUMNS, [{**r, "path": wanted[2]["path"]} if n == 0 else r for n, r in enumerate(wanted)])
    assert "not the table that was scored" in evaluate()[1]
    shutil.rmtree(tmp_path / "run")
    run_folder(tmp_path / "run", "v1", photos, "healthy")  # scored with the photo of another plant under this number
    assert "is not the photo with this number" in evaluate()[1]


def test_results_can_be_calculated_again_after_a_farmer_withdrew(world, tmp_path):
    """The rows and photos of this farm are deleted. The old run still holds their answers, but they no longer count."""
    data, out = str(world.confirm_all().save().folder), tmp_path / "out"
    assert cli.main(["photo-set", "--data-dir", data, "--out", str(out)]) == 0
    photos = out / "photo_set.csv"
    run, gone = run_folder(tmp_path / "run", "v1", photos, "healthy"), {o["observation_id"] for o in world.rows["observations"] if o["farm_id"] == "FARM_SYN_003"}
    for name in ("observations", "image_metadata", "farm_registry"):
        world.rows[name] = [r for r in world.rows[name] if r["farm_id"] != "FARM_SYN_003"]
    world.rows["expert_reviews"] = [r for r in world.rows["expert_reviews"] if r["subject_id"] not in gone]
    shutil.rmtree(world.save().folder / "raw" / "FARM_SYN_003")
    assert cli.main(["evaluate", "--data-dir", data, "--photo-set", str(photos), "--run", run, "--out", str(out)]) == 0
    found = json.loads((out / "results.json").read_text(encoding="utf-8"))
    assert found["left_out"] == {"NOT_IN_THIS_DATASET": 4} and (found["cotton"]["photos"], found["cotton"]["farm_groups"]) == (4, 2)


def test_risk_evidence_needs_a_plan_and_gives_no_level(world, tmp_path):
    (tmp_path / "plan.json").write_text("{}", encoding="utf-8")
    assert cli.main(["risk-evidence", "--data-dir", str(world.save().folder), "--plan", str(tmp_path / "plan.json"), "--out", str(tmp_path / "out")]) == 0
    found = json.loads((tmp_path / "out" / "risk_evidence.json").read_text(encoding="utf-8"))
    assert len(found) == 5 and {(r["status"], *r["reasons"], r["limit_or_risk_level"]) for r in found} == {("NOT_EVALUABLE", "PLAN_NOT_AGREED", "NEVER_DERIVED_HERE")}


def test_review_sheets_are_empty_and_never_share_a_number(world, tmp_path):
    common, sheets = ["review-sheet", "--data-dir", str(world.save().folder), "--out", str(tmp_path / "out"), "--subject", "kb_entry", "--crop", "groundnut"], []
    for person in ("EXP_REV_01", "EXP_REV_02"):
        assert cli.main([*common, "--reviewer", person]) == 0
        sheets.append(table(tmp_path / "out" / f"review_sheet_{person}.csv"))
    assert [len(s) for s in sheets] == [17 * 6] * 2 and not {r["review_id"] for r in sheets[0]} & {r["review_id"] for r in sheets[1]}
    assert not any(r["decision"] or r["explanation"] for s in sheets for r in s) and list(sheets[0][0]) == list(TABLES["expert_reviews"])
    assert cli.main([*common, "--reviewer", "../outside"]) == 1


def test_a_new_dataset_is_empty_and_drafts_wait_for_a_person(tmp_path, world, capsys):
    assert cli.main(["init", "--synthetic", "--data-dir", str(tmp_path / "new")]) == 0 and cli.main(["init", "--synthetic", "--data-dir", str(tmp_path / "new")]) == 1
    assert "Nothing was changed" in capsys.readouterr().err and table(tmp_path / "new" / "observations.csv") == []
    world.rows["observations"].clear()
    assert cli.main(["draft", "--data-dir", str(world.save().folder), "--out", str(tmp_path / "out")]) == 0
    drafts = table(tmp_path / "out" / "observations.draft.csv")
    assert len(drafts) == 6 and {d["field_id"] for d in drafts} == {""} and table(world.folder / "observations.csv") == []


def test_a_plan_for_the_number_of_farms_needs_a_source_for_every_number(tmp_path, capsys):
    values = {"expected_share": 0.9, "half_width": 0.1, "likeness": 0.1, "plants_per_farm": 10}
    path = tmp_path / "assumptions.json"
    path.write_text(json.dumps({k: {"value": v, "source": "test"} for k, v in values.items()}), encoding="utf-8")
    assert cli.main(["sample-size", "--assumptions", str(path)]) == 0 and json.loads(capsys.readouterr().out)["status"] == "PROVISIONAL"
    path.write_text(json.dumps({k: {"value": v} for k, v in values.items()}), encoding="utf-8")
    assert cli.main(["sample-size", "--assumptions", str(path)]) == 1 and "no default values" in capsys.readouterr().err

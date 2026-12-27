"""Command line. Run from the project folder: ml\\.venv\\Scripts\\python -m ml.field_validation --help

No command collects data, writes a label, approves, changes a model or deploys.
"""

import argparse
import csv
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from ml.experiments.e6_field_collection.field_dataset import TABLES as PHOTO_TABLES, inside, read_table, refuse_git, write_table
from ml.field_validation.common import INDIA, REAL, SYNTHETIC
from ml.field_validation.expert_review.identity import NoLogin
from ml.pipeline.common import CROPS, PipelineError, read_json, sha256_file


def _save(folder: Path, name: str, text: str) -> str:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(text, encoding="utf-8", newline="\n")
    return str(folder / name)


def _json(data) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m ml.field_validation", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    def add(name, text, **options):
        p = commands.add_parser(name, help=text)
        for option, kwargs in options.items():
            p.add_argument(f"--{option.replace('_', '-')}", **kwargs)

    data, out = {"type": Path, "required": True, "help": "dataset folder"}, {"type": Path, "required": True, "help": "folder for the reports, outside the dataset"}
    maybe = {"type": Path, "help": "dataset folder; leave it out to see the state without data"}
    add("status", "show the five gates and what is missing", data_dir=maybe, gates={"type": Path, "help": "filled gate form"}, results={"type": Path, "help": "results.json of 'evaluate'"})
    add("gate-form", "write an empty gate form", out=out)
    add("init", "add the five empty tables to a dataset folder", data_dir=data, synthetic={"action": "store_true", "help": "for test rows only"})
    add("draft", "prepare observations from the photo table; a person completes them", data_dir=data, out=out)
    add("check", "list every problem in the tables", data_dir=data, out=out)
    add("knowledge", "write the review record of all 38 entries", data_dir=maybe, out=out)
    add("review-sheet", "write empty review rows for one expert, with the version to be reviewed", data_dir=data, out=out, reviewer={"required": True, "help": "code of the expert, EXP_REV_.."},
        subject={"choices": ("kb_entry", "risk_rule", "environment_description"), "required": True}, crop={"choices": CROPS})
    add("disagreements", "report where experts differ", data_dir=data, out=out)
    add("photo-set", "write the table for ml/evaluation/evaluate_photo_set.py, with one photo for each observation", data_dir=data, out=out,
        view={"default": "leaf_upper", "choices": PHOTO_TABLES["image_metadata"]["photo_view"]["values"], "help": "which photo of the plant; the analysis plan uses leaf_upper"})
    add("evaluate", "results of a run on confirmed photos", data_dir=data, photo_set={"type": Path, "required": True, "help": "the table that was scored, written by 'photo-set'"},
        run={"type": Path, "required": True, "help": "run folder with predictions.csv and run.json"}, other_run={"type": Path, "help": "a second model on the same table"},
        wrong_photos={"type": Path, "help": "table of evaluate_photo_set.py with other crops and photos without a plant"}, wrong_photos_run={"type": Path, "help": "the run of this table"}, out=out)
    add("risk-evidence", "compare sensor histories of fields with and without a confirmed disease; needs an agreed plan (JSON)", data_dir=data, plan={"type": Path, "required": True}, out=out)
    add("sample-size", "plan the number of farms from typed-in assumptions (JSON)", assumptions={"type": Path, "required": True})
    return parser


def _first_day(run_ids: list) -> str:
    """The Indian date of the oldest run. Limits must be older than every result that they are used for. Empty if one date is unknown."""
    found = [re.search(r"-(\d{8}T\d{6})Z-", name) for name in run_ids]
    return min(datetime.strptime(f"{m[1]}+0000", "%Y%m%dT%H%M%S%z") for m in found).astimezone(INDIA).date().isoformat() if all(found) else ""


def _scored(table: Path, run: Path) -> tuple:
    """(run.json, rows of the table, answers). The run must have used exactly this table."""
    info = read_json(run / "run.json")
    if info["manifest_sha256"] != sha256_file(table):
        raise PipelineError("table_changed", f"{table.name} is not the table that was scored in {info['run_id']}.")
    return info, read_table(table)[1], read_table(run / "predictions.csv")[1]


def _wrong_photos(table: Path, run: Path, tested: dict) -> dict:
    """Other crops and photos without a plant come from the older photo tool. Its table does not say where a photo was taken, so its results stay apart."""
    from ml.field_validation.analysis import cases, scenarios

    info, rows, predictions = _scored(table, run)
    if info["files_sha256"] != tested:
        raise PipelineError("another_model", "Both runs must use exactly the same model files and settings.")
    real = {r["photo_id"] for r in rows if r["origin"] == "real"}
    found = [c for c in cases.from_photo_set(rows, predictions) if c["photo_id"] in real]
    return {"note": "No field observations. The table does not say where a photo was taken.", "run": info["run_id"], "table_sha256": info["manifest_sha256"],
            "not_real_photos_left_out": len(rows) - len(real), "scenarios": scenarios.report(found)}


def _evaluate(i, photo_set: Path, run: Path, other: Path = None, table: Path = None, table_run: Path = None) -> dict:
    from ml.evaluation.evaluate_photo_set import known_photos
    from ml.field_validation.analysis import cases, independence, performance, scenarios, statistics

    if bool(table) != bool(table_run):
        raise PipelineError("option_missing", "--wrong-photos and --wrong-photos-run belong together.")
    info, rows, predictions = _scored(photo_set, run)
    cases.scored_files(i.dataset, rows, photo_set.parent)
    found, left = cases.from_dataset(i.dataset, i.decisions, predictions)
    known, used = known_photos()[0], {c["photo_id"].partition("__")[0] for c in found}
    out = {"data_origin": i.dataset.origin, "run": info["run_id"], "version": info["version"], "evaluated_on": _first_day([read_json(r / "run.json")["run_id"] for r in (run, other, table_run) if r]),
           "table_sha256": info["manifest_sha256"], "predictions_sha256": sha256_file(run / "predictions.csv"), "left_out": left,
           "photos_known_to_the_model": sum(r["original_sha256"] in known for r in i.dataset.photos["image_metadata"] if r["image_id"] in used), "scenarios": scenarios.report(found)}
    for crop in CROPS:
        judged = [c for c in found if c["crop"] == c["asked_crop"] == crop and not c["not_judged"]]
        out[crop] = performance.evaluate(found, crop) if judged else {"result": "NOT_MEASURED"}
        out[crop]["checkpoint_sha256"] = next((v for k, v in info["files_sha256"].items() if k.endswith(".pt") and f"{crop}_" in k), "")
        out[crop]["new_farm_claim"] = independence.new_farm_claim(independence.training_farms(info["version"].upper(), crop), {c["farm_id"] for c in judged})
    if other:
        second, _, answers = _scored(photo_set, other)
        out["compared_with"] = {"run": second["run_id"], **statistics.compare_models(found, cases.from_dataset(i.dataset, i.decisions, answers)[0])}
    if table:
        out["wrong_photos"] = _wrong_photos(table, table_run, info["files_sha256"])
    if i.dataset.origin != REAL:
        out["warning"] = "TEST ROWS. This result says nothing about the model."
    return out


def _run(a) -> str:
    from ml.field_validation.analysis import cases, sample_size
    from ml.field_validation.collection import dataset
    from ml.field_validation.expert_review import disagreement, knowledge, policy, records
    from ml.field_validation.expert_review.materials import RISK_RULES
    from ml.field_validation.reports import gates, readiness
    from ml.field_validation.schemas import TABLES
    from ml.field_validation.validation import environment

    now, login, data_dir, out = datetime.now(timezone.utc), NoLogin(), getattr(a, "data_dir", None), getattr(a, "out", None)
    if a.command == "sample-size":
        return _json(sample_size.plan(read_json(a.assumptions)))
    if a.command == "init":
        dataset.init(data_dir, SYNTHETIC if a.synthetic else REAL)
        return f"Empty tables written to {data_dir}. No observation was created."
    if a.command == "gate-form":
        return _save(out, "approval_gates.json", _json(gates.form()))
    i = readiness.Inspection(data_dir, login, now)
    if out and data_dir:
        if inside(out, data_dir):
            raise PipelineError("report_inside_data", "Keep the reports outside the dataset folder.")
        if i.dataset.origin == REAL:
            refuse_git(out)  # reports name farms, plants and reviewers by code
    if a.command == "status":
        form, results = read_json(a.gates) if a.gates else gates.form(), read_json(a.results) if a.results else {}
        found = gates.evaluate(form, readiness.facts(i, results, form["subject"]), results, login, now)
        return _json({"status": readiness.statuses(i, found, results), **({"data": i.summary()} if data_dir else {}), **found})
    if a.command == "draft":
        rows = dataset.draft(i.dataset)
        out.mkdir(parents=True, exist_ok=True)
        write_table(out / "observations.draft.csv", TABLES["observations"], rows)
        return f"{len(rows)} drafts in {out}. Fill in the empty cells by hand, then add the rows to observations.csv."
    if a.command == "check":
        out.mkdir(parents=True, exist_ok=True)
        write_table(out / "problems.csv", ("code", "where", "detail"), i.problems)
        _save(out, "summary.json", _json(i.summary()))
        return _json(i.summary())
    if a.command == "knowledge":
        rows = i.knowledge()
        out.mkdir(parents=True, exist_ok=True)
        with open(out / "knowledge_review.csv", "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        _save(out, "knowledge_review.md", "\n\n".join(knowledge.markdown(rows, crop) for crop in CROPS) + "\n")
        return f"{len(rows)} review records in {out}"
    if a.command == "disagreements":
        found = disagreement.report(i.states, {o["observation_id"]: o["farm_group_id"] for o in i.dataset["observations"]})
        _save(out, "disagreements.json", _json(found))
        return _save(out, "disagreements.md", disagreement.markdown(found))
    if a.command == "review-sheet":
        if not re.fullmatch(TABLES["reviewers"]["reviewer_id"]["pattern"], a.reviewer):
            raise PipelineError("unknown_reviewer", f"'{a.reviewer}' is not a reviewer code such as EXP_REV_01.")
        subjects = [s for s, m in i.materials.items() if s[0] == a.subject and a.crop in (None, m["crop"])]
        taken = sum(r["reviewer_id"] == a.reviewer for r in i.dataset["expert_reviews"])
        rows = records.sheet(subjects, a.reviewer, i.policy.needed or policy.load_proposals()["categories_needed"], i.materials, taken, "SYN" if i.dataset.origin == SYNTHETIC else "GJ")
        out.mkdir(parents=True, exist_ok=True)
        write_table(out / f"review_sheet_{a.reviewer}.csv", TABLES["expert_reviews"], rows)
        return f"{len(rows)} open questions about {len(subjects)} subjects in {out}. The expert fills in the answers."
    if i.problems:
        raise PipelineError("tables_have_problems", f"{len(i.problems)} problems. Run 'check' and settle them first.")
    if a.command == "photo-set":
        out.mkdir(parents=True, exist_ok=True)
        rows, left = cases.photo_set(i.dataset, i.decisions, out, a.view)
        write_table(out / "photo_set.csv", cases.COLUMNS, rows)
        return f"{len(rows)} rows in {out / 'photo_set.csv'}, left out: {left}"
    if a.command == "risk-evidence":
        plan = read_json(a.plan)
        return _save(out, "risk_evidence.json", _json([environment.rule_evidence(r, i.dataset, i.usable, i.decisions, plan) for r in RISK_RULES.RULES.values()]))
    return _save(out, "results.json", _json(_evaluate(i, a.photo_set, a.run, a.other_run, a.wrong_photos, a.wrong_photos_run)))


def main(argv=None) -> int:
    a = _parser().parse_args(argv)
    try:
        print(_run(a))
    except (PipelineError, SystemExit) as exc:
        print(f"Stopped ({getattr(exc, 'code', 'refused')}): {exc}" if isinstance(exc, PipelineError) else f"Stopped: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

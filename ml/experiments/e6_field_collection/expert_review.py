"""Prepare blinded review packages for experts, then compare the returned answers.

    python expert_review.py blind      --data-dir ... --package-dir ... --key-dir ...
    python expert_review.py blind-list --cases cases.csv --root . --package-dir ... --key-dir ...
    python expert_review.py compare    --package-dir ... --key-dir ... --report-dir ... [--predictions model_predictions.csv]

Experts receive only their own reviewer folder. The key folder links case codes to plants and must never be sent to them.
"""

import argparse
import json
import random
import re
import secrets
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

sys.path.insert(0, str(Path(__file__).parent))
from field_dataset import (SCHEMA, SECOND_REVIEW_SHARE, TABLES, _INDEX, check, inside, label_error, read_table,  # noqa: E402
                           refuse_git, write_table)

CONTEXT = ["crop_type", "collection_date", "growth_stage", "days_after_sowing", "variety", "recent_sprays"]
ANSWERS = ["expert_id", "crop_seen", "label", "confidence", "other_possible_labels", "reasoning", "severity", "lab_test_needed",
           "photo_good_enough", "reviewed_on", "comments"]
CROPS_SEEN = ("cotton", "groundnut", "other", "cannot_tell")
SHEET = ["case_id", "photos", *CONTEXT, *ANSWERS]
KEY = ["reviewer", "case_id", "subject", "plant_id", "visit_id", "image_id", "file", "crop_type"]
PREDICTIONS = ["image_id", "model_version", "predicted_class", "confidence", "low_confidence", "gate_status"]


def _package(subjects: dict, package_dir: Path, key_dir: Path, rng: random.Random, second_share=SECOND_REVIEW_SHARE, hide=()) -> dict:
    """subjects: name -> (context, [(image_id, plant_id, visit_id, source file)])"""
    for d in (package_dir, key_dir):
        refuse_git(d)
        if d.exists() and any(d.iterdir()):
            raise SystemExit(f"{d} is not empty. Nothing was changed.")
    if inside(key_dir, package_dir) or inside(package_dir, key_dir):
        raise SystemExit("Keep the key folder and the package folder apart, so the key cannot be sent by mistake.")
    if not subjects:
        raise SystemExit("No photo is ready for review.")
    key_dir.mkdir(parents=True, exist_ok=True)
    names, key = sorted(subjects), []
    by_crop = defaultdict(list)
    for n in names:
        by_crop[subjects[n][0]["crop_type"]].append(n)
    second = [n for group in by_crop.values() for n in rng.sample(group, -(-len(group) * int(second_share * 100) // 100))]
    for reviewer, chosen in (("reviewer_1", list(names)), ("reviewer_2", second)):
        folder, sheet = package_dir / reviewer, []
        (folder / "photos").mkdir(parents=True)
        rng.shuffle(chosen)
        for name in chosen:
            context, photos = subjects[name]
            case = f"CASE-{secrets.token_hex(4).upper()}"
            files = []
            for n, (image_id, plant, visit, source) in enumerate(photos, 1):
                file = f"{case}_{n}.jpg"
                with Image.open(source) as im:  # a new copy, so camera data and the old file name are left behind
                    Image.fromarray(np.asarray(ImageOps.exif_transpose(im).convert("RGB"))).save(folder / "photos" / file, quality=95)
                files.append(file)
                key.append({"reviewer": reviewer, "case_id": case, "subject": name, "plant_id": plant, "visit_id": visit,
                            "image_id": image_id, "file": file, "crop_type": context["crop_type"]})
            sheet.append({"case_id": case, "photos": "; ".join(files), **{k: v for k, v in context.items() if k not in hide}})
        write_table(folder / "review_sheet.csv", SHEET, sheet)
    write_table(key_dir / "case_key.csv", KEY, key)
    return {"reviewer_1_cases": len(names), "reviewer_2_cases": len(second)}


def blind(data_dir: Path, package_dir: Path, key_dir: Path, rng=None, today=None, second_share=SECOND_REVIEW_SHARE) -> dict:
    if inside(package_dir, data_dir) or inside(key_dir, data_dir):
        raise SystemExit("Keep the review folders outside the dataset folder.")
    report = check(data_dir, Path(str(key_dir) + "_check"), today=today)
    bad = {e["where"].split(":", 1)[1] for e in report["errors"] if e["where"].startswith("image_metadata:")}
    _, rows = read_table(data_dir / "image_metadata.csv")
    subjects = {}
    for r in rows:
        if r["image_id"] in bad or r["expert_review_status"] != "pending" or r["crop_type"] not in ("cotton", "groundnut"):
            continue
        name = f"{r['plant_id']}|{r['visit_id']}"
        subjects.setdefault(name, ({k: r[k] for k in CONTEXT}, []))[1].append(
            (r["image_id"], r["plant_id"], r["visit_id"], data_dir / r["image_relative_path"]))
    return {**_package(subjects, package_dir, key_dir, rng or random.SystemRandom(), second_share), "photos_left_out_with_errors": len(bad)}


def blind_list(cases: Path, root: Path, package_dir: Path, key_dir: Path, rng=None) -> dict:
    """For a plain list of photos with case_id, crop and image_path. Both experts see every photo, and the crop is not given away."""
    _, rows = read_table(cases)
    subjects = {r["case_id"]: ({"crop_type": r["crop"]}, [(r["case_id"], "", "", root / r["image_path"].replace("\\", "/"))]) for r in rows}
    return _package(subjects, package_dir, key_dir, rng or random.SystemRandom(), second_share=1, hide=("crop_type",))


def kappa(pairs: list):
    """Cohen's kappa. None when chance agreement is already complete or there is nothing to compare."""
    if not pairs:
        return None
    n, a, b = len(pairs), Counter(x for x, _ in pairs), Counter(y for _, y in pairs)
    chance = sum(a[k] * b[k] for k in a) / n ** 2
    return None if chance == 1 else round((sum(x == y for x, y in pairs) / n - chance) / (1 - chance), 3)


def _match(crop: str, predicted: str, label: str) -> str:
    mapping = _INDEX["model_class_map"].get(crop, {}).get(predicted)
    if not predicted or mapping is None:
        return "no_prediction"
    if mapping.get("diagnosis_status"):
        return "disputed_class"
    if label in ("mixed", "other", "unknown_unresolved", "unusable_photo"):
        return "not_comparable"
    known = {d for m in _INDEX["model_class_map"][crop].values() if not m.get("diagnosis_status") for d in m["disease_ids"]} | {"healthy"}
    if label not in known:
        return "disease_not_in_model"
    return "yes" if label == "healthy" == predicted or label in mapping["disease_ids"] else "no"


def compare(package_dir: Path, key_dir: Path, report_dir: Path, predictions: Path = None) -> dict:
    _, key = read_table(key_dir / "case_key.csv")
    subject_of = {(k["reviewer"], k["case_id"]): k for k in key}
    answers, problems, people = defaultdict(dict), [], defaultdict(set)
    for reviewer in ("reviewer_1", "reviewer_2"):
        _, sheet = read_table(package_dir / reviewer / "review_sheet.csv")
        for r in sheet:
            where, k = f"{reviewer}:{r['case_id']}", subject_of.get((reviewer, r["case_id"]))
            if k is None:
                problems.append({"case": where, "problem": "unknown case code"})
                continue
            if not any(r.get(a) for a in ANSWERS):
                continue
            problem = [f"{c} is empty" for c in ("expert_id", "crop_seen", "label", "confidence", "reasoning", "reviewed_on") if not r[c]]
            if r["crop_seen"] and r["crop_seen"] not in CROPS_SEEN:
                problem.append(f"crop_seen must be one of {', '.join(CROPS_SEEN)}")
            elif r["crop_seen"] in ("cotton", "groundnut", "other") and r["crop_seen"] != k["crop_type"]:
                problem.append(f"the expert sees another crop ({r['crop_seen']}); check the photo's record")
            for name in [r["label"], *re.split(r"[;,\s]+", r["other_possible_labels"])]:
                if name and label_error(name, k["crop_type"], collector=False):
                    problem.append(label_error(name, k["crop_type"], collector=False))
            if r["confidence"] and r["confidence"] not in ("high", "medium", "low"):
                problem.append("confidence must be high, medium or low")
            if r["expert_id"] and not re.fullmatch(TABLES["expert_registry"]["expert_id"]["pattern"], r["expert_id"]):
                problem.append("expert_id must be a code such as EXP_REV_01, never a name")
            if problem:
                problems.append({"case": where, "problem": "; ".join(problem)})
                continue
            people[reviewer].add(r["expert_id"])
            answers[k["subject"]][reviewer] = r
    if people["reviewer_1"] & people["reviewer_2"]:
        raise SystemExit("The same expert filled in both sheets. The second opinion must come from another person.")

    images, wanted = defaultdict(list), {k["subject"] for k in key if k["reviewer"] == "reviewer_2"}
    for k in key:
        if k["reviewer"] == "reviewer_1":
            images[k["subject"]].append(k)
    status, disagreements, proposed, pairs = [], [], [], []
    for subject, ks in sorted(images.items()):
        one, two = answers[subject].get("reviewer_1"), answers[subject].get("reviewer_2")
        both = bool(one and two)
        if both:
            pairs.append((one["label"], two["label"]))
        differ = both and one["label"] != two["label"]
        state = "awaiting_first_review" if not one else "awaiting_second_review" if subject in wanted and not two else \
            "disagreement" if differ else "needs_second_opinion" if one["confidence"] == "low" and not two else \
            "awaiting_laboratory" if one["label"] in SCHEMA["lab_required"] else "ready_to_confirm"
        status.append({"subject": subject, "case_id": ks[0]["case_id"], "crop_type": ks[0]["crop_type"], "review_status": state})
        if differ:
            disagreements.append({"plant_id": ks[0]["plant_id"] or subject, "visit_id": ks[0]["visit_id"], "expert_a": one["expert_id"], "label_a": one["label"],
                                  "expert_b": two["expert_id"], "label_b": two["label"], "status": "open",
                                  "reasoning_a": one["reasoning"], "reasoning_b": two["reasoning"]})
        for k in ks if one else ():
            proposed.append({"image_id": k["image_id"], "review_status": state, "expert_confirmed_label": one["label"] if state == "ready_to_confirm" else "",
                             "first_label": one["label"], "expert_id": one["expert_id"], "expert_label_date": one["reviewed_on"], "expert_confidence": one["confidence"],
                             "second_expert_id": two["expert_id"] if two else "", "second_expert_label": two["label"] if two else ""})
    comparison = []
    if predictions:
        header, rows = read_table(predictions)
        if header != PREDICTIONS:
            raise SystemExit(f"{predictions} must have the columns {PREDICTIONS}")
        settled = {s["subject"]: s["review_status"] for s in status}
        subject = {k["image_id"]: k for k in key if k["reviewer"] == "reviewer_1"}
        for p in rows:
            k = subject.get(p["image_id"])
            # A prediction stays hidden until the experts are done, so it cannot influence them.
            if k and settled[k["subject"]] in ("ready_to_confirm", "awaiting_laboratory"):
                label = answers[k["subject"]]["reviewer_1"]["label"]
                comparison.append({**p, "case_id": k["case_id"], "crop_type": k["crop_type"], "expert_label": label,
                                   "review_status": settled[k["subject"]], "model_agrees": _match(k["crop_type"], p["predicted_class"], label)})
    report_dir.mkdir(parents=True, exist_ok=True)
    write_table(report_dir / "review_status.csv", ["subject", "case_id", "crop_type", "review_status"], status)
    write_table(report_dir / "expert_disagreements.csv", TABLES["expert_disagreements"], disagreements)
    write_table(report_dir / "proposed_labels.csv", ["image_id", "review_status", "expert_confirmed_label", "first_label", "expert_id", "expert_label_date",
                                                     "expert_confidence", "second_expert_id", "second_expert_label"], proposed)
    write_table(report_dir / "answer_problems.csv", ["case", "problem"], problems)
    write_table(report_dir / "model_comparison.csv", [*PREDICTIONS, "case_id", "crop_type", "expert_label", "review_status", "model_agrees"], comparison)
    summary = {"cases": len(images), "review_status": dict(Counter(s["review_status"] for s in status)), "answer_problems": len(problems),
               "double_reviewed": len(pairs), "experts_agree": sum(a == b for a, b in pairs), "cohen_kappa": kappa(pairs),
               "model_agrees": dict(Counter(c["model_agrees"] for c in comparison))}
    (report_dir / "review_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["blind", "blind-list", "compare"])
    for name in ("--data-dir", "--package-dir", "--key-dir", "--report-dir", "--cases", "--root", "--predictions"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--second-review-of-all", action="store_true", help="blind: both experts see every plant, as in the pilot")
    a = parser.parse_args()
    need = {"blind": ["data_dir"], "blind-list": ["cases", "root"], "compare": ["report_dir"]}[a.command]
    for name in [*need, "package_dir", "key_dir"]:
        if getattr(a, name) is None:
            parser.error(f"--{name.replace('_', '-')} is needed")
    result = blind(a.data_dir, a.package_dir, a.key_dir, second_share=1 if a.second_review_of_all else SECOND_REVIEW_SHARE) if a.command == "blind" else \
        blind_list(a.cases, a.root, a.package_dir, a.key_dir) if a.command == "blind-list" else \
        compare(a.package_dir, a.key_dir, a.report_dir, a.predictions)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

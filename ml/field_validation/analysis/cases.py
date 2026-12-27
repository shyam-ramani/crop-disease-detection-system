"""One case: one photo, asked for one crop, with what experts confirmed and what the model answered."""

import os
from collections import Counter

from ml.evaluation.evaluate_photo_set import COLUMNS
from ml.experiments.e6_field_collection.field_dataset import _INDEX, DISEASES
from ml.field_validation.common import REAL, items
from ml.field_validation.expert_review.records import CONFLICT
from ml.field_validation.validation.observations import confirmed
from ml.pipeline.common import CROPS, PipelineError, sha256_file

CLASS_MAP = _INDEX["model_class_map"]
SHOWN = "ACCEPTED"  # the only status with which the service shows a name
UNDECIDED = (CONFLICT, "INSUFFICIENT_INFORMATION")
ATTRIBUTES = {"device": "camera_type", "lighting": "lighting_condition", "background": "background_type", "growth_stage": "growth_stage", "severity": "severity"}
_WARNINGS = {"BLURRY", "TOO_DARK", "OVEREXPOSED"}


def truth_class(crop: str, condition: str) -> tuple:
    """(model class, ""), or ("", why the model cannot be judged on this condition)."""
    if condition == "healthy":
        return "healthy", ""
    if condition not in DISEASES:
        return "", "NO_SINGLE_KNOWN_CONDITION"
    found = [(name, m) for name, m in CLASS_MAP.get(crop, {}).items() if condition in m["disease_ids"] and m["status"] != "combined_class"]
    if not found:
        return "", "NOT_A_MODEL_CLASS"
    return ("", "CLASS_IDENTITY_DISPUTED") if found[0][1].get("diagnosis_status") else (found[0][0], "")


def agrees(crop: str, truth: str, label: str) -> bool:
    """Is the answer right? The combined leaf spot class is a right, less exact, name for early and for late leaf spot."""
    classes = CLASS_MAP.get(crop, {})
    if not truth or label not in classes:
        return False
    return label == truth or (classes[label]["status"] == "combined_class" and set(classes[truth]["disease_ids"]) <= set(classes[label]["disease_ids"]) and truth != "healthy")


def _with_answer(case: dict, p: dict) -> dict:
    """`right` is never true for an unconfirmed label or for a photo of another crop."""
    return {**case, "status": p["status"], "shown": p["status"] == SHOWN, "label": p["label"], "confidence": float(p["confidence"]) if p["confidence"] else None,
            "warned": bool(_WARNINGS & set(p["reasons"].split("|"))),
            "right": case["verified"] and case["asked_crop"] == case["crop"] and agrees(case["crop"], case["truth"], p["label"])}


def from_dataset(dataset, decisions: dict, predictions: list) -> tuple:
    """(cases, what was left out). `predictions` are rows of predictions.csv; photo_group is IMG_..__crop, as in the exported photo set."""
    images, by_image, cases, left = {i["image_id"]: i for i in dataset.photos["image_metadata"]}, {}, [], Counter()
    for o in dataset["observations"]:
        for image_id in items(o["image_ids"]):
            by_image[image_id] = o
    for p in predictions:
        image_id, _, asked = p["photo_group"].partition("__")
        o, image = by_image.get(image_id), images.get(image_id)
        if o is None or image is None or asked not in CROPS:
            left["NOT_IN_THIS_DATASET"] += 1
            continue
        decision = decisions["observation", o["observation_id"]]
        verified = confirmed(o, decision)
        truth, why = truth_class(o["crop"], o["condition_label"])
        cases.append(_with_answer({
            "photo_id": p["photo_group"], "observation_id": o["observation_id"], "crop": o["crop"], "asked_crop": asked, "condition": o["condition_label"],
            "entries": [o["condition_label"]] if o["condition_label"] in DISEASES else [], "truth": truth if verified else "", "not_judged": why if verified else "LABEL_NOT_VERIFIED",
            "verified": verified, "experts_undecided": decision["state"] in UNDECIDED, "plant": True,
            "poor": image["image_quality_status"] == "rejected", "farm_group": o["farm_group_id"], "farm_id": o["farm_id"], "plant_id": o["plant_id"], "visit_id": o["visit_id"],
            "district": o["district"], "month": o["observed_on"][:7], "part": image["dataset_partition"], **{k: image[c] or "not recorded" for k, c in ATTRIBUTES.items()}}, p))
    if len({c["photo_id"] for c in cases}) != len(cases):
        raise PipelineError("photo_twice", "A photo has two answers for the same crop. Use one run only.")
    return cases, dict(left)


def from_photo_set(rows: list, predictions: list) -> list:
    """Cases of a table of ml/evaluation/evaluate_photo_set.py, such as photos without a plant. Two people confirmed every photo there."""
    answers, cases = {p["photo_group"]: p for p in predictions}, []
    if set(answers) != {r["photo_id"] for r in rows}:
        raise PipelineError("photos_differ", "The run and the table do not hold the same photos.")
    for r in rows:
        same, known = r["kind"] == "right_crop", CLASS_MAP[r["asked_crop"]].get(r["true_label"], {})
        judged = same and known and not known.get("diagnosis_status")
        cases.append(_with_answer({
            "photo_id": r["photo_id"], "observation_id": "", "crop": r["asked_crop"] if same else r["category"], "asked_crop": r["asked_crop"], "condition": r["true_label"],
            "entries": known.get("disease_ids", []) if same else [], "truth": r["true_label"] if judged else "", "not_judged": "" if judged else "NOT_A_MODEL_CLASS",
            "verified": True, "experts_undecided": r["category"] == "experts_undecided", "plant": r["kind"] != "non_plant", "poor": r["judged_quality"] == "poor",
            "farm_group": r["place_id"], "farm_id": "", "plant_id": "", "visit_id": "", "district": "not recorded", "month": r["taken_on"][:7], "part": r["part"],
            **dict.fromkeys(ATTRIBUTES, "not recorded"), "device": r["device"]}, answers[r["photo_id"]]))
    return cases


def same_file(dataset, image: dict) -> None:
    """The experts approved exactly this file. A photo that was brightened, cropped or exchanged later is another photo."""
    path = dataset.folder / image["image_relative_path"]
    if not path.is_file() or sha256_file(path) != image["original_sha256"]:
        raise PipelineError("photo_changed", f"{image['image_id']} is missing, or it is not the file that the photo table lists.")


def scored_files(dataset, rows: list, folder) -> None:
    """Does each row of a scored table still lead to the photo of its number? Photos that were deleted since, for example after a withdrawal, are left out later."""
    images = {i["image_id"]: i for i in dataset.photos["image_metadata"]}
    where = lambda *parts: os.path.normcase(os.path.abspath(os.path.join(*parts)))  # noqa: E731
    for r in rows:
        image = images.get(r["photo_id"].partition("__")[0])
        if image and where(folder, r["path"]) != where(dataset.folder, image["image_relative_path"]):
            raise PipelineError("another_photo", f"{r['photo_id']} in the scored table is not the photo with this number in the dataset.")
        if image:
            same_file(dataset, image)


def photo_set(dataset, decisions: dict, folder, view: str = "leaf_upper") -> tuple:
    """(rows for evaluate_photo_set.py, what was left out). One photo for each observation, because more photos of a plant are not more evidence.

    Only confirmed labels go out, and photos on which at least two experts could not decide. Each photo is asked once for its own crop and once for the other one.
    """
    images, rows, left = {i["image_id"]: i for i in dataset.photos["image_metadata"]}, [], Counter()
    for o in dataset["observations"]:
        decision = decisions["observation", o["observation_id"]]
        undecided = decision["state"] in UNDECIDED and len(decision["reviewers"]) > 1
        if o["crop"] not in CROPS or not (undecided or confirmed(o, decision)):
            left["CROP_NOT_COVERED" if o["crop"] not in CROPS else "LABEL_NOT_VERIFIED"] += 1
            continue
        chosen = sorted(i for i in items(o["image_ids"]) if images[i]["photo_view"] == view)[:1]
        if not chosen:
            left["NO_PHOTO_OF_THIS_VIEW"] += 1
        first, second, *_ = decision["reviewers"] + ["", ""]
        truth, why = truth_class(o["crop"], o["condition_label"])
        for image_id in chosen:
            i, open_label = images[image_id], undecided or why == "CLASS_IDENTITY_DISPUTED"
            poor = i["image_quality_status"] == "rejected"
            same_file(dataset, i)
            for asked in CROPS:
                same = asked == o["crop"]
                rows.append({**dict.fromkeys(COLUMNS, ""), "photo_id": f"{image_id}__{asked}", "path": os.path.relpath(dataset.folder / i["image_relative_path"], folder).replace("\\", "/"),
                             "kind": "right_crop" if same else "other_crop", "category": o["crop"] if not same else "experts_undecided" if undecided else (why or truth).lower(),
                             "asked_crop": asked, "origin": "real" if dataset.origin == REAL else "software_made", "source_id": o["farm_group_id"], "place_id": o["farm_group_id"],
                             "device": i["camera_type"], "taken_by": i["collector_id"], "taken_on": i["collection_date"], "permission": i["image_permission"],
                             "part": "locked" if i["dataset_partition"] in ("test", "field_holdout") else "development", "label_by_1": first, "label_by_2": second,
                             "shows_a_plant": "yes", "judged_quality": "poor" if poor else {"usable": "good"}.get(i["image_quality_status"], ""), "problem": "other" if poor else "",
                             "true_label": "" if not same or open_label else truth or o["condition_label"].lower()})
    return rows, dict(left)

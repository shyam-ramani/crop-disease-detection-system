"""Measure a candidate and the frozen V1 on the same test photos. The method and the formulas are those of ml.v3_candidate.evaluate.

Temperature and rejection limits come from the tuning photos only. The gates were fixed before training. Accuracy alone can never pass:
the gates must cover new collections, single classes, unknown diseases, a wrongly chosen crop, and the comparison with V1.
"""

import io

import numpy as np
from PIL import Image, ImageOps

from ml.cloud import engine, stream, x3
from ml.pipeline import comparison, evaluation, preprocessing
from ml.pipeline.common import CROPS, SERVICE_REGISTRY, PipelineError, read_json, sha256_file
from ml.pipeline.validation import near_pairs
from ml.v3_candidate import evaluate as v3

NEEDED = ("summary.unseen_macro_f1", "summary.unseen_lowest_class_recall", "summary.unknown_accepted", "summary.wrong_crop_accepted",
          "summary.high_confidence_precision",
          "summary.unseen_ece", "baselines.V1.lowest_class_recall_difference", "baselines.V1.unseen_macro_f1_difference", "baselines.V1.more_wrong_names_at_most")
SURE = 0.90


def check_gates(data: dict) -> list:
    gates = comparison.check_gates(data)
    missing = set(NEEDED) - {g["metric"] for g in gates}
    open_ones = [g["id"] for g in gates if g["threshold"] is None or not g["agreed_by"] or not g["agreed_on"]]
    if missing or open_ones:
        raise PipelineError("gates_not_agreed", f"All limits must be agreed before training. Without a limit: {open_ones}. Not covered: {sorted(missing)}.")
    return gates


class Joint(v3.V3):
    """One model for both crops, without a class for other plants. The chosen crop decides which outputs count."""

    def __init__(self, classes: list) -> None:
        super().__init__()
        crops = [c.split("/")[0] for c in classes]
        if crops != sorted(crops, key=CROPS.index) or set(crops) != set(CROPS):
            raise PipelineError("classes_not_supported", "The classes must be all cotton classes, then all groundnut classes.")
        n = crops.count(CROPS[0])
        self.names = {CROPS[0]: [c.split("/")[1] for c in classes[:n]], CROPS[1]: [c.split("/")[1] for c in classes[n:]]}
        self.part = {CROPS[0]: slice(0, n), CROPS[1]: slice(n, len(classes))}


def load_candidate(path, sha256: str, classes: list, device):
    if sha256_file(path) != sha256:
        raise PipelineError("artifact_changed", "The model file does not match its checksum.")
    import torch
    prepared = torch.load(path, map_location="cpu", weights_only=True).get("preparation") or {}
    if prepared.get("id") != x3.PREPROCESSING or prepared.get("fingerprint") != x3.fingerprint():
        raise PipelineError("preprocessing_differs", "This computer prepares photos differently from the one that trained the model. Use the same versions of Pillow and NumPy.")
    model, names, _ = evaluation.load_model(path, device)
    if names != classes:
        raise PipelineError("classes_differ", "The model has another class list.")
    return model


def independent(tests: list, learned: list) -> tuple:
    """Test photos that the candidate cannot know from training, and how many were left out as look-alikes."""
    known, sources = {r["sha256"] for r in learned}, {r["source_id"] for r in learned}
    if any(str(r["augmented"]) == "1" for r in tests) or len({r["sha256"] for r in tests}) != len(tests):
        raise PipelineError("test_photos_not_independent", "Copies and artificially changed photos are not evidence.")
    if known & {r["sha256"] for r in tests} or any(r["part"] == "unseen_test" and r["source_id"] in sources for r in tests):
        raise PipelineError("leakage", "A test photo, or a collection that should be new, was used in training.")
    n = len(learned)
    alike = {j - n for i, j in near_pairs([r["dhash"] for r in learned] + [r["dhash"] for r in tests]) if i < n <= j}
    return [r for i, r in enumerate(tests) if i not in alike], len(alike)


def _logits(models: dict, reader, rows, device, threads) -> dict:
    """Every photo is read once. The candidate and V1 each get their own preparation."""
    import torch
    squash = preprocessing.transform(preprocessing.SQUASH)

    def both(data, _):
        with Image.open(io.BytesIO(data)) as im:
            old = squash(ImageOps.exif_transpose(im).convert("RGB")).numpy()
        return np.stack([x3.for_model(data), old])
    out = {k: [] for k in models}
    with torch.no_grad():
        for x, _ in stream.batches(reader, rows, list(range(len(rows))), 32, both, threads):
            for k, m in models.items():
                out[k].append(m(torch.from_numpy(np.ascontiguousarray(x[:, 0 if k == "joint" else 1])).to(device)).float().cpu().numpy())
    return {k: np.concatenate(v) for k, v in out.items()}


def _jobs(rows: list, names: dict) -> dict:
    """What each system is asked. A photo with a disease that the system knows is no stranger to it."""
    known = lambda part: [(i, r["crop"]) for i, r in enumerate(rows) if r["part"] == part and r["label"].split("/")[1] in names[r["crop"]]]  # noqa: E731
    other = {CROPS[0]: CROPS[1], CROPS[1]: CROPS[0]}
    return {"familiar": ("known", known("familiar_test")), "unseen": ("known", known("unseen_test")),
            "unknown": ("stranger", [(i, r["crop"]) for i, r in enumerate(rows) if r["part"] == "unknown_test" and r["label"].split("/")[-1] not in names.get(r["crop"], ())]),
            "wrong_crop": ("stranger", [(i, other[c]) for p in ("familiar_test", "unseen_test") for i, c in known(p)]),
            "other_plants": ("stranger", [(i, c) for i, r in enumerate(rows) if r["part"] == "other_crop_test" for c in CROPS]),
            "no_leaf": ("stranger", [(i, c) for i, r in enumerate(rows) if r["part"] == "non_leaf_test" for c in CROPS])}


def _by_set(result: dict) -> dict:
    out = {}
    for key, value in result.items():
        name, crop = key.split(" | asked as ")
        out.setdefault(name, {})[crop] = value
    return out


def _over_crops(results: dict, name: str, field: str, pick):
    """The weaker crop counts. A crop without photos leaves the value open, and an open value passes no gate."""
    values = [results.get(name, {}).get(c, {}).get(field) for c in CROPS]
    return None if None in values else pick(values)


def _surest(system, z, rows, jobs) -> dict:
    """How often a very sure and accepted name on a photo of a new collection is right."""
    right = total = 0
    for crop in CROPS:
        k = np.array([i for i, c in jobs if c == crop], int)
        if len(k):
            s = {n: v[k] for n, v in system.scores(z, crop).items()}
            sure = system.accept(s, crop) & (s["confidence"] >= SURE)
            y = np.array([system.names[crop].index(rows[i]["label"].split("/")[1]) for i in k])
            right, total = right + int((sure & (s["pred"] == y)).sum()), total + int(sure.sum())
    return {"photos": total, "precision": round(right / total, 4) if total else None}


def run(model_file, sha256: str, classes: list, learned: list, read_val, tests: list, read_tests, gates: list, device: str = "auto", threads: int = 4) -> dict:
    """`learned` and `tests` are rows of the validation reports of the training and the evaluation dataset."""
    device = engine.pick_device(device)
    val = [r for r in learned if r["part"] == "val"]
    if {r["crop"] for r in val} != set(CROPS):
        raise PipelineError("no_tuning_photos", "The rejection limits need tuning photos of both crops.")
    tests, alike = independent(tests, learned)
    models = {"joint": load_candidate(model_file, sha256, classes, device)}
    registry, v1_learned = read_json(SERVICE_REGISTRY)["models"], set()
    for crop in CROPS:
        base = comparison.baseline("V1", crop)
        if sha256_file(base["checkpoint"]) != base["checkpoint_sha256"]:
            raise PipelineError("baseline_changed", "The V1 checkpoint does not match its record.")
        models[crop], v1_learned = evaluation.load_model(base["checkpoint"], device)[0], v1_learned | comparison.learned_checksums(base["learned_photos"])

    short = lambda rows: [{**r, "label": r["label"].split("/")[-1], "source": r["source_id"], "source_group": r["group_id"]} for r in rows]  # noqa: E731
    ours, theirs = Joint(classes), v3.V1(registry)
    zv = {"joint": engine.outputs(models["joint"], read_val, val, device, threads)}
    for crop in CROPS:
        k = [i for i, r in enumerate(val) if r["crop"] == crop]
        if not (ours.scores(zv, crop)["pred"][k] == [ours.names[crop].index(val[i]["label"].split("/")[1]) for i in k]).any():
            return {"summary": {}, "reason": f"No tuning photo of {crop} was named correctly, so no limits can be set. The test photos were not opened.",
                    "gates": comparison.evaluate_gates(gates, {}), "passed": False}
    ours.t = evaluation.fit_temperature(zv["joint"], [classes.index(r["label"]) for r in val])
    v3.tune(ours, zv, short(val), range(len(val)))

    z = _logits(models, read_tests, tests, device, threads)
    jobs = _jobs(tests, ours.names)
    found, _ = v3.measure(ours, z, short(tests), jobs)
    candidate = _by_set(found)

    # V1 is asked only about photos that it never learned from, and both models about the same ones
    fair = {n: (kind, [(i, c) for i, c in todo if tests[i]["sha256"] not in v1_learned]) for n, (kind, todo) in _jobs(tests, theirs.names).items()}
    asked = {n: set(todo) for n, (_, todo) in jobs.items()}
    fair = {n: (kind, [j for j in todo if j in asked[n]]) for n, (kind, todo) in fair.items()}
    base_found, base_flags = v3.measure(theirs, z, short(tests), fair)
    same_found, same_flags = v3.measure(ours, z, short(tests), fair)
    v1, same, more = _by_set(base_found), _by_set(same_found), {}
    for key, flag in same_flags.items():
        if "#" not in key and flag.size:
            name, crop = key.split(" | asked as ")
            groups = [f"{tests[i]['source_id']} {tests[i]['group_id']}" for i, c in fair[name][1] if c == crop]
            more[key] = {"difference": round(float(flag.mean() - base_flags[key].mean()), 4), "interval_95": v3.interval(flag, base_flags[key], groups), "groups": len(set(groups))}
    unseen_v1 = {c: len([1 for _, cc in fair["unseen"][1] if cc == c]) == len([1 for _, cc in jobs["unseen"][1] if cc == c]) for c in CROPS}
    difference = [same["unseen"][c]["macro_f1"] - v1["unseen"][c]["macro_f1"] if c in same.get("unseen", {}) else None for c in CROPS]
    recall = lambda found, c: {k: p["recall"] for k, p in found.get("unseen", {}).get(c, {}).get("per_class", {}).items()}  # noqa: E731
    per_class = {f"{c}/{k}": round(value - recall(v1, c)[k], 4) for c in CROPS for k, value in recall(same, c).items()}
    upper = [more.get(f"unseen | asked as {c}", {}).get("interval_95", [None, None])[1] for c in CROPS]

    sure = _surest(ours, z, tests, jobs["unseen"][1])
    recalls = [p["recall"] for c in CROPS for p in candidate.get("unseen", {}).get(c, {}).get("per_class", {}).values()]
    results = {
        "summary": {"unseen_macro_f1": _over_crops(candidate, "unseen", "macro_f1", min), "unseen_accuracy": _over_crops(candidate, "unseen", "accuracy", min),
                    "unseen_lowest_class_recall": min(recalls) if recalls else None, "familiar_macro_f1": _over_crops(candidate, "familiar", "macro_f1", min),
                    "unknown_accepted": _over_crops(candidate, "unknown", "false_acceptance", max), "wrong_crop_accepted": _over_crops(candidate, "wrong_crop", "false_acceptance", max),
                    "unseen_ece": _over_crops(candidate, "unseen", "ece", max), "high_confidence_precision": sure["precision"]},
        "candidate": candidate, "temperature": ours.t, "limits": ours.limits, "sure_names": sure,
        "classes_without_unseen_photos": sorted(set(classes) - {tests[i]["label"] for i, _ in jobs["unseen"][1]}),
        "baselines": {"V1": {"comparison": comparison.COMPATIBLE if all(unseen_v1.values()) and None not in difference else comparison.SUBSET, "result": v1, "candidate_on_same_photos": same,
                             "wrong_names": more, "unseen_macro_f1_difference": None if None in difference else round(min(difference), 4),
                             "recall_difference_per_class": per_class, "lowest_class_recall_difference": min(per_class.values()) if per_class else None,
                             "more_wrong_names_at_most": None if None in upper else max(upper), "note": "V1 as released, on photos that V1 never learned from"}},
        "photos": {"used": len(tests), "left_out_as_look_alikes": alike, "independent_groups": len({(r["source_id"], r["group_id"]) for r in tests})},
        "limits_of_this_test": "Research photos, not Gujarat fields. For each summary value the weaker crop counts."}
    results["gates"] = comparison.evaluate_gates(gates, results)
    results["passed"] = all(g["status"] == "PASS" for g in results["gates"])
    return results

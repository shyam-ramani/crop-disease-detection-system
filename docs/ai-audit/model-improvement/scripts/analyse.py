"""Turn the raw scores of run_models.py into the tables of the reports. No model is run here.

    ml/.venv/Scripts/python.exe docs/ai-audit/model-improvement/scripts/analyse.py

Writes ../metrics: metrics.json (everything), summary.csv (one line per model and photo group), per_class.csv, confusion.csv, sensitivity.csv,
predictions.csv (one line per photo, chosen crop and model) and cases.csv (examples per failure type). Labels are those of the publishers, never checked by an expert.
"""

import csv
import json
import os
import sys
from collections import Counter, defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
METRICS = os.path.join(HERE, "..", "metrics")
sys.path.insert(0, ROOT)
from ml.v3_candidate.evaluate import V3, softmax  # noqa: E402

CROPS = ("cotton", "groundnut")
KENYA, COSEV, SIX, ZENODO = "groundnut_zenodo_17053222", "cotton_cosev", "cotton_agml_6hm6pc3y43", "cotton_zenodo_17011709"
V1_SOURCES = ("mendeley_sar_cld_2024", "mendeley_cotton_ripon", "groundnut_mendeley_10361", "groundnut_mendeley_1720")  # V1 learned from these only
MODELS = ("V1", "V3 X2", "V3 X0", "V3 X1", "ResNet18 (unused)")


def load_json(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return json.load(f)


REGISTRY = load_json("ai-service", "model_registry.json")["models"]
QUALITY = load_json("ml", "experiments", "e5b2", "inference_artifacts", "configs", "quality_gate_e5b1_config.json")
V3_LIMITS = load_json("ml", "v3_candidate", "results", "evaluation.json")["limits"]


def poor_photo(quality, crop):
    sharp, light = quality[:, 0], quality[:, 1]
    return (sharp < QUALITY["blur_min_by_crop"][crop]) | (light < QUALITY["luma_min"]) | (light > QUALITY["luma_max"])


def v1_answers(z, crop, quality, temperature=None):
    """Class names, probabilities and final status by the rules of ai-service/app/core/decision.py."""
    names, limit = REGISTRY[crop]["class_names"], REGISTRY[crop]["low_confidence_threshold"]
    p = np.round(softmax(z, temperature or REGISTRY[crop]["temperature"]), 4)
    top = np.sort(p, 1)[:, ::-1]
    low = top[:, 0] < limit
    status = np.where(low & (top[:, 0] + top[:, 1] >= limit), "AMBIGUOUS", np.where(low, "LOW_CONFIDENCE", np.where(poor_photo(quality, crop), "REVIEW_REQUIRED", "ACCEPTED"))).astype(object)
    if "rosette_virus" in names:
        status[p.argmax(1) == names.index("rosette_virus")] = "REVIEW_REQUIRED"
    return names, p, status


def v3_answers(z, crop, experiment):
    """V3 has no service. Its test rules give a name or hold back; the reason is the first rule that failed."""
    system = V3()
    system.t, system.limits = V3_LIMITS[f"V3 {experiment}"]["temperature"], V3_LIMITS[f"V3 {experiment}"]["limits"]
    s, lim = system.scores({"joint": z.astype(np.float64)}, crop), system.limits[crop]
    status = np.where(s["crop_share"] < lim["crop_share"], "HELD: crop not sure", np.where(s["energy"] < lim["energy"], "HELD: unfamiliar",
                      np.where(s["confidence"] < lim["confidence"], "HELD: low confidence", "ACCEPTED"))).astype(object)
    assert ((status == "ACCEPTED") == system.accept(s, crop)).all()
    return system.names[crop], s["p"], status


def answers(model, raw, crop, pick, quality):
    if model == "V1":
        return v1_answers(raw[f"v1_{crop}"][pick], crop, quality[pick])
    if model.startswith("ResNet"):  # no temperature was ever fitted for it
        return v1_answers(raw[f"resnet18_{crop}"][pick], crop, quality[pick], 1.0)
    return v3_answers(raw[f"v3_{model[3:].lower()}"][pick], crop, model[3:])


def share(a, b):
    return round(float(a) / float(b), 4) if b else None


def wilson(k, n):
    if not n:
        return None
    p, z = k / n, 1.96
    mid, half = (p + z * z / 2 / n) / (1 + z * z / n), z * np.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n)
    return [max(0.0, round(float(mid - half), 4)), min(1.0, round(float(mid + half), 4))]


def calibration(top, right):
    where = np.minimum((top * 10).astype(int), 9)
    buckets = [("below 0.50", top < 0.5), ("0.50 to 0.70", (top >= 0.5) & (top < 0.7)), ("0.70 to 0.90", (top >= 0.7) & (top < 0.9)),
               ("0.90 to 0.99", (top >= 0.9) & (top < 0.99)), ("0.99 and more", top >= 0.99)]
    return {"ece": round(float(sum((where == b).mean() * abs(top[where == b].mean() - right[where == b].mean()) for b in range(10) if (where == b).any())), 4),
            "mean_confidence": round(float(top.mean()), 4), "accuracy": round(float(right.mean()), 4),
            "buckets": {n: {"photos": int(m.sum()), "right": int(right[m].sum()), "accuracy": share(right[m].sum(), m.sum())} for n, m in buckets}}


def known(names, p, status, labels, sources):
    """Photos whose label the model can name."""
    y = np.array([names.index(x) for x in labels])
    top, pred, ok = np.sort(p, 1)[:, ::-1], p.argmax(1), status == "ACCEPTED"
    right, n = pred == y, len(y)
    cm = np.zeros((len(names), len(names)), int)
    np.add.at(cm, (y, pred), 1)
    hit, count, said = np.diag(cm), cm.sum(1), cm.sum(0)
    rec, pre = hit / np.maximum(count, 1), hit / np.maximum(said, 1)
    f1, there = 2 * hit / np.maximum(count + said, 1), count > 0
    held = Counter(status[~ok].tolist())
    return {"photos": n, "right": int(right.sum()), "wrong": int((~right).sum()), "accuracy": share(right.sum(), n), "accuracy_95": wilson(int(right.sum()), n),
            "top2_right": int((np.argsort(-p, 1)[:, :2] == y[:, None]).any(1).sum()), "top3_right": int((np.argsort(-p, 1)[:, :3] == y[:, None]).any(1).sum()),
            "accepted": int(ok.sum()), "accepted_right": int((ok & right).sum()), "accepted_wrong": int((ok & ~right).sum()), "right_but_held": int((~ok & right).sum()),
            "held_by_status": dict(held), "review_required": held.get("REVIEW_REQUIRED", 0), "unknown": held.get("HELD: unfamiliar", 0),
            "wrong_among_accepted": share((ok & ~right).sum(), ok.sum()), "false_acceptance_rate": share((ok & ~right).sum(), (~right).sum()),
            "false_rejection_rate": share((~ok & right).sum(), right.sum()),
            "macro_precision": round(float(pre[there].mean()), 4), "macro_recall": round(float(rec[there].mean()), 4), "macro_f1": round(float(f1[there].mean()), 4),
            "classes_with_photos": int(there.sum()), "median_top": np.round(np.median(top[:, :3], 0), 4).tolist(), "median_margin": round(float(np.median(top[:, 0] - top[:, 1])), 4),
            "median_confidence_right_wrong": [round(float(np.median(top[m, 0])), 4) if m.any() else None for m in (right, ~right)],
            "brier": round(float(((p - np.eye(len(names))[y]) ** 2).sum(1).mean()), 4), "calibration": calibration(top[:, 0], right),
            "per_class": {names[i]: {"photos": int(count[i]), "recall": round(float(rec[i]), 4), "recall_95": wilson(int(hit[i]), int(count[i])),
                                     "precision": round(float(pre[i]), 4) if said[i] else None, "f1": round(float(f1[i]), 4), "accepted_right": int((ok & right & (y == i)).sum()),
                                     "accepted_wrong": int((ok & ~right & (y == i)).sum())} for i in np.flatnonzero(there)},
            "confusion": {"classes": names, "rows_are_labels": cm.tolist()},
            "by_source": {s: {"photos": int((sources == s).sum()), "right": int(right[sources == s].sum()), "accepted_right": int((ok & right & (sources == s)).sum()),
                              "accepted_wrong": int((ok & ~right & (sources == s)).sum())} for s in sorted(set(sources))}}


def stranger(names, p, status):
    """Photos for which every name of the model is wrong."""
    ok, top = status == "ACCEPTED", p.max(1)
    return {"photos": len(ok), "named_wrongly": int(ok.sum()), "wrong_crop_or_unknown_acceptance": share(ok.sum(), len(ok)), "acceptance_95": wilson(int(ok.sum()), len(ok)),
            "held_by_status": dict(Counter(status[~ok].tolist())), "names": dict(Counter(np.array(names)[p.argmax(1)][ok].tolist()).most_common(5)),
            "median_confidence": round(float(np.median(top)), 4), "confidence_of_90_or_more": int((top >= 0.9).sum())}


def groups(rows, crop):
    """name: (kind, test). Kind 'names' means the label says only part of the truth."""
    other = "groundnut" if crop == "cotton" else "cotton"
    mine = lambda r: r["crop"] == crop  # noqa: E731
    names = set(REGISTRY[crop]["class_names"]) & set(V3.names[crop])
    new = (("Pakistan (CoSEV)", COSEV), ("6hm6pc3y43", SIX)) if crop == "cotton" else (("Kenya", KENYA),)
    out = {"known sources": ("known", lambda r: mine(r) and r["split"] == "test_seen_source"),
           "known sources, complete V1 test set": ("known", lambda r: mine(r) and r["old_split"] == "test" and r["source"] in V1_SOURCES)}
    for name, source in new:
        out[f"new source {name}, common test photos"] = ("known", lambda r, s=source: r["source"] == s and r["split"] in ("holdout_new_source", "external_test"))
        if source != SIX:
            out[f"new source {name}, all photos (V1 only)"] = ("known", lambda r, s=source: r["source"] == s and r["split"] in ("train", "val", "holdout_new_source") and r["label"] in names)
    if crop == "cotton":
        out["new source, healthy leaves (Zenodo 17011709)"] = ("known", lambda r: r["source"] == ZENODO and r["label"] == "healthy")
        out["two conditions on one leaf (CoSEV)"] = ("names", lambda r: r["split"] == "two_condition_test")
    out["unknown disease"] = ("stranger", lambda r: mine(r) and r["split"] == "unknown_test" and r["label"] != "rosette_virus")
    fresh = lambda r: r["split"] in ("holdout_new_source", "unknown_test") or (r["split"] == "external_test" and r["source"] == SIX)  # noqa: E731
    out |= {f"{other} leaf, known sources": ("stranger", lambda r: r["crop"] == other and r["split"] == "test_seen_source"),
            f"{other} leaf, new sources": ("stranger", lambda r: r["crop"] == other and fresh(r)),
            "tomato leaf": ("stranger", lambda r: r["split"] == "other_crop_test" and r["crop"] == "tomato"),
            "chilli leaf": ("stranger", lambda r: r["split"] == "other_crop_test" and r["crop"] == "chilli"),
            "leaves of mixed crops (PlantDoc)": ("stranger", lambda r: r["split"] == "other_crop_test" and r["crop"] == "mixed"),
            "wheat leaf": ("stranger", lambda r: r["split"] == "other_crop_test" and r["crop"] == "wheat"),
            "no crop leaf": ("stranger", lambda r: r["split"] == "non_leaf_test")}
    return out


def write(name, header, lines):
    with open(os.path.join(METRICS, name), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(lines)


def manifest():
    with open(os.path.join(ROOT, "ml", "v3_candidate", "data", "dataset_manifest.csv"), encoding="utf-8") as f:
        return {r["image_id"]: r for r in csv.DictReader(f)}


def seen_by(model, r):
    """Did this model learn or tune from the photo?"""
    if model.startswith("V3"):
        return r["split"] in ("train", "val") and r["in_x2" if model == "V3 X2" else "in_x0_x1"] == "1"
    return r["old_split"] in ("train", "val") and r["source"] in V1_SOURCES


def evaluate(out):
    raw, table = dict(np.load(os.path.join(METRICS, "raw_base.npz"))), manifest()
    rows = [table[i] for i in raw["ids"]]
    quality, summary, classes, confusion = raw["quality"], [], [], []
    predictions = []
    for crop in CROPS:
        for group, (kind, test) in groups(rows, crop).items():
            pick = np.array([i for i, r in enumerate(rows) if test(r)])
            for model in MODELS:
                if "(V1 only)" in group and model.startswith("V3") or "complete V1" in group and model.startswith("V3"):
                    continue
                assert not any(seen_by(model, rows[i]) for i in pick), (model, group)
                names, p, status = answers(model, raw, crop, pick, quality)
                labels, sources = [rows[i]["label"] for i in pick], np.array([rows[i]["source"] for i in pick])
                res = known(names, p, status, labels, sources) if kind == "known" else stranger(names, p, status)
                if kind == "names":
                    res = {"photos": len(pick), "named": res["named_wrongly"], "names": res["names"], "held_by_status": res["held_by_status"]}
                out["results"].setdefault(crop, {}).setdefault(group, {})[model] = res
                if kind == "known":
                    summary.append([crop, group, model, *(res[k] for k in ("photos", "right", "wrong", "accuracy", "macro_precision", "macro_recall", "macro_f1", "accepted", "accepted_right",
                                    "accepted_wrong", "right_but_held", "review_required", "unknown", "false_acceptance_rate", "false_rejection_rate", "brier")), res["calibration"]["ece"], ""])
                    classes += [[crop, group, model, c, *(v[k] for k in ("photos", "precision", "recall", "f1", "accepted_right", "accepted_wrong"))] for c, v in res["per_class"].items()]
                    confusion += [[crop, group, model, a, b, int(n)] for a, line in zip(names, res["confusion"]["rows_are_labels"]) for b, n in zip(names, line) if n]
                else:
                    summary.append([crop, group, model, len(pick), *[""] * 6, res.get("named_wrongly", res.get("named")), *[""] * 9, res.get("wrong_crop_or_unknown_acceptance", "")])
                if model in MODELS[:2] and "complete V1" not in group:
                    for k, i in enumerate(pick):
                        order = np.argsort(-p[k])[:3]
                        can = kind == "known"
                        hit = can and names[order[0]] == labels[k]
                        line = [rows[i]["image_id"], group, rows[i]["source"], rows[i]["crop"], labels[k], crop, model, *(x for j in order for x in (names[j], round(float(p[k, j]), 4))),
                                round(float(p[k, order[0]] - p[k, order[1]]), 4), status[k], round(float(quality[i, 0]), 1), round(float(quality[i, 1]), 1),
                                "not judged" if kind == "names" else ("accepted, " if status[k] == "ACCEPTED" else "held back, ") + ("right" if hit else "wrong" if can else "no name can be right")]
                        predictions.append(line)
    write("summary.csv", ["chosen_crop", "photos_of", "model", "photos", "right", "wrong", "accuracy", "macro_precision", "macro_recall", "macro_f1", "accepted", "accepted_right", "accepted_wrong",
                          "right_but_held", "review_required", "unknown", "false_acceptance_rate", "false_rejection_rate", "brier", "ece", "wrong_acceptance"], summary)
    write("per_class.csv", ["crop", "photos_of", "model", "class", "photos", "precision", "recall", "f1", "accepted_right", "accepted_wrong"], classes)
    write("confusion.csv", ["crop", "photos_of", "model", "label", "predicted", "photos"], confusion)
    head = ["sample_id", "photos_of", "source", "actual_crop", "publisher_label", "chosen_crop", "model", "top1", "top1_confidence", "top2", "top2_confidence", "top3", "top3_confidence",
            "margin", "status", "sharpness", "light", "outcome"]
    write("predictions.csv", head, predictions)
    cases(predictions, head)
    shortcuts(out, raw, rows)
    doubtful(out, raw, rows)
    crop_check(out, raw, rows)
    separation(out, raw, rows)
    return raw, rows


def cases(predictions, head):
    """The five surest wrong names of each failure type, and how often the type occurs."""
    kinds = {"disease confusion, known sources": lambda r: r[1] == "known sources" and r[-1] == "accepted, wrong", "new source, wrong name": lambda r: "common" in r[1] and r[-1] == "accepted, wrong",
             "unknown disease named": lambda r: r[1] == "unknown disease" and r[14] == "ACCEPTED", "tomato named": lambda r: r[1] == "tomato leaf" and r[14] == "ACCEPTED",
             "other crop named": lambda r: "leaf, " in r[1] and r[14] == "ACCEPTED" and r[17].endswith("can be right"), "photo without a crop leaf named": lambda r: r[1] == "no crop leaf" and r[14] == "ACCEPTED",
             "right but held back, new source": lambda r: "common" in r[1] and r[-1] == "held back, right"}
    lines = []
    for kind, test in kinds.items():
        for crop in CROPS:
            for model in MODELS[:2]:
                found = sorted((r for r in predictions if r[5] == crop and r[6] == model and test(r)), key=lambda r: (-r[8], r[0]))
                lines += [[kind, len(found), *r, "reproduced, publisher label only" if "right" in r[-1] and "can be" not in r[-1] or "wrong" in r[-1] else "reproduced"] for r in found[:5]]
    write("cases.csv", ["failure_type", "photos_of_this_type", *head, "result"], lines)


def shortcuts(out, raw, rows):
    """Do the models ever confuse classes across the two old training sources? And which source do its names for new places come from?"""
    seen = defaultdict(lambda: defaultdict(set))
    for r in manifest().values():
        if r["old_split"] == "train" and r["source"] in V1_SOURCES:
            seen[r["crop"]][r["label"]].add(r["source"])
    for crop in CROPS:
        res = {}
        for model in MODELS:
            pick = np.array([i for i, r in enumerate(rows) if r["crop"] == crop and r["split"] == "test_seen_source"])
            names, p, _ = answers(model, raw, crop, pick, raw["quality"])
            said = [names[k] for k in p.argmax(1)]
            res[model] = {"photos": len(pick), "wrong_answers": sum(s != rows[i]["label"] for i, s in zip(pick, said)),
                          "answers_with_a_class_that_this_source_does_not_contain": sum(rows[i]["source"] not in seen[crop][s] for i, s in zip(pick, said))}
            if crop == "groundnut":  # the same diseases, split in one collection and joined in the other
                split, joined = ("early_leaf_spot", "late_leaf_spot"), "leaf_spot_combined"
                res[model] |= {"early_or_late_photos": sum(rows[i]["label"] in split for i in pick), "of_these_called_combined": sum(rows[i]["label"] in split and s == joined for i, s in zip(pick, said)),
                               "combined_photos": sum(rows[i]["label"] == joined for i in pick), "of_these_called_early_or_late": sum(rows[i]["label"] == joined and s in split for i, s in zip(pick, said))}
        for name, source in (("CoSEV", COSEV), ("6hm6pc3y43", SIX), ("Kenya", KENYA)):
            pick = np.array([i for i, r in enumerate(rows) if r["crop"] == crop and r["source"] == source and r["split"] in ("train", "val", "holdout_new_source", "external_test")])
            if len(pick):
                p = answers("V1", raw, crop, pick, raw["quality"])[1]
                res[f"answers for {name}, by training source of the class"] = dict(Counter(" and ".join(sorted(seen[crop][names[k]])) for k in p.argmax(1)))
        out["shortcuts"][crop] = res


def doubtful(out, raw, rows):
    """Known sources: V1 and V3 agree with each other (0.70 or more) and disagree with the publisher. For an expert to look at; not proof of a wrong label."""
    lines = []
    for crop in CROPS:
        pick = np.array([i for i, r in enumerate(rows) if r["crop"] == crop and r["split"] in ("test_seen_source", "holdout_new_source", "external_test") and r["label"] in REGISTRY[crop]["class_names"]])
        a, pa, _ = answers("V1", raw, crop, pick, raw["quality"])
        b, pb, _ = answers("V3 X2", raw, crop, pick, raw["quality"])
        for k, i in enumerate(pick):
            x, y = a[pa[k].argmax()], b[pb[k].argmax()]
            if x == y != rows[i]["label"] and min(pa[k].max(), pb[k].max()) >= 0.7:
                lines.append([rows[i]["image_id"], crop, rows[i]["source"], rows[i]["label"], x, round(float(pa[k].max()), 4), round(float(pb[k].max()), 4)])
    write("labels_to_check.csv", ["sample_id", "crop", "source", "publisher_label", "both_models_say", "v1_confidence", "v3_confidence"], lines)
    out["labels_to_check"] = {c: dict(Counter(f"{r[3]} -> {r[4]}" for r in lines if r[1] == c).most_common()) for c in CROPS}


def crop_check(out, raw, rows):
    """V2's crop check on its own: does it recognise the crop of leaves that were never used to train it? Only the photos without a possible overlap are 'new places'."""
    names, g = [str(n) for n in raw["gate_classes"]], raw["gate"]
    order = np.sort(g, 1)[:, ::-1]
    sure = (order[:, 0] >= raw["gate_margin"][0]) & (order[:, 0] - order[:, 1] >= raw["gate_margin"][1])
    said = np.array(names)[g.argmax(1)]
    sets = {"cotton, known collections (partly learned by the check)": ("cotton_leaf", lambda r: r["split"] == "test_seen_source" and r["crop"] == "cotton"),
            "groundnut, known collections (partly learned by the check)": ("groundnut_leaf", lambda r: r["split"] == "test_seen_source" and r["crop"] == "groundnut"),
            "cotton, CoSEV": ("cotton_leaf", lambda r: r["source"] == COSEV), "cotton, 6hm6pc3y43": ("cotton_leaf", lambda r: r["source"] == SIX and r["split"] != "review"),
            "cotton, Zenodo 17011709": ("cotton_leaf", lambda r: r["source"] == ZENODO and r["split"] == "external_test"), "groundnut, Kenya": ("groundnut_leaf", lambda r: r["source"] == KENYA),
            "tomato, collections known to the check": ("other_crop_leaf", lambda r: r["split"] == "other_crop_test" and r["crop"] == "tomato"),
            "no crop leaf (partly learned by the check)": ("non_plant", lambda r: r["split"] == "non_leaf_test")}
    for name, (want, test) in sets.items():
        k = np.array([test(r) for r in rows])
        out["v2_crop_check"][name] = {"photos": int(k.sum()), "best_answer_right": int((said[k] == want).sum()), "right_and_sure": int(((said == want) & sure & k).sum()),
                                      "answers": dict(Counter(said[k].tolist()).most_common())}


def separation(out, raw, rows):
    """How well does the confidence separate known diseases of new sources from strangers? 0.5 is chance, 1.0 is perfect."""
    from sklearn.metrics import roc_auc_score
    for crop in CROPS:
        g = groups(rows, crop)
        good = [i for i, r in enumerate(rows) for n, (k, t) in g.items() if "common" in n and t(r)]
        for bad_name in ("unknown disease", "tomato leaf"):
            bad = [i for i, r in enumerate(rows) if g[bad_name][1](r)]
            for model in ("V1", "V3 X2"):
                pick = np.array(good + bad)
                p = answers(model, raw, crop, pick, raw["quality"])[1].max(1)
                if model == "V3 X2":
                    s = V3()
                    s.t = V3_LIMITS[model]["temperature"]
                    p = s.scores({"joint": raw["v3_x2"][pick].astype(np.float64)}, crop)["rank"]
                out["separation_auroc"][f"{crop}: known disease of new sources against {bad_name}, {model}"] = round(float(roc_auc_score([1] * len(good) + [0] * len(bad), p)), 3)


def sensitivity(out):
    path = os.path.join(METRICS, "raw_variants.npz")
    if not os.path.exists(path):
        return
    raw, table = dict(np.load(path)), manifest()
    rows, names = [table[i] for i in raw["ids"]], [str(n) for n in raw["names"]]
    damage_from = names.index("blur, light")
    lines = []
    for crop in CROPS:
        sets = {"known sources": lambda r: r["crop"] == crop and r["split"] == "test_seen_source", "new sources": lambda r: r["crop"] == crop and r["split"] != "test_seen_source",
                "tomato leaf": lambda r: r["crop"] == "tomato"}
        for group, test in sets.items():
            pick = np.array([i for i, r in enumerate(rows) if test(r)])
            for model in ("V1", "V3 X2"):
                got = {}
                for v, name in enumerate(names):
                    q = raw["quality"][pick, min(v, raw["quality"].shape[1] - 1)] if v < raw["quality"].shape[1] else raw["quality"][pick, 0]
                    q = np.where(np.isnan(q), raw["quality"][pick, 0], q)
                    z = raw[f"v1_{crop}" if model == "V1" else "v3_x2"][pick, v]
                    cls, p, status = v1_answers(z, crop, q) if model == "V1" else v3_answers(z, crop, "X2")
                    ok, said = status == "ACCEPTED", p.argmax(1)
                    got[name] = said, ok
                    ref = "photo first reduced to 512" if damage_from <= v < raw["quality"].shape[1] else "own step"
                    base_said, base_ok = got[ref]
                    right = np.array([cls[s] == rows[i]["label"] for s, i in zip(said, pick)])
                    fresh = ok & ~right & ~(base_ok & (base_said == said))
                    lines.append([crop, group, model, name, ref, len(pick), int(right.sum()), int((ok & right).sum()), int((ok & ~right).sum()), int((~ok).sum()),
                                  int((said != base_said).sum()), int((ok != base_ok).sum()), int(fresh.sum()), int(poor_photo(q, crop).sum())])
    head = ["crop", "photos_of", "model", "change", "compared_with", "photos", "best_class_right", "accepted_right", "accepted_wrong", "held_back", "best_class_changed", "decision_changed",
            "new_wrong_names", "photo_warning_by_v1_rules"]
    write("sensitivity.csv", head, lines)
    out["sensitivity"] = [dict(zip(head, x)) for x in lines]


def main():
    out = {"status": "MEASUREMENT_ONLY_NOTHING_CHANGED", "labels": "PUBLISHER_LABELS_NOT_CHECKED_BY_AN_EXPERT", "results": {}, "shortcuts": {}, "v2_crop_check": {}, "separation_auroc": {}}
    evaluate(out)
    sensitivity(out)
    with open(os.path.join(METRICS, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print("written")


if __name__ == "__main__":
    main()

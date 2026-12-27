"""Turn staging runs (staging_trial.py) into one summary and a list of V2's rejected groundnut photos.

    ai-service\\venv\\Scripts\\python.exe ml\\evaluation\\summarise_staging_trial.py RUN_FOLDER [RUN_FOLDER ...]

A photo that is rejected or held back is never dropped from a metric. Two views are given:
- model: the label the disease model gives every photo, also those the pipeline rejects.
- shown: what a user would see. A photo without a shown label counts as a miss for its class.
"""

import argparse
import csv
import json
import math
import os
from collections import Counter, defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CROPS, VERSIONS = ("cotton", "groundnut"), ("v1", "v2")
UNVERIFIED = {"rosette_virus"}  # app/core/label_safety.py: never shown as a diagnosis
BOOTSTRAPS = 2000


def rate(a, b):
    return round(a / b, 4) if b else None


def upper_95(k, n):
    """Exact one-sided 95% upper limit of a share: what k of n photos can still be compatible with."""
    if not n or k == n:
        return 1.0 if n else None
    low, high = k / n, 1.0
    for _ in range(60):
        p = (low + high) / 2
        tail = sum(math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
                            + i * math.log(p) + (n - i) * math.log1p(-p)) for i in range(k + 1))
        low, high = (p, high) if tail > 0.05 else (low, p)
    return round(high, 4)


def model_label(r):
    return r["label"] or r.get("hidden_label")


def model_confidence(r):
    return float(r["confidence"] or r["hidden_confidence"])


def model_margin(r):
    return float(r["margin"] or r["hidden_margin"])


def class_scores(truth, answers, names):
    per_class = {}
    for name in names:
        hit = sum(t == a == name for t, a in zip(truth, answers))
        support, given = truth.count(name), answers.count(name)
        p, r = hit / given if given else 0.0, hit / support if support else 0.0
        per_class[name] = {"photos": support, "precision": round(p, 4), "recall": round(r, 4),
                           "f1": round(2 * p * r / (p + r), 4) if p + r else 0.0}
    used = [c for c in per_class.values() if c["photos"]]
    macro = {f"macro_{k}": round(float(np.mean([c[k] for c in used])), 4) for k in ("precision", "recall", "f1")}
    return {"accuracy": rate(sum(t == a for t, a in zip(truth, answers)), len(truth)), **macro, "per_class": per_class}


def calibration(rows):
    conf = np.array([model_confidence(r) for r in rows])
    hit = np.array([model_label(r) == r["photo_truth"] for r in rows], dtype=float)
    bins = np.minimum((conf * 10).astype(int), 9)
    return {"ece": round(float(sum((bins == b).mean() * abs(hit[bins == b].mean() - conf[bins == b].mean()) for b in set(bins))), 4),
            "brier_of_top_label": round(float(((conf - hit) ** 2).mean()), 4)}


def histogram(values):
    edges = (0.0, 0.3, 0.5, 0.7, 0.9, 0.99, 1.0001)
    counts = np.histogram(values, edges)[0]
    return {f"{a:.2f}-{min(b, 1):.2f}": int(n) for a, b, n in zip(edges, edges[1:], counts)}


def score(rows):
    truth, answers = [r["photo_truth"] for r in rows], [model_label(r) for r in rows]
    names = sorted(set(truth) | set(answers))
    shown = [r["shown"] or None for r in rows]
    right = [t == a for t, a in zip(truth, answers)]
    status = Counter(r["status"] for r in rows)
    wrong_shown = sum(bool(s) and not ok for s, ok in zip(shown, right))
    shown_n, n = sum(map(bool, shown)), len(rows)
    rejected = [r["stage"] != "ACCEPTED" for r in rows]
    return {
        "photos": n, "model": class_scores(truth, answers, names),
        "confusion_rows_true_columns_model": {t: {a: c for a, c in Counter(
            a for x, a in zip(truth, answers) if x == t).items()} for t in names},
        "shown": {**class_scores(truth, shown, names), "photos": shown_n, "wrong": wrong_shown}, "coverage": rate(shown_n, n),
        "error_rate_when_shown": rate(wrong_shown, shown_n),
        "wrong_labels": right.count(False), "false_acceptance_rate": rate(wrong_shown, right.count(False)),
        "false_rejection_rate": rate(sum(ok and not s for s, ok in zip(shown, right)), sum(right)),
        "rejected": sum(rejected), "rejection_rate": rate(sum(rejected), n),
        "rejected_stage": dict(Counter(r["stage"] for r, x in zip(rows, rejected) if x)),
        "correct_label_but_rejected": sum(ok and x for ok, x in zip(right, rejected)),
        "wrong_label_and_rejected": sum(x and not ok for ok, x in zip(right, rejected)),
        "status": dict(status), "low_confidence_rate": rate(status["LOW_CONFIDENCE"], n),
        "ambiguous_rate": rate(status["AMBIGUOUS"], n), "review_required_rate": rate(status["REVIEW_REQUIRED"], n),
        "sick_plants_shown_as_healthy": sum(s == "healthy" != t for s, t in zip(shown, truth)),
        "calibration": calibration(rows),
        "confidence_histogram": histogram([model_confidence(r) for r in rows]),
        "margin_histogram": histogram([model_margin(r) for r in rows]),
    }


def macro_f1(truth, answers, weights, names):
    values = []
    for i in range(len(names)):
        support = weights[truth == i].sum()
        if support:
            hit, given = weights[(truth == i) & (answers == i)].sum(), weights[answers == i].sum()
            values.append(2 * hit / (support + given))
    return float(np.mean(values))


def paired(v1, v2):
    """V2 minus V1 on the same photos. Groups of near-identical photos are resampled together."""
    keys = sorted(v1)
    names = sorted({r["photo_truth"] for r in v1.values()} | {model_label(r) for d in (v1, v2) for r in d.values()})
    code = {n: i for i, n in enumerate(names)}
    truth = np.array([code[v1[k]["photo_truth"]] for k in keys])
    a, b = (np.array([code[model_label(d[k])] for k in keys]) for d in (v1, v2))
    ok_a, ok_b = a == truth, b == truth
    only_a, only_b = int((ok_a & ~ok_b).sum()), int((ok_b & ~ok_a).sum())
    discordant = only_a + only_b
    p = min(1.0, 2 * sum(math.comb(discordant, i) for i in range(min(only_a, only_b) + 1)) / 2 ** discordant)
    group = np.unique([v1[k]["photo_group"] for k in keys], return_inverse=True)[1]
    rng, accuracy, f1 = np.random.default_rng(0), [], []
    for _ in range(BOOTSTRAPS):
        w = np.bincount(rng.integers(0, group.max() + 1, group.max() + 1), minlength=group.max() + 1)[group]
        accuracy.append(((ok_b * 1.0 - ok_a) * w).sum() / w.sum())
        f1.append(macro_f1(truth, b, w, names) - macro_f1(truth, a, w, names))
    ones = np.ones(len(keys))
    return {
        "photos": len(keys), "only_v1_right": only_a, "only_v2_right": only_b, "both_wrong": int((~ok_a & ~ok_b).sum()),
        "exact_mcnemar_p": round(p, 4),
        "accuracy_difference": round(float(ok_b.mean() - ok_a.mean()), 4),
        "accuracy_difference_95ci": [round(float(x), 4) for x in np.percentile(accuracy, [2.5, 97.5])],
        "macro_f1_difference": round(macro_f1(truth, b, ones, names) - macro_f1(truth, a, ones, names), 4),
        "macro_f1_difference_95ci": [round(float(x), 4) for x in np.percentile(f1, [2.5, 97.5])],
    }


def checks_failed(r):
    failed = []
    if r["quality_ok"] == "False":
        failed.append("quality")
    if float(r["gate_margin"]) < 0.30:
        failed.append("crop_check_undecided")
    elif r["gate_class"] != f"{r['photo_crop']}_leaf":
        failed.append("crop_check_other")
    if float(r["ood_score"]) > float(r["ood_limit"]):
        failed.append("unfamiliar")
    return failed


def rejection_detail(rows):
    """How often each check fails on its own, and what it would have cost or prevented."""
    out = {"photos": len(rows), "rejected": sum(r["stage"] != "ACCEPTED" for r in rows)}
    for check in ("quality", "crop_check_undecided", "crop_check_other", "unfamiliar"):
        hit = [r for r in rows if check in checks_failed(r)]
        out[check] = {"fails": len(hit), "share": rate(len(hit), len(rows)),
                      "only_this_check": sum(checks_failed(r) == [check] for r in hit),
                      "model_label_wrong": sum(model_label(r) != r["photo_truth"] for r in hit)}
    for key in ("photo_source", "photo_truth"):
        out[f"rejected_by_{key[6:]}"] = {
            name: f"{sum(r['stage'] != 'ACCEPTED' for r in part)}/{len(part)}"
            for name in sorted({r[key] for r in rows}) for part in [[r for r in rows if r[key] == name]]}
    return out


def ood_what_if(rows):
    """Validation photos only. Information for a later decision; nothing is changed or chosen here."""
    reached = [r for r in rows if not {"quality", "crop_check_undecided", "crop_check_other"} & set(checks_failed(r))]
    scores = np.array([float(r["ood_score"]) for r in reached])
    wrong = np.array([model_label(r) != r["photo_truth"] for r in reached])
    current = float(reached[0]["ood_limit"])
    limits = {"current": current, "percentile_97.5": float(np.percentile(scores, 97.5)),
              "percentile_99": float(np.percentile(scores, 99)), "no_check": math.inf}
    return {"photos_reaching_the_check": len(reached), "wrong_labels": int(wrong.sum()), "limits": {
        name: {"limit": None if limit == math.inf else round(limit, 4), "rejected": int((scores > limit).sum()),
               "of_those_wrong": int((wrong & (scores > limit)).sum())} for name, limit in limits.items()}}


def not_a_known_case(rows):
    named = [r for r in rows if r["shown"]]
    return {"photos": len(rows), "named_without_warning": len(named), "share": rate(len(named), len(rows)),
            "share_upper_95": upper_95(len(named), len(rows)),
            "stages": dict(Counter(r["stage"] for r in rows)), "statuses": dict(Counter(r["status"] for r in rows)),
            "names_given": dict(Counter(r["shown"] for r in named).most_common()),
            "checks_failed": dict(Counter("+".join(checks_failed(r)) or "none" for r in rows if r.get("ood_score")))}


def speed(folder):
    with open(os.path.join(folder, "run.json"), encoding="utf-8") as f:
        info = json.load(f)
    if info["workers"] != 1:
        raise SystemExit("Speed needs a run with --workers 1.")
    with open(os.path.join(folder, "predictions.csv"), encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["total_ms"]][5:]  # the first photos warm the model up
    out = {k: info[k] for k in ("run_id", "version", "device", "torch_threads", "average_cpu_cores_used")} | {"photos": len(rows)}
    for key in ("decode_ms", "inference_ms", "total_ms"):
        values = [float(r[key]) for r in rows]
        out[key] = {"median": round(float(np.median(values)), 1), "p95": round(float(np.percentile(values, 95)), 1)}
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+")
    parser.add_argument("--speed-runs", nargs="*", default=[], help="runs made with --workers 1 on an idle computer")
    parser.add_argument("--output", default=os.path.join(HERE, "staging_trial_results.json"))
    parser.add_argument("--rejections", default=os.path.join(HERE, "staging_trial_groundnut_rejections.csv"))
    args = parser.parse_args()

    rows, runs = defaultdict(list), []
    for folder in args.runs:
        with open(os.path.join(folder, "run.json"), encoding="utf-8") as f:
            info = json.load(f)
        with open(os.path.join(folder, "predictions.csv"), encoding="utf-8") as f:
            mine = list(csv.DictReader(f))
        if any((r["version"], r["run_id"]) != (info["version"], info["run_id"]) for r in mine):
            raise SystemExit(f"{folder} mixes results of different runs.")
        runs.append({k: info[k] for k in ("run_id", "version", "sets", "photos", "seconds", "workers",
                                          "average_cpu_cores_used", "blocked_missing_photos", "tool_sha256")})
        for r in mine:
            rows[info["version"], r["photo_set"]].append(r)

    report = {"runs": runs, "speed": [speed(f) for f in args.speed_runs], "crops": {}}
    for crop in CROPS:
        table = {v: {r["photo_path"]: r for r in rows[v, "labelled"] if r["photo_crop"] == crop} for v in VERSIONS}
        subsets = {
            "fair_test_for_both": lambda r: r["photo_v1_split"] == r["photo_v2_split"] == "test",
            "not_trained_by_either": lambda r: {r["photo_v1_split"], r["photo_v2_split"]} <= {"val", "test"},
        }
        out = report["crops"][crop] = {}
        for name, keep in subsets.items():
            part = {v: {k: r for k, r in table[v].items() if keep(r)} for v in VERSIONS}
            if part["v1"].keys() != part["v2"].keys():
                raise SystemExit(f"{crop} {name}: the versions were not scored on the same photos.")
            out[name] = {**{v: score(list(part[v].values())) for v in VERSIONS}, "v2_minus_v1": paired(part["v1"], part["v2"])}
        out["own_test_split_not_comparable"] = {
            v: score([r for r in table[v].values() if r[f"photo_{v}_split"] == "test"]) for v in VERSIONS}
        by_split = {s: [r for r in table["v2"].values() if r["photo_v2_split"] == s] for s in ("val", "test")}
        out["v2_rejections"] = {s: rejection_detail(p) for s, p in by_split.items()}
        out["v2_unfamiliar_check_what_if_validation_only"] = ood_what_if(by_split["val"])

    extra = report["photos_without_a_right_answer"] = {}
    for v in VERSIONS:
        for name in ("other_crop", "wrong_crop", "unknown_disease", "unknown_disease_readable", "generated"):
            mine = rows[v, name]
            if not mine:
                continue
            groups = {"all": mine}
            if name == "other_crop":
                groups["same_300_as_before"] = [r for r in mine if r["photo_in_previous_300"]]
            key = {"unknown_disease": "photo_truth", "unknown_disease_readable": "photo_truth", "wrong_crop": "photo_crop"}.get(name, "photo_source")
            for value in sorted({r[key] for r in mine}):
                groups[value] = [r for r in mine if r[key] == value]
            extra.setdefault(name, {})[v] = {g: not_a_known_case(p) for g, p in groups.items()}

    rejected = [r for r in rows["v2", "labelled"]
                if r["photo_crop"] == "groundnut" and r["photo_v2_split"] == "test" and r["stage"] != "ACCEPTED"]
    v1 = {r["photo_path"]: r for r in rows["v1", "labelled"]}
    with open(args.rejections, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["photo", "source", "published_label", "model_version", "status", "stopped_by", "all_failed_checks", "blur",
                         "light", "crop_check_answer", "crop_check_margin", "unfamiliar_score", "unfamiliar_limit",
                         "hidden_v2_label", "hidden_v2_confidence", "hidden_label_matches", "v1_split", "v1_label", "v1_confidence", "v1_status"])
        for r in sorted(rejected, key=lambda r: (r["stage"], r["photo_path"])):
            o = v1.get(r["photo_path"], {})
            writer.writerow([r["photo_path"].replace("\\", "/"), r["photo_source"], r["photo_truth"], r["model"], r["status"], r["stage"],
                             "+".join(checks_failed(r)), r["blur"], r["light"], r["gate_class"], r["gate_margin"], r["ood_score"],
                             r["ood_limit"], r["hidden_label"], r["hidden_confidence"], r["hidden_label"] == r["photo_truth"],
                             r["photo_v1_split"], o.get("label", "not run: V1 was trained on it"), o.get("confidence", ""), o.get("status", "")])
    with open(args.output, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(report, indent=2) + "\n")
    print("saved", args.output, "and", len(rejected), "rejected groundnut photos")


if __name__ == "__main__":
    main()

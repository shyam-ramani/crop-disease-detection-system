"""Measure confidence, top-2 margin and entropy as signals for holding back a V1 or V2 disease label.

Read-only: trains nothing and changes no model, temperature or existing threshold.

    ai-service\\venv\\Scripts\\python.exe ml\\evaluation\\analyse_decision_gates.py

Rule fixed before the test photos were scored: on each model's own validation photos, take the largest
margin that still holds back at most MAX_CORRECT_HELD of the correct labels (counting the existing 0.70
confidence rule). The test photos are only used to report the result, never to choose it.

The margin is worth adopting only if there are enough errors and it holds back more of them on validation
photos: the 95% interval must stay above zero. This last condition was added after seeing the results. It can
only prevent a change to the service, never cause one.
"""

import argparse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import compare_v1_v2 as base

MAX_CORRECT_HELD = 0.05
MARGIN_GRID = [round(0.40 + 0.05 * i, 2) for i in range(12)]  # below 0.40 the 0.70 rule already decides
MIN_ERRORS = 10  # fewer errors than this: report the numbers, but draw no conclusion
BOOTSTRAPS = 2000


def load_samples(other_per_split):
    """One row per photo and crop, with its split in each model's own list."""
    samples = {}
    for crop in base.CROPS:
        for key, parts in (("v1_split", ("ml", "datasets", "processed")), ("v2_split", ("ml", "experiments", "e1", "data"))):
            for r in base._rows(*parts, crop, "metadata.csv"):
                if r["is_augmented"].lower() == "true":
                    continue
                s = samples.setdefault((crop, r["sha256"]), {
                    "path": r["original_image_path"], "crop": crop, "label": r["unified_class"],
                    "v1_split": None, "v2_split": None, "v1_group": None, "v2_group": None})
                s[key], s[key.replace("split", "group")] = r["split"], r["dup_group_id"]
    rows = [s for s in samples.values() if {s["v1_split"], s["v2_split"]} & {"val", "test"}]
    gate = base._rows("ml", "experiments", "e5b2", "data", "gate_manifest.csv")
    for split in ("val", "test"):
        other = [r for r in gate if r["split"] == split and r["gate_class"] == "other_crop_leaf"]
        picks = np.random.default_rng(base.SAMPLE_SEED).choice(len(other), min(other_per_split, len(other)), replace=False)
        rows += [{"path": other[i]["image_path"], "crop": base.CROPS[n % 2], "label": None, "v1_split": split,
                  "v2_split": split, "v1_group": other[i]["dup_group_id"], "v2_group": other[i]["dup_group_id"]}
                 for n, i in enumerate(sorted(picks))]
    return rows


def evaluate(sample):
    out = base._evaluate({**sample, "path": base._abs(sample["path"])})
    out["path"] = sample["path"]
    return out


def signals(rows, version, temperature, names):
    probs = base.softmax([r[f"{version}_logits"] for r in rows], temperature)
    top = -np.sort(-probs, axis=1)
    y = np.array([names.index(r["label"]) if r["label"] else -1 for r in rows])
    return {
        "in_top_2": (np.argsort(-probs, axis=1)[:, :2] == y[:, None]).any(axis=1),
        "conf": np.round(top[:, 0], 4), "margin": np.round(top[:, 0], 4) - np.round(top[:, 1], 4),
        "entropy": -(probs * np.log(np.clip(probs, 1e-12, 1))).sum(axis=1) / np.log(len(names)),
        "pred": probs.argmax(axis=1), "y": y,
        "group": np.array([r[f"{version}_group"] for r in rows]),
    }


def auroc(score, positive):
    """Chance that a wrong label scores higher than a correct one. Ties count half."""
    if positive.all() or not positive.any():
        return None
    diff = score[positive][:, None] - score[~positive][None, :]
    return round(float((diff > 0).mean() + 0.5 * (diff == 0).mean()), 4)


def outcome(s, held):
    ok = s["pred"] == s["y"]
    kept = ~held
    return {
        "n": len(ok), "errors": int((~ok).sum()), "errors_held": int((held & ~ok).sum()),
        "false_acceptance_rate": round(float((kept & ~ok).sum() / max(1, (~ok).sum())), 4),
        "false_rejection_rate": round(float((held & ok).sum() / max(1, ok.sum())), 4),
        "coverage": round(float(kept.mean()), 4),
        "error_rate_when_accepted": round(float((~ok)[kept].mean()), 4) if kept.any() else None,
    }


def extra_errors_interval(s, before, after, seed=0):
    """95% interval for the additional share of errors held, resampling groups of near-identical photos."""
    ok, groups = s["pred"] == s["y"], s["group"]
    members = [np.flatnonzero(groups == g) for g in np.unique(groups)]
    counts = np.array([[(~ok[m]).sum(), (after & ~before & ~ok)[m].sum()] for m in members])
    rng, values = np.random.default_rng(seed), []
    for _ in range(BOOTSTRAPS):
        errors, extra = counts[rng.integers(0, len(counts), len(counts))].sum(axis=0)
        if errors:
            values.append(extra / errors)
    return [round(float(v), 4) for v in np.percentile(values, [2.5, 97.5])] if values else None


def analyse(rows, version, temperature, names, conf_min):
    def held(s, margin):
        return (s["conf"] < conf_min) | (s["margin"] < margin)

    subset = {split: signals([r for r in rows if r[f"{version}_split"] == split and r["label"]], version, temperature, names)
              for split in ("val", "test")}
    val, test = subset["val"], subset["test"]
    sweep = {f"{m:.2f}": outcome(val, held(val, m)) for m in MARGIN_GRID}
    allowed = [m for m in MARGIN_GRID if sweep[f"{m:.2f}"]["false_rejection_rate"] <= MAX_CORRECT_HELD]
    chosen = max(allowed) if allowed else None
    report = {"validation_errors": sweep["0.40"]["errors"], "chosen_margin": chosen, "validation_sweep": sweep}
    for name, s in subset.items():
        wrong = s["pred"] != s["y"]
        report[name] = {
            "error_detection_auroc": {"confidence": auroc(-s["conf"], wrong), "margin": auroc(-s["margin"], wrong),
                                      "entropy": auroc(s["entropy"], wrong)},
            "confidence_rule_only": outcome(s, held(s, 0.0)),
        }
        if chosen is not None:
            report[name]["with_chosen_margin"] = outcome(s, held(s, chosen))
            report[name]["extra_errors_held_95ci"] = extra_errors_interval(s, held(s, 0.0), held(s, chosen))
    interval = report["val"].get("extra_errors_held_95ci")
    # The same number of correct labels held back by confidence alone, to see whether margin adds anything.
    if chosen is not None:
        target = sweep[f"{chosen:.2f}"]["false_rejection_rate"]
        grid = [round(0.70 + 0.005 * i, 3) for i in range(60)]
        same = max(c for c in grid if outcome(val, val["conf"] < c)["false_rejection_rate"] <= max(target, 1e-9)
                   or c == 0.70)
        report["confidence_with_equal_cost"] = {"threshold": same, "val": outcome(val, val["conf"] < same),
                                                "test": outcome(test, test["conf"] < same)}
    per_class = {}
    for i, name in enumerate(names):
        wrong = (test["pred"] == i) & (test["y"] != i)
        flagged = held(test, chosen or 0.0)
        per_class[name] = {"predicted": int((test["pred"] == i).sum()), "wrong": int(wrong.sum()),
                           "wrong_not_held": int((wrong & ~flagged).sum()),
                           "conclusive": bool(wrong.sum() >= MIN_ERRORS)}
    report["test_by_predicted_class"] = per_class
    report["conclusive"] = bool(min(report["validation_errors"], report["test"]["confidence_rule_only"]["errors"]) >= MIN_ERRORS)
    report["adopt_margin"] = bool(report["conclusive"] and interval and interval[0] > 0)
    report["held_labels"] = {}
    for name, s in subset.items():
        low = s["conf"] < conf_min
        two = low & (2 * s["conf"] - s["margin"] >= conf_min)  # conf + second = 2 * conf - margin
        report["held_labels"][name] = {
            kind: {"n": int(mask.sum()), "best_class_right": int((s["pred"] == s["y"])[mask].sum()),
                   "right_class_in_best_two": int(s["in_top_2"][mask].sum())}
            for kind, mask in (("AMBIGUOUS", two), ("LOW_CONFIDENCE", low & ~two))}
    healthy = names.index("healthy")
    report["healthy_label_if_it_needed_more_confidence"] = {
        name: {f"{c:.2f}": {
            "sick_plants_called_healthy": int(((s["pred"] == healthy) & (s["y"] != healthy)).sum()),
            "of_those_held": int(((s["pred"] == healthy) & (s["y"] != healthy) & (s["conf"] < c)).sum()),
            "healthy_plants_held": int(((s["pred"] == healthy) & (s["y"] == healthy) & (s["conf"] < c)).sum()),
            "healthy_plants": int((s["y"] == healthy).sum()),
        } for c in (conf_min, 0.80, 0.90, 0.95)} for name, s in subset.items()}
    other = [r for r in rows if r["label"] is None and r[f"{version}_split"] == "test"]
    s = signals(other, version, temperature, names)
    report["other_crops_named_without_flag"] = {
        "n": len(other), "confidence_rule_only": int((~held(s, 0.0)).sum()),
        "with_chosen_margin": int((~held(s, chosen or 0.0)).sum())}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--workers", type=int, default=5)
    parser.add_argument("--other-crop", type=int, default=300, help="photos of other crops per split")
    parser.add_argument("--cache", help="JSON file for model outputs, so the analysis can be repeated quickly")
    parser.add_argument("--output", default=os.path.join(base._REPO_ROOT, "ml", "evaluation", "decision_gate_analysis.json"))
    args = parser.parse_args()

    base._init()
    if args.cache and os.path.isfile(args.cache):
        with open(args.cache, encoding="utf-8") as f:
            rows = json.load(f)
    else:
        samples = load_samples(args.other_crop)
        missing = [s["path"] for s in samples if not os.path.isfile(base._abs(s["path"]))]
        if missing:
            raise SystemExit(f"BLOCKED: {len(missing)} of {len(samples)} photos are missing, e.g. {missing[0]}")
        t0 = time.time()
        with ThreadPoolExecutor(args.workers) as pool:
            rows = list(pool.map(evaluate, samples))
        print(f"{len(rows)} photos in {time.time() - t0:.0f}s")
        if args.cache:
            with open(args.cache, "w", encoding="utf-8") as f:
                json.dump(rows, f)

    report = {"rule": {"max_correct_held_on_validation": MAX_CORRECT_HELD, "min_errors_for_a_conclusion": MIN_ERRORS}}
    for crop in base.CROPS:
        predictor, cfg = base._state["v1"].get_predictor(crop), base._state["v2"].disease_cfgs[crop]
        mine = [r for r in rows if r["crop"] == crop]
        report[crop] = {
            "v1": analyse(mine, "v1", predictor.temperature, predictor.class_names, predictor.low_confidence_threshold),
            "v2": analyse(mine, "v2", cfg["temperature"], cfg["class_names"], cfg["low_confidence_threshold"]),
        }
        photos = [r for r in mine if r["label"] and r["v2_split"] == "test"]
        statuses = [r["v2_status"] for r in photos]
        report[crop]["v2_status_on_test_photos"] = {s: statuses.count(s) for s in sorted(set(statuses))}
        names = cfg["class_names"]
        right = [names[int(np.argmax(r["v2_logits"]))] == r["label"] for r in photos]
        shown = [r["v2_status"] == "ACCEPTED" and not r["v2_low"] for r in photos]
        ood = [ok for ok, r in zip(right, photos) if r["v2_status"] == "REJECTED_OOD"]
        report[crop]["v2_whole_pipeline_on_test_photos"] = {
            "n": len(photos), "shown_without_warning": sum(shown),
            "of_those_wrong": sum(s and not ok for s, ok in zip(shown, right)),
            "wrong_labels_before_the_checks": right.count(False),
            "correct_labels_held_or_rejected": sum(ok and not s for s, ok in zip(shown, right)),
            "rejected_as_ood": len(ood), "of_those_the_label_was_wrong": ood.count(False)}
    other = [r["v2_status"] for r in rows if r["label"] is None and r["v2_split"] == "test"]
    report["v2_status_on_other_crops"] = {s: other.count(s) for s in sorted(set(other))}
    with open(args.output, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(report, indent=2) + "\n")
    print("saved", args.output)


if __name__ == "__main__":
    main()

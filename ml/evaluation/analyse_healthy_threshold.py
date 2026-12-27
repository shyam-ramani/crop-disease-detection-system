"""What would a stricter limit for the groundnut label "healthy" change? Analysis only: no limit is changed.

    ml\\.venv\\Scripts\\python.exe ml\\evaluation\\analyse_healthy_threshold.py [--output report.json]

Reads the per-photo answers stored by staging_trial.py and crop_check_guard_trial.py (not in Git). It runs no model and
opens no photo. V1 and V2 are always reported apart: their own test photos are different photos.

A label counts as shown only if the service answered ACCEPTED. The candidate limits can only hold back more. Limits below
the present 0.70 cannot be studied this way. The candidates were given in the task, not chosen from these results.
"""

import argparse
import csv
import json
import os
from collections import Counter, defaultdict

import numpy as np
from scipy.stats import beta

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(HERE, "staging_runs")
STORED = {"v1": "v1-20261226T124929Z-68629c2f", "v2": "v2-20261226T124929Z-ced41f2b"}
GUARD = ("guard-20261226T133605Z-1e4f51e9", "guard-20261226T133738Z-b5a47d48")
LIMITS = (0.70, 0.80, 0.85, 0.90, 0.95)
DOUBTFUL = "early_leaf_spot"  # labels that wait for an expert
BOOTSTRAPS = 2000


def exact_interval(k, n):
    """95% Clopper-Pearson interval. Treats photos as independent, so it is too narrow for photos of one plant."""
    if not n:
        return None
    return [round(0.0 if k == 0 else float(beta.ppf(0.025, k, n - k + 1)), 4),
            round(1.0 if k == n else float(beta.ppf(0.975, k + 1, n - k)), 4)]


def grouped_interval(hit, base, groups, seed=0):
    """95% bootstrap interval of hit/base that draws whole groups of near-identical photos."""
    totals = defaultdict(lambda: [0, 0])
    for h, b, g in zip(hit, base, groups):
        totals[g][0] += bool(h)
        totals[g][1] += bool(b)
    counts = np.array(list(totals.values()))
    rng = np.random.default_rng(seed)
    picks = counts[rng.integers(0, len(counts), (BOOTSTRAPS, len(counts)))].sum(axis=1)
    picks = picks[picks[:, 1] > 0]
    return [round(float(v), 4) for v in np.percentile(picks[:, 0] / picks[:, 1], [2.5, 97.5])] if len(picks) else None


def share(rows, hit, base):
    """How many rows of `base` are also a `hit`."""
    chosen = [r for r in rows if base(r)]
    k, n = sum(1 for r in chosen if hit(r)), len(chosen)
    out = {"k": k, "n": n, "share": round(k / n, 4) if n else None, "exact_95": exact_interval(k, n)}
    if n and k:
        out["grouped_95"] = grouped_interval([hit(r) for r in chosen], [True] * n, [r["group"] for r in chosen])
    return out


def shown(r, limit, every_label=False):
    """Does the user still see this label? The limit applies to "healthy" alone unless every_label is set."""
    return r["accepted"] and (r["confidence"] >= limit or not (every_label or r["label"] == "healthy"))


def sick(r):
    return r["truth"] != "healthy"


def at_limit(rows, limit, every_label=False):
    def visible(r):
        return shown(r, limit, every_label)

    return {
        "sick_shown_as_healthy": share(rows, lambda r: visible(r) and r["label"] == "healthy", sick),
        "of_these_doubtful_labels": sum(visible(r) and r["label"] == "healthy" and r["truth"] == DOUBTFUL for r in rows),
        "healthy_kept": share(rows, lambda r: visible(r) and r["label"] == "healthy", lambda r: not sick(r)),
        "healthy_shown_as_sick": share(rows, lambda r: visible(r) and r["label"] != "healthy", lambda r: not sick(r)),
        "correct_healthy_held_back": sum(not visible(r) and r["label"] == "healthy" == r["truth"] for r in rows),
        "correct_disease_held_back": sum(not visible(r) and sick(r) and r["label"] == r["truth"] for r in rows),
        "sick_among_healthy_answers": share(rows, sick, lambda r: visible(r) and r["label"] == "healthy"),
        "no_answer": share(rows, lambda r: not visible(r), lambda r: True),
    }


def extra_cost(table):
    """Healthy photos that lose their answer for each sick photo that is no longer called healthy, from step to step."""
    out, limits = {}, list(table)
    for low, high in zip(limits, limits[1:]):
        saved = table[low]["sick_shown_as_healthy"]["k"] - table[high]["sick_shown_as_healthy"]["k"]
        lost = table[low]["healthy_kept"]["k"] - table[high]["healthy_kept"]["k"]
        out[f"{low}->{high}"] = {"sick_saved": saved, "healthy_lost": lost, "lost_per_saved": round(lost / saved, 2) if saved else None}
    return out


def analyse(rows):
    table = {f"{t:.2f}": at_limit(rows, t) for t in LIMITS}
    return {"photos": len(rows), "sick": sum(map(sick, rows)), "groups": len({r["group"] for r in rows}),
            "healthy_limit_only": table, "extra_cost": extra_cost(table)}


def read(run):
    path = os.path.join(RUNS, run, "predictions.csv")
    if not os.path.isfile(path):
        raise SystemExit(f"BLOCKED: the stored answers {run} are not on this computer. Run staging_trial.py again.")
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def own_photos(version):
    """Labelled groundnut photos outside the version's own training, with that version's split."""
    out = []
    for r in read(STORED[version]):
        if r["photo_set"] == "labelled" and r["photo_crop"] == "groundnut":
            hidden = r.get("hidden_label", "")
            out.append({"truth": r["photo_truth"], "label": r["label"] or hidden, "accepted": r["status"] == "ACCEPTED",
                        "confidence": float(r["confidence"] or r.get("hidden_confidence") or 0), "source": r["photo_source"],
                        "group": r["photo_group"], "split": r[f"photo_{version}_split"],
                        "fair": r["photo_v1_split"] == r["photo_v2_split"] == "test"})
    return out


def guard_photos():
    out = []
    for run in GUARD:
        for r in read(run):
            if r["asked_crop"] == "groundnut" and r["a_confidence"]:
                out.append({"set": r["group"], "truth": r["true_label"], "label": r["a_label"], "accepted": r["a_status"] == "ACCEPTED",
                            "confidence": float(r["a_confidence"]), "group": r["near_copy_group"] or r["photo_id"]})
    return out


def report():
    result = {"note": "Analysis only. The live limit is 0.70 for every label and was not changed.", "limits": LIMITS}
    for version in STORED:
        rows = own_photos(version)
        test = [r for r in rows if r["split"] == "test"]
        part = {"own_test": analyse(test), "own_validation_part": analyse([r for r in rows if r["split"] == "val"]),
                "fair_for_both_versions": analyse([r for r in rows if r["fair"]]),
                "own_test_without_early_leaf_spot": analyse([r for r in test if r["truth"] != DOUBTFUL]),
                "own_test_by_source": {s: analyse([r for r in test if r["source"] == s]) for s in sorted({r["source"] for r in test})},
                "own_test_limit_for_every_label": {f"{t:.2f}": at_limit(test, t, every_label=True) for t in LIMITS},
                "disease_model_confusion_with_healthy": {
                    "sick_called_healthy": dict(Counter(r["truth"] for r in test if sick(r) and r["label"] == "healthy")),
                    "healthy_called_sick": dict(Counter(r["label"] for r in test if not sick(r) and r["label"] != "healthy"))}}
        result[version] = part
    guard = guard_photos()
    new = [r for r in guard if r["set"] == "C_new_location"]
    result["v1"]["kenya_new_source_publisher_labels"] = analyse(new)
    result["v1"]["kenya_unknown_disease_shown_as_healthy"] = {
        f"{t:.2f}": share([r for r in guard if r["set"] == "G_unknown_disease"], lambda r, t=t: shown(r, t) and r["label"] == "healthy", lambda r: True)
        for t in LIMITS}
    wrong = [r for r in guard if r["set"][0] in "DE"]
    result["v1"]["wrong_photos_shown_as_healthy_groundnut"] = {
        f"{t:.2f}": share(wrong, lambda r, t=t: shown(r, t) and r["label"] == "healthy", lambda r: True) for t in LIMITS}
    return result


def show(name, part):
    print(f"\n{name}: {part['photos']} photos, {part['sick']} sick, {part['groups']} groups")
    for t, x in part["healthy_limit_only"].items():
        s, h, a, f = x["sick_shown_as_healthy"], x["healthy_kept"], x["no_answer"], x["sick_among_healthy_answers"]
        print(f"  {t} sick shown healthy {s['k']}/{s['n']} {s['exact_95']} grouped {s.get('grouped_95')} (doubtful {x['of_these_doubtful_labels']}) | "
              f"healthy kept {h['k']}/{h['n']} | healthy shown sick {x['healthy_shown_as_sick']['k']} | no answer {a['k']} ({a['share']}) | "
              f"sick among 'healthy' answers {f['k']}/{f['n']} {f['exact_95']}")
    print("  cost", {k: (v["healthy_lost"], v["sick_saved"]) for k, v in part["extra_cost"].items()}, "(healthy lost, sick saved)")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", help="write all numbers to this JSON file; it must not exist yet")
    args = parser.parse_args(argv)
    result = report()
    for version in STORED:
        v = result[version]
        for name in ("own_test", "own_validation_part", "fair_for_both_versions", "own_test_without_early_leaf_spot"):
            show(f"{version} {name}", v[name])
        for source, part in v["own_test_by_source"].items():
            show(f"{version} own_test {source}", part)
        print(f"  {version} limit for every label:", {t: ("sick->healthy", x["sick_shown_as_healthy"]["k"], "correct disease held",
              x["correct_disease_held_back"], "no answer", x["no_answer"]["k"]) for t, x in v["own_test_limit_for_every_label"].items()})
        print(f"  {version} confusion:", v["disease_model_confusion_with_healthy"])
    show("v1 Kenya, publisher labels", result["v1"]["kenya_new_source_publisher_labels"])
    for name in ("kenya_unknown_disease_shown_as_healthy", "wrong_photos_shown_as_healthy_groundnut"):
        print(f"v1 {name}:", {t: f"{x['k']}/{x['n']}" for t, x in result["v1"][name].items()})
    if args.output:
        with open(args.output, "x", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()

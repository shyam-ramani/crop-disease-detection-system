"""Summarise the crop-check guard trial: all counts, shares and exact 95% confidence intervals.

    python ml\\evaluation\\summarise_crop_check_guard_trial.py [RUN_FOLDER ...]

Without folders, it uses the newest runs that together hold every photo once. Groups are never merged into one accuracy.
"""

import collections
import csv
import glob
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUTPUT = os.path.join(HERE, "crop_check_guard_results.json")


def _tail(k, n, p):
    """Probability of k or fewer in n."""
    if p <= 0 or p >= 1:
        return 1.0 if p <= 0 or k >= n else 0.0
    return sum(math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * math.log(p) + (n - i) * math.log1p(-p))
               for i in range(k + 1))


def share(k, n):
    """k of n with the exact (Clopper-Pearson) 95% interval."""
    if not n:
        return {"count": k, "of": 0, "share": None, "ci95": None}

    def solve(test):
        low, high = 0.0, 1.0
        for _ in range(60):
            p = (low + high) / 2
            low, high = (p, high) if test(p) else (low, p)
        return low
    lower = 0.0 if k == 0 else solve(lambda p: 1 - _tail(k - 1, n, p) < 0.025)
    upper = 1.0 if k == n else solve(lambda p: _tail(k, n, p) > 0.025)
    return {"count": k, "of": n, "share": round(k / n, 4), "ci95": [round(lower, 4), round(upper, 4)]}


def rejections(rows):
    judged = [r for r in rows if r["guard_decision"] != "not_judged"]
    rejected = [r for r in judged if r["guard_status"] != "ACCEPTED"]
    return {"photos": len(rows), "not_judged": len(rows) - len(judged), "accepted": len(judged) - len(rejected),
            "rejected": share(len(rejected), len(judged)), "reasons": dict(collections.Counter(r["guard_status"] for r in rejected)),
            "seen_as": dict(collections.Counter(r["guard_sees"] for r in rejected))}


def labels(rows, shown):
    """shown="named": labels without a warning. shown="label": every label V1 returned."""
    out = {}
    for name in ("agrees", "differs", "wrong"):
        mine = [r for r in rows if r[f"a_{shown}"] and r["a_judged"] == name]
        kept = [r for r in mine if r[f"b_{shown}"]]
        out[name] = {"v1_alone": len(mine), "with_guard": len(kept), "stopped": share(len(mine) - len(kept), len(mine))}
    for name, test in (("sick_called_healthy", lambda r: r["true_label"] != "healthy" and r["a_label"] == "healthy"),
                       ("healthy_called_sick", lambda r: r["true_label"] == "healthy" and r["a_label"] != "healthy")):
        mine = [r for r in rows if r["kind"] != "wrong_photo" and r[f"a_{shown}"] and test(r)]
        out[name] = {"v1_alone": len(mine), "with_guard": sum(bool(r[f"b_{shown}"]) for r in mine)}
    out["answered"] = {"v1_alone": share(sum(bool(r[f"a_{shown}"]) for r in rows), len(rows)),
                       "with_guard": share(sum(bool(r[f"b_{shown}"]) for r in rows), len(rows))}
    return out


def block(rows):
    return {**rejections(rows), "named": labels(rows, "named"), "any_label": labels(rows, "label")}


def by(rows, *keys):
    out = collections.defaultdict(list)
    for r in rows:
        out[" | ".join(r[k] for k in keys)].append(r)
    return {k: out[k] for k in sorted(out)}


def summarise(rows):
    out = {"groups": {k: block(v) for k, v in by(rows, "group", "asked_crop").items()}}
    genuine = [r for r in rows if r["kind"] != "wrong_photo"]
    out["false_rejections_by_label"] = {k: rejections(v) for k, v in by(genuine, "group", "true_crop", "true_label").items()}
    known = [r for r in genuine if r["group"][0] in "AB"]
    new = [r for r in genuine if r["group"][0] in "CG"]
    out["false_rejections_by_source"] = {k: rejections(v) for k, v in by(genuine, "true_crop", "source").items()}
    out["false_rejections_known_sources"] = {k: rejections(v) for k, v in by(known, "true_crop").items()}
    out["false_rejections_known_sources_by_label"] = {k: rejections(v) for k, v in by(known, "true_crop", "true_label").items()}
    out["false_rejections_new_location"] = {k: rejections(v) for k, v in by(new, "true_crop").items()}
    out["genuine_by_label_status"] = {k: block(v) for k, v in by(genuine, "group", "true_crop", "label_status").items()}
    out["wrong_photos_by_source"] = {k: block(v) for k, v in by([r for r in rows if r["kind"] == "wrong_photo"], "group", "source").items()}
    d1 = [r for r in rows if r["group"].startswith("D1")]
    out["other_crops_without_the_large_wheat_set"] = block([r for r in d1 if "nitrogen" not in r["source"]])
    out["wrong_photos_by_group"] = {k: block(v) for k, v in by([r for r in rows if r["kind"] == "wrong_photo"], "group").items()}
    out["camera_files"] = {k: block(v) for k, v in by([r for r in genuine if r["format"] == "MPO"], "group", "true_crop").items()}
    out["service_size_limit"] = {"over_5_mb": sum(r["over_5_mb"] == "True" for r in genuine), "over_10_mb": sum(r["over_10_mb"] == "True" for r in genuine)}
    out["new_location_photos_up_to_10_mb"] = {k: rejections([r for r in v if r["over_10_mb"] == "False"]) for k, v in by(new, "true_crop").items()}
    out["accepted_wrong_photos"] = [{k: r[k] for k in ("photo_id", "group", "asked_crop", "source", "guard_margin", "a_status", "b_named")}
                                    for r in rows if r["guard_decision"] == "wrongly_accepted"]
    return out


def main(folders):
    if not folders:
        folders = sorted(f for f in glob.glob(os.path.join(HERE, "staging_runs", "guard-*")) if not f.endswith("-speed"))
    rows, runs, seen = [], [], set()
    for folder in reversed(folders):  # newest first
        with open(os.path.join(folder, "run.json"), encoding="utf-8") as f:
            info = json.load(f)
        with open(os.path.join(folder, "predictions.csv"), encoding="utf-8") as f:
            mine = list(csv.DictReader(f))
        if set(info["sets"]) & seen and info["part"] == "1/1":
            continue
        seen |= set(info["sets"])
        rows += mine
        runs.append({k: info[k] for k in ("run_id", "sets", "part", "photos", "files_sha256", "guard", "guard_tool_sha256", "torch", "device")})
    keys = collections.Counter((r["photo_id"], r["group"], r["asked_crop"]) for r in rows)
    if (twice := sum(n > 1 for n in keys.values())):
        print(f"note: {twice} photos appear twice in one group", file=sys.stderr)
    for r in rows:  # the guard may stop V1, but never change its answer
        assert not r["v1_ran"] == "True" or (r["a_status"], r["a_label"], r["a_named"]) == (r["b_status"], r["b_label"], r["b_named"]), r
        assert r["v1_ran"] == "True" or not (r["b_label"] or r["b_named"]), r
    out = {"runs": runs, "photos": len(rows), "errors": sum("ERROR" in r["a_status"] + r["b_status"] for r in rows),
           "refused": sum(r["a_status"] == "REFUSED" for r in rows), **summarise(rows)}
    speed = sorted(glob.glob(os.path.join(HERE, "staging_runs", "guard-*-speed", "speed.json")))
    if speed:
        with open(speed[-1], encoding="utf-8") as f:
            out["speed"] = json.load(f)
    with open(OUTPUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(f"{len(rows)} photos from {len(runs)} runs -> {OUTPUT}")


if __name__ == "__main__":
    main(sys.argv[1:])

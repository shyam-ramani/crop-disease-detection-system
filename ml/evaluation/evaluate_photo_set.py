"""Test V1 on collected photos that are not normal leaf photos: real non-plants, other crops and poor photos.

    ml\\.venv\\Scripts\\python.exe         ml\\evaluation\\evaluate_photo_set.py check  --manifest D:\\photos\\manifest.csv
    ai-service\\venv\\Scripts\\python.exe ml\\evaluation\\evaluate_photo_set.py score  --manifest D:\\photos\\manifest.csv
    ml\\.venv\\Scripts\\python.exe         ml\\evaluation\\evaluate_photo_set.py report --manifest D:\\photos\\manifest.csv --run <run folder>

check   Every photo needs a file, a source, a permission, two label reviewers and one part. Copies and photos known to the models are refused.
score   Asks V1 through the staging tool. The web service is not started, and no model, limit or setting is changed.
report  Wrong names, false "healthy", held-back answers and refusals, for each category and source, with intervals.
Real photos, software-made defects and drawings are always reported apart. A locked photo stops the tool.
"""

import argparse
import csv
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict

import numpy as np
from PIL import Image, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
COLUMNS = ["photo_id", "path", "kind", "category", "asked_crop", "origin", "source_id", "place_id", "device", "taken_by", "taken_on", "permission",
           "part", "label_by_1", "label_by_2", "shows_a_plant", "judged_quality", "problem", "true_label", "notes"]
VALUES = {
    "kind": ("non_plant", "other_crop", "right_crop"),
    "asked_crop": ("cotton", "groundnut"),
    "origin": ("real", "software_made", "drawing_or_screenshot"),
    "permission": ("testing_only", "training", "training_and_sharing", "public_licence"),
    "part": ("development", "locked"),
    "shows_a_plant": ("no", "background_only", "yes"),
    "judged_quality": ("", "good", "poor"),
    "problem": ("", "blur_whole", "blur_subject", "blur_background_only", "too_dark", "too_bright", "shadow", "hidden_or_cut", "too_small", "several_plants",
                "low_resolution", "other"),
}
NON_PLANT = ("soil_or_empty_field", "equipment_or_tools", "buildings_vehicles_objects", "animals", "people", "dry_plant_parts")
SMALL_PLACES = 10  # fewer independent places: numbers are shown, but no conclusion
SMALLEST_LIKENESS = 0.02  # assumed likeness of photos from one place if the data cannot show it, as in the crop check plan
NEAR = 5  # dHash distance of a near copy


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [{k: (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(f)]


def photo_path(manifest, row):
    return os.path.join(os.path.dirname(os.path.abspath(manifest)), *row["path"].replace("\\", "/").split("/"))


def dhash(image):
    px = np.asarray(image.convert("L").resize((9, 8), Image.Resampling.LANCZOS), dtype=np.int16)
    return int("".join("1" if b else "0" for b in (px[:, :-1] > px[:, 1:]).flatten()), 2)


def known_photos():
    """Fingerprints of every photo that trained, tuned or tested V1 or V2."""
    exact, near = set(), []
    tables = [("datasets", "processed", c, "metadata.csv") for c in ("cotton", "groundnut")] + [
        ("experiments", "e1", "data", c, "metadata.csv") for c in ("cotton", "groundnut")] + [
        ("experiments", "e5b2", "data", "gate_manifest.csv"), ("experiments", "e5b2", "data", "non_plant_manifest.csv")]
    for parts in tables:
        path = os.path.join(ROOT, "ml", *parts)
        for r in read(path) if os.path.isfile(path) else ():
            exact.add(r["sha256"])
            if r.get("dhash_hex"):
                near.append(int(r["dhash_hex"], 16))
    return exact, near


def check(manifest, known=None):
    """List every problem. Nothing is repaired."""
    rows, problems = read(manifest), []

    def bad(row, text):
        problems.append({"photo_id": row.get("photo_id", ""), "problem": text})

    if not rows or list(rows[0]) != COLUMNS:
        return rows, [{"photo_id": "", "problem": f"the table needs photos and exactly these columns: {', '.join(COLUMNS)}"}]
    exact, near = known if known is not None else known_photos()
    near = np.array(sorted(set(near)), dtype=np.uint64)
    seen, marks, part_of = {}, [], defaultdict(set)
    for name, n in Counter(r["photo_id"] for r in rows).items():
        if n > 1 or not name:
            problems.append({"photo_id": name, "problem": "empty or repeated photo_id"})
    for r in rows:
        for column, allowed in VALUES.items():
            if r[column] not in allowed:
                bad(r, f"{column}='{r[column]}'")
        for column in ("category", "source_id", "place_id", "taken_by", "device"):
            if not r[column]:
                bad(r, f"{column} is empty")
        for column in ("source_id", "place_id"):
            part_of[column, r[column]].add(r["part"])
        if not r["label_by_1"] or not r["label_by_2"] or r["label_by_1"] == r["label_by_2"]:
            bad(r, "two different people must confirm what the photo shows")
        if r["kind"] == "non_plant":
            if r["origin"] == "real" and r["category"] not in NON_PLANT:
                bad(r, f"category='{r['category']}'")
            if r["shows_a_plant"] == "yes":
                bad(r, "a living plant is the subject, so this is not a non-plant photo")
        if r["judged_quality"] == "poor" and not r["problem"]:
            bad(r, "a poor photo needs its problem")
        path = photo_path(manifest, r)
        if not os.path.isfile(path):
            bad(r, "file is missing")
            continue
        with open(path, "rb") as f:
            digest = hashlib.sha256(f.read()).hexdigest()
        if digest in exact:
            bad(r, "a model already knows this file")
        # The same photo may be asked once for each crop.
        if (digest, r["asked_crop"]) in seen:
            bad(r, f"same file as {seen[digest, r['asked_crop']]}")
        seen[digest, r["asked_crop"]] = r["photo_id"]
        try:
            with Image.open(path) as im:
                mark = dhash(ImageOps.exif_transpose(im).convert("RGB"))
        except Exception:
            bad(r, "file cannot be read")
            continue
        if digest not in exact and len(near) and int(np.bitwise_count(near ^ np.uint64(mark)).min()) <= NEAR:
            bad(r, "looks like a photo that a model already knows; compare them by eye")
        for other, other_digest, other_mark in marks:
            if other_digest != digest and (mark ^ other_mark).bit_count() <= NEAR and other["place_id"] != r["place_id"]:
                bad(r, f"looks like {other['photo_id']} from another place")
        marks.append((r, digest, mark))
    for (column, name), parts in part_of.items():
        if name and len(parts) > 1:
            problems.append({"photo_id": "", "problem": f"{column} {name} is in more than one part"})
    return rows, problems


def score(manifest, output):
    import staging_trial as staging

    rows, problems = check(manifest)
    if problems:
        raise SystemExit(f"Not scored: {len(problems)} problems. Run check first.")
    if any(r["part"] == "locked" for r in rows):
        raise SystemExit("Not scored: the table holds locked photos. They may be opened only once, after the project lead's written approval, "
                         "with a frozen model. This tool is for development photos.")
    samples = []
    for r in rows:
        with open(photo_path(manifest, r), "rb") as f:
            samples.append(staging.Sample(r["kind"], r["asked_crop"], source=r["source_id"], group=r["photo_id"], raw=f.read()))
    staging.torch.set_num_threads(1)
    evaluator = staging.StagingEvaluator("v1")
    evaluator.run_id = staging.new_run_id("photoset")
    results = staging.run(evaluator, samples, 3)
    with open(manifest, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    return staging.save(evaluator, results, {"experiment": "collected photo set", "manifest_sha256": digest}, output or staging.DEFAULT_OUTPUT_ROOT)


def interval(hits, places):
    """95% interval for a share when photos of one place are alike (Korn-Graubard)."""
    from scipy.stats import beta

    n, k = len(hits), sum(hits)
    groups = defaultdict(list)
    for h, g in zip(hits, places):
        groups[g].append(h)
    p, m = k / n, sum(len(v) ** 2 for v in groups.values()) / n
    likeness = SMALLEST_LIKENESS
    if 0 < p < 1 and 1 < len(groups) < n:  # one-way analysis of variance
        within = sum(sum((x - np.mean(v)) ** 2 for x in v) for v in groups.values()) / (n - len(groups))
        between = sum(len(v) * (np.mean(v) - p) ** 2 for v in groups.values()) / (len(groups) - 1)
        size = (n - m) / (len(groups) - 1)
        if within + between:
            likeness = max(likeness, float((between - within) / (between + (size - 1) * within)))
    n_eff = n / (1 + (m - 1) * min(likeness, 1.0))
    k_eff = p * n_eff
    lo = 0.0 if k == 0 else float(beta.ppf(0.025, k_eff, n_eff - k_eff + 1))
    hi = 1.0 if k == n else float(beta.ppf(0.975, k_eff + 1, n_eff - k_eff))
    return [round(lo, 4), round(hi, 4)], round(n_eff, 1)


def rate(rows, hit):
    if not rows:
        return None
    hits = [bool(hit(r)) for r in rows]
    limits, n_eff = interval(hits, [r["place_id"] for r in rows])
    return {"k": sum(hits), "n": len(hits), "share": round(sum(hits) / len(hits), 4), "interval_95": limits, "worth_independent_photos": n_eff}


def named(r):
    return r["status"] == "ACCEPTED"


def flagged(r):
    return bool({"BLURRY", "TOO_DARK", "OVEREXPOSED"} & set(r["reasons"].split("|")))


def summary(rows):
    places = len({r["place_id"] for r in rows})
    out = {"photos": len(rows), "places": places, "sources": len({r["source_id"] for r in rows}), "devices": len({r["device"] for r in rows}),
           "conclusion_allowed": places >= SMALL_PLACES, "status": dict(Counter(r["status"] for r in rows)),
           "disease_or_healthy_shown": rate(rows, named), "healthy_shown": rate(rows, lambda r: named(r) and r["label"] == "healthy"),
           "held_back": rate(rows, lambda r: not named(r) and r["status"] != "REFUSED"), "refused": rate(rows, lambda r: r["status"] == "REFUSED"),
           "quality_warning": rate(rows, flagged)}
    labelled = [r for r in rows if r["kind"] == "right_crop" and r["true_label"]]
    if labelled:
        out["wrong_label_shown"] = rate(labelled, lambda r: named(r) and r["label"] != r["true_label"])
        out["sick_shown_as_healthy"] = rate([r for r in labelled if r["true_label"] != "healthy"], lambda r: named(r) and r["label"] == "healthy")
    judged = {q: [r for r in rows if r["judged_quality"] == q] for q in ("good", "poor")}
    if any(judged.values()):
        out["photo_check"] = {"poor_photos_found": rate(judged["poor"], flagged), "good_photos_warned": rate(judged["good"], flagged),
                              "found_by_problem": {p: rate([r for r in judged["poor"] if r["problem"] == p], flagged)
                                                   for p in sorted({r["problem"] for r in judged["poor"]})}}
    return out


def report(manifest_rows, results):
    by_id = {r["photo_group"]: r for r in results}
    if set(by_id) != {m["photo_id"] for m in manifest_rows}:
        raise SystemExit("The run and the table do not hold the same photos.")
    rows = [{**{k: v or "" for k, v in by_id[m["photo_id"]].items()}, **m} for m in manifest_rows]
    out = {"note": "Shares hold for these photos only. They do not say how often farmers send such photos.", "by_origin": {}}
    for origin in VALUES["origin"]:
        mine = [r for r in rows if r["origin"] == origin]
        if mine:
            out["by_origin"][origin] = {kind: {
                "all": summary(part), "by_asked_crop": {c: summary(x) for c in VALUES["asked_crop"] if (x := [r for r in part if r["asked_crop"] == c])},
                "by_category": {c: summary([r for r in part if r["category"] == c]) for c in sorted({r["category"] for r in part})},
                "by_source": {s: summary([r for r in part if r["source_id"] == s]) for s in sorted({r["source_id"] for r in part})}}
                for kind in VALUES["kind"] if (part := [r for r in mine if r["kind"] == kind])}
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("template", "check", "score", "report"))
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--run", help="report: folder written by score")
    parser.add_argument("--output", help="score: folder for new runs")
    args = parser.parse_args(argv)
    if args.command == "template":
        with open(args.manifest, "x", encoding="utf-8", newline="") as f:
            csv.writer(f).writerow(COLUMNS)
        print("Empty table written.")
    elif args.command == "check":
        rows, problems = check(args.manifest)
        print(json.dumps({"photos": len(rows), "problems": len(problems), "list": problems[:50]}, indent=2))
        return int(bool(problems))
    elif args.command == "score":
        print(score(args.manifest, args.output))
    else:
        if not args.run:
            parser.error("--run is needed")
        print(json.dumps(report(read(args.manifest), read(os.path.join(args.run, "predictions.csv"))), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

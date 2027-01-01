"""Phases A and C: class map, shooting units, a split without shared shooting series, and the checks of it. Nothing is trained.

    ml/.venv/Scripts/python.exe -m ml.experiments.v3_shared_x3.split

Needs the three results of audit_files.py. Writes data/*.csv and data/*.json once; finished manifests are read-only and never overwritten.
The manifests hold photo numbers and checksums, no file names. Labels are those of the publishers and are not changed.
"""

import hashlib
import json
import os
import stat
import sys
from collections import Counter, defaultdict

import numpy as np

from ml.experiments.v3_shared_x3.audit_files import HERE, MANIFEST, write
from ml.v3_candidate import data_sources as ds

SAR, RIPON, G1, G2 = "mendeley_sar_cld_2024", "mendeley_cotton_ripon", "groundnut_mendeley_10361", "groundnut_mendeley_1720"
KENYA, COSEV, SIX, ZENODO = "groundnut_zenodo_17053222", "cotton_cosev", "cotton_agml_6hm6pc3y43", "cotton_zenodo_17011709"
LEARN, LOCKED = (SAR, RIPON, G1, G2), (KENYA, COSEV, SIX, ZENODO)
DAYS = {"train": (2, 5, 6), "val": (1,), "familiar_test": (3, 4)}  # series of SAR-CLD; 3 + 4 and 5 + 6 share a day each, so whole days stay together
RUN_BREAK = 25      # unused file numbers that start a new run in 10361; likeness has faded to its usual level by then
BUFFER = 20         # photos left out between two blocks of Ripon, whose numbers have no gaps
LINK = 0.85         # picture likeness: on SAR-CLD 3 of 100,000 pairs from different series reach it
AMBIGUOUS = {("groundnut", "leaf_spot_combined"): "class_overlaps_early_and_late_leaf_spot"}
DISPUTED = {("groundnut", "rosette_virus")}
RANK = ["train", "val", "familiar_test", "unseen_test"]


def runs_of_10361(rows):
    """Shooting runs from the camera's own numbering. The 82 photos named only by a number are a run of their own."""
    named = sorted((int(r["number_in_name"]), r["image_id"]) for r in rows if r["number_in_name"] and not r["plain"])
    unit, number, last = {}, 0, None
    for n, i in named:
        if last is None or n - last > RUN_BREAK:
            number += 1
        unit[i], last = f"run{number:02d}", n
    for r in rows:
        unit.setdefault(r["image_id"], "run_plain_numbers" if r["plain"] else "run_without_number")
    return unit


def assign_runs(rows, unit):
    """Whole runs to train, val and test: the best of 20,000 fixed random tries for 15 % val and 15 % test in every class with enough runs."""
    names = sorted(set(unit.values()))
    classes = sorted({r["label"] for r in rows if len({unit[q["image_id"]] for q in rows if q["label"] == r["label"]}) >= 3 and r["label"] != "rust"})
    table = np.zeros((len(names), len(classes)))
    for r in rows:
        if r["label"] in classes:
            table[names.index(unit[r["image_id"]]), classes.index(r["label"])] += 1
    share, rng, best = table / table.sum(0), np.random.default_rng(2026), (1e9, None)
    fixed = [i for i, n in enumerate(names) if n == "run_without_number" or any(unit[r["image_id"]] == n and r["label"] == "rust" for r in rows)]
    for _ in range(20_000):
        role = rng.choice(3, len(names), p=(0.7, 0.15, 0.15))
        role[fixed] = 0
        got = np.stack([share[role == k].sum(0) for k in range(3)])
        if (got > 0).all():
            loss = float((np.log(got[1:] / 0.15) ** 2).sum())  # ratios, so that no class is left with a handful
            if loss < best[0]:
                best = loss, role
    return {n: RANK[k] for n, k in zip(names, best[1])}


def blocks_of_ripon(rows):
    """Each class was numbered on its own, without gaps: first part train, then val, then test, with photos left out in between."""
    out = {}
    for label in {r["label"] for r in rows}:
        part = sorted((int(r["number_in_name"]), r["image_id"]) for r in rows if r["label"] == label)
        a, rest = round(0.62 * len(part)), 0
        rest = len(part) - a - 2 * BUFFER
        b = a + BUFFER + rest // 2
        for k, (_, i) in enumerate(part):
            out[i] = "train" if k < a else "gap" if k < a + BUFFER else "val" if k < b else "gap" if k < b + BUFFER else "familiar_test"
    return out


def first_role(r, run_role, block):
    """(role, reason, how the shooting occasions were separated)"""
    key, s = (r["crop"], r["label"]), r["source"]
    if s == "wikimedia_commons":
        return "non_leaf_test", "", "whole collection"
    if r["crop"] not in ("cotton", "groundnut"):
        return "other_crop_test", "", "whole collection"
    if r["reason"] in ("exact_copy", "left_out_by_earlier_preparation", "unreadable"):
        return "not_used", r["reason"], ""
    if r["reason"] in ("same_photo_has_two_labels", "label_conflict"):
        return "review_first", "same_photo_has_two_labels", ""
    if key in DISPUTED:
        return ("unknown_test", "disputed_label_familiar_place", "none") if s == G2 else ("unknown_test", "", "whole collection")
    if r["label"] in ("web_blotch", "cercospora_leaf_spot", "grey_mildew", "leaf_enation"):
        return "unknown_test", "", "whole collection"
    if r["label"] == "two_conditions":
        return "two_condition_test", "", "whole collection"
    if r["label"] == "diseased_not_named":
        return "names_only_test", "publisher_gives_no_disease", "whole collection"
    if key in AMBIGUOUS:
        return "decision_first", AMBIGUOUS[key], ""
    if s in LOCKED:
        return "unseen_test", "", "whole collection"
    if s == SAR:
        return next(k for k, v in DAYS.items() if int(r["series"][-2:]) in v), "", "camera day"
    if s == G1:
        return run_role[r["unit"]], "", "file number run"
    if s == RIPON:
        role = block[r["image_id"]]
        return ("not_used", "gap_between_blocks", "") if role == "gap" else (role, "", "file number block, weak")
    return "train", "", "cannot be separated, training only"


def lock(name):
    os.chmod(os.path.join(HERE, "data", name), stat.S_IREAD)


def main():
    if os.path.exists(os.path.join(HERE, "data", "manifest_hashes.json")):
        sys.exit("STOP: the manifests exist. They are never overwritten.")
    extra = {r["image_id"]: r for r in ds.rows("ml/experiments/v3_shared_x3/data/files.csv")}
    rows = [{**r, **extra[r["image_id"]], "plain": os.path.splitext(r["original_filename"])[0].isdigit()} for r in ds.rows(MANIFEST)]
    assert all(r["file"].startswith("ok") for r in rows)
    place = {r["image_id"]: k for k, r in enumerate(rows)}
    g1 = [r for r in rows if r["source"] == G1]
    unit = runs_of_10361(g1)
    run_role, block = assign_runs(g1, unit), blocks_of_ripon([r for r in rows if r["source"] == RIPON])
    for r in rows:
        r["unit"] = unit.get(r["image_id"]) or (r["series"] if r["series"] else "")
        r["role"], r["why"], r["separated_by"] = first_role(r, run_role, block)

    doubtful = {r["source_group"] for r in rows if r["role"] == "review_first"}
    for r in rows:
        if r["source_group"] in doubtful and r["role"] != "review_first":
            r["role"], r["why"], r["separated_by"] = "review_first", "related_to_a_photo_with_two_labels", ""

    # Related photos in two roles: the one nearer to training leaves.
    moved = Counter()
    features = np.load(os.path.join(HERE, "cache", "features.npy")).astype(np.float32)
    features /= np.linalg.norm(features, axis=1, keepdims=True)
    tests = [k for k, r in enumerate(rows) if r["role"].endswith("_test") or r["role"] == "val"]
    groups = defaultdict(list)
    for r in rows:
        groups[r["source_group"]].append(r)

    def rank(r):
        return RANK.index(r["role"]) if r["role"] in RANK else 9 if r["role"].endswith("_test") else -1

    def leave(r, other, why):
        moved[f"{r['role']} photo related to {other}, {why}"] += 1
        r["role"], r["why"], r["separated_by"] = "not_used", f"related_to_{other}_photo", ""
    for g in groups.values():
        top = max(map(rank, g))
        name = next(r["role"] for r in g if rank(r) == top)
        for r in g:
            if 0 <= rank(r) < top and r["role"] in ("train", "val", "familiar_test"):
                leave(r, name, "recorded group")
    for link in ds.rows("ml/experiments/v3_shared_x3/data/turned_copies.csv"):
        r, q = sorted((rows[place[link["image_id"]]], rows[place[link["other"]]]), key=rank)
        if 0 <= rank(r) < rank(q) and r["role"] in ("train", "val"):
            leave(r, q["role"], "same picture, also mirrored or turned")
    for start in range(0, len(tests), 512):
        part = tests[start:start + 512]
        like = features[part] @ features.T
        for a, b in zip(*np.nonzero(like >= LINK)):
            r, q = rows[part[a]], rows[b]
            if q is not r and 0 <= rank(q) < rank(r) and q["role"] in ("train", "val"):
                leave(q, r["role"], "picture likeness")

    # Development folds: a whole collection is new, but none of the locked photos is touched.
    fold = {}
    for name, away in (("D1", (SAR, G2)), ("D2", (RIPON, G1))):
        trained = {(r["crop"], r["label"]) for r in rows if r["role"] == "train" and r["source"] not in away}
        for r in rows:
            if r["source"] in LEARN and r["role"] in ("train", "val"):
                known = (r["crop"], r["label"]) in trained
                fold.setdefault(r["image_id"], {})[name] = ("dev_test" if known else "") if r["source"] in away else r["role"]
    for name in ("D1", "D2"):  # the likeness rule holds inside a fold too: two "different" collections can look very much alike
        part = {k: [place[i] for i, f in fold.items() if f[name] == k] for k in ("train", "val", "dev_test")}
        for k in ("train", "val"):
            for i, best in zip(part[k], (features[part[k]] @ features[part["dev_test"]].T).max(1)):
                if best >= LINK:
                    fold[rows[i]["image_id"]][name] = ""
                    moved[f"{name}: {k} photo left out of this fold, like a dev_test photo"] += 1

    classes = sorted({(r["crop"], r["label"]) for r in rows if r["role"] == "train"})
    index = {c: k for k, c in enumerate(classes)}
    known = [{"output": k, "class_id": f"{c}/{lab}", "crop": c, "category": "healthy" if lab == "healthy" else "disease_or_damage", "training_label": lab,
              "original_class_names": sorted({f"{r['source']}: {r['original_class']}" for r in rows if (r["crop"], r["label"]) == (c, lab)})} for (c, lab), k in index.items()]
    keep = ["image_id", "sha256", "crop", "label", "source", "unit", "source_group", "role", "separated_by", "why"]
    for r in rows:
        r["output"] = index.get((r["crop"], r["label"]), "")
        r["v1_learned"] = int(r["source"] in LEARN and r["old_split"] in ("train", "val"))
    line = lambda r, cols: {k: r[k] for k in cols}  # noqa: E731
    write("train_val_manifest.csv", [{**line(r, [*keep, "output"]), "D1": fold[r["image_id"]]["D1"], "D2": fold[r["image_id"]]["D2"]} for r in rows if r["role"] in ("train", "val")])
    write("locked_test_manifest.csv", [line(r, [*keep, "output", "v1_learned"]) for r in rows if r["role"].endswith("_test")])
    write("left_out_manifest.csv", [line(r, keep) for r in rows if r["role"] in ("not_used", "review_first", "decision_first")])
    with open(os.path.join(HERE, "data", "class_map.json"), "w", encoding="utf-8") as f:
        json.dump({"status": "PROPOSED_NOT_TRAINED", "classes": known, "left_out": {f"{c}/{lab}": why for (c, lab), why in AMBIGUOUS.items()} | {f"{c}/{lab}": "disputed_label" for c, lab in DISPUTED}}, f, indent=1)

    # What is left between the parts?
    label = np.array([r["role"] for r in rows])
    links = {}
    for a, b in (("train", "val"), ("train", "familiar_test"), ("train", "unseen_test"), ("val", "familiar_test"), ("val", "unseen_test")):
        A, B = np.flatnonzero(label == a), np.flatnonzero(label == b)
        best = np.concatenate([(features[B[s:s + 512]] @ features[A].T).max(1) for s in range(0, len(B), 512)])
        shared = lambda key: len({rows[i][key] for i in A} & {rows[i][key] for i in B} - {""})  # noqa: E731
        units = {(rows[i]["source"], rows[i]["unit"]) for i in A if rows[i]["unit"]} & {(rows[i]["source"], rows[i]["unit"]) for i in B if rows[i]["unit"]}
        links[f"{a} and {b}"] = {"same_file": shared("sha256"), "same_recorded_group": shared("source_group"), "same_shooting_unit": len(units),
                                 "same_collection": len({rows[i]["source"] for i in A} & {rows[i]["source"] for i in B}), "photos_above_likeness_limit": int((best >= LINK).sum()),
                                 "median_likeness_of_the_nearest": round(float(np.median(best)), 3)}
    old = np.array([r["split"] for r in rows])
    A, B = np.flatnonzero(old == "train"), np.flatnonzero(old == "test_seen_source")
    links["for comparison, X2 train and familiar test"] = {"median_likeness_of_the_nearest": round(float(np.median((features[B] @ features[A].T).max(1))), 3)}
    source, pairs = np.array([r["source"] for r in rows]), {}
    for crop, names in (("cotton", (SAR, RIPON, COSEV, SIX, ZENODO)), ("groundnut", (G1, G2, KENYA))):
        for a in range(len(names)):
            for b in range(a):
                like = features[source == names[a]] @ features[source == names[b]].T
                pairs[f"{names[b]} and {names[a]}"] = {"highest": round(float(like.max()), 3), "pairs_above_limit": int((like >= LINK).sum())}
    per_class = {}
    for c in classes:
        mine = [r for r in rows if (r["crop"], r["label"]) == c]
        count = {role: Counter(r["source"] for r in mine if r["role"] == role) for role in RANK}
        per_class["/".join(c)] = {**{role: dict(v) for role, v in count.items()}, "D1": sum(fold.get(r["image_id"], {}).get("D1") == "dev_test" for r in mine),
                                  "D2": sum(fold.get(r["image_id"], {}).get("D2") == "dev_test" for r in mine),
                                  "shooting_units_in_training": {s: len({r["unit"] for r in mine if r["role"] == "train" and r["source"] == s}) if s in (SAR, G1) else "unknown" for s in count["train"]}}
    summary = {"status": "PROPOSED_NOT_APPROVED", "photos": len(rows), "roles": dict(Counter(label.tolist())), "reasons": dict(Counter(r["why"] for r in rows if r["why"])),
               "by_role_and_source": {f"{a} | {b}": n for (a, b), n in sorted(Counter((r["role"], r["source"]) for r in rows).items())}, "separated_by": {f"{a} | {b}": n for (a, b), n in sorted(Counter(
                   (r["role"], r["separated_by"]) for r in rows if r["role"] in RANK).items())}, "moved": dict(moved), "links": links, "likeness_between_collections": pairs, "folds": {n: dict(Counter(f[n] or "left_out" for f in fold.values())) for n in ("D1", "D2")}, "per_class": per_class,
               "test_photos_that_v1_learned": dict(Counter(r["role"] for r in rows if r["role"].endswith("_test") and r["v1_learned"])),
               "runs_of_10361": {n: {"role": run_role[n], **Counter(r["label"] for r in g1 if r["unit"] == n)} for n in sorted(run_role)},
               "unknown_test": dict(Counter(f"{r['source']} | {r['label']}" for r in rows if r["role"] == "unknown_test"))}
    assert len(place) == len(rows)
    with open(os.path.join(HERE, "data", "split_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=1)
    names = ("train_val_manifest.csv", "locked_test_manifest.csv", "left_out_manifest.csv", "class_map.json", "split_summary.json")
    digest = {}
    for n in names:
        with open(os.path.join(HERE, "data", n), "rb") as f:
            digest[n] = hashlib.sha256(f.read()).hexdigest()
    with open(os.path.join(HERE, "data", "manifest_hashes.json"), "w", encoding="utf-8") as f:
        json.dump(digest, f, indent=1)
    for n in (*names, "manifest_hashes.json"):
        lock(n)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()

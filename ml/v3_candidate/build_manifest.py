"""Find duplicates over all sources, decide the use of every photo, and write the manifest, the review queue and the audit numbers.

    ml/.venv/Scripts/python.exe -m ml.v3_candidate.build_manifest

Uses: train, val (tuning), test_seen_source, holdout_new_source, external_test, unknown_test, two_condition_test, other_crop_test, non_leaf_test,
      not_used, review.
Labels are those of the publishers. No label is changed here.
"""

import csv
import json
import os
import zlib
from collections import Counter, defaultdict

import numpy as np

from ml.pipeline.validation import near_pairs
from ml.v3_candidate import data_sources as ds
from ml.v3_candidate.scan import CACHE

PARTS = ("cotton", "groundnut", "new", "other")
DHASH_BITS, SIMILAR = 5, 0.97   # both must hold: near fingerprint, and nearly the same small grey picture
CLEARLY_SAME = 0.99
MANIFEST = os.path.join(ds.HERE, "data", "dataset_manifest.csv")
FIELDS = ["image_id", "source", "original_filename", "original_path", "crop", "original_class", "label", "dataset_version", "licence", "licence_state",
          "acquisition_date", "verification_status", "split", "in_x0_x1", "in_x2", "reason", "near_duplicate_group", "source_group", "old_split",
          "width", "height", "format", "blur", "sha256"]
NEVER_TRAINED = {"web_blotch", "rosette_virus", "cercospora_leaf_spot", "grey_mildew"}


def load():
    items, thumbs = [], []
    for part in PARTS:
        with open(os.path.join(ds.HERE, "data", f"scan_{part}.csv"), encoding="utf-8") as f:
            items += list(csv.DictReader(f))
        thumbs.append(np.load(os.path.join(CACHE, f"thumbs_{part}.npy")))
    return items, np.concatenate(thumbs)


def first_use(r):
    """(split, reason) before duplicates are looked at."""
    s, label, old = r["source"], r["label"], r["old_split"]
    if r["usable"] != "True":
        return "not_used", "unreadable"
    if s == "wikimedia_commons":
        return "non_leaf_test", ""
    if label == "other_crop":
        return {"train": "train", "val": "val", "test": "other_crop_test"}[old], ""
    if old == "left_out" or old.startswith(("excluded", "quarantined")):
        return ("review", "label_conflict") if old.startswith("quarantined") else ("not_used", "left_out_by_earlier_preparation")
    if s in ("mendeley_sar_cld_2024", "mendeley_cotton_ripon", "groundnut_mendeley_10361", "groundnut_mendeley_1720"):
        if label == "rosette_virus":
            return "not_used", "disputed_rosette_label"
        return {"train": "train", "val": "val", "test": "test_seen_source"}[old], ""
    if label in NEVER_TRAINED:
        return "unknown_test", "disease_the_model_does_not_know"
    if s == "cotton_cosev":
        if label == "two_conditions":
            return "two_condition_test", ""
        if label not in ("healthy", "curl_virus"):
            return "review", "no_matching_class"
        if old == "fold2":
            return "holdout_new_source", ""
        return ("val" if zlib.crc32(r["group"].encode()) % 100 < 18 else "train"), ""
    if s == "groundnut_zenodo_17053222":
        return {"holdout": "holdout_new_source", "fold3": "val"}.get(old, "train"), ""
    return "external_test", ""  # 6hm6pc3y43 and Zenodo 17011709


def join(n, pairs):
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for a, b in pairs:
        parent[find(a)] = find(b)
    return [find(i) for i in range(n)]


def main():
    items, thumbs = load()
    n = len(items)
    usable = [i for i, r in enumerate(items) if r["usable"] == "True"]
    pairs = []
    for a, b in near_pairs([items[i]["dhash"] for i in usable], DHASH_BITS):
        a, b = usable[a], usable[b]
        if items[a]["sha256"] == items[b]["sha256"] or float(thumbs[a] @ thumbs[b]) >= SIMILAR:
            pairs.append((a, b))
    # a second look for turned or slightly cut copies between different sources is made by picture similarity alone
    for start in range(0, n, 1024):
        sim = thumbs[start:start + 1024] @ thumbs.T
        for i, j in zip(*np.nonzero(sim >= CLEARLY_SAME)):
            i, j = int(i) + start, int(j)
            if j > i and items[i]["usable"] == items[j]["usable"] == "True":
                pairs.append((i, j))
    pairs = sorted(set(pairs))
    near = join(n, pairs)
    # photos that belong together: near duplicates, plus the groups that the publisher or the earlier preparation recorded
    named = defaultdict(list)
    for i, r in enumerate(items):
        if r["group"]:
            named[r["source"], r["group"]].append(i)
    groups = join(n, pairs + [(m[0], k) for m in named.values() for k in m[1:]])

    use = [list(first_use(r)) for r in items]
    first, exact = {}, defaultdict(set)
    for i, r in enumerate(items):
        exact[r["sha256"]].add((r["crop"], r["label"]))
    members = defaultdict(list)
    for i in range(n):
        members[near[i]].append(i)
    conflicts = 0
    for m in members.values():
        labels = {(items[i]["crop"], items[i]["label"]) for i in m if items[i]["label"] != "diseased_not_named"}
        if len(labels) > 1:
            conflicts += 1
            for i in m:
                if use[i][0] != "non_leaf_test":
                    use[i] = ["review", "same_photo_has_two_labels"]
    order = ["external_test", "unknown_test", "two_condition_test", "holdout_new_source", "test_seen_source", "other_crop_test", "non_leaf_test", "val", "train"]
    for i, r in enumerate(items):  # the same file twice inside one use counts once
        if use[i][0] in order:
            key = r["sha256"]
            if key in first:
                use[i] = ["not_used", "exact_copy"]
            else:
                first[key] = i
    whole = defaultdict(list)
    for i in range(n):
        whole[groups[i]].append(i)
    moved = Counter()
    for m in whole.values():  # a photo related to a test photo may not be learned from, and tuning beats learning
        uses = {use[i][0] for i in m} & set(order)
        tests = uses - {"train", "val"}
        for i in m:
            if use[i][0] in ("train", "val") and tests:
                moved[f"{use[i][0]} photo related to {sorted(tests)[0]}"] += 1
                use[i] = ["not_used", "related_to_a_test_photo"]
            elif use[i][0] == "train" and "val" in uses:
                moved["train photo related to val"] += 1
                use[i] = ["not_used", "related_to_a_tuning_photo"]
    # an outside photo that also exists in training would make the outside test too easy; the step above already removed the training copy,
    # but V1 has learned the old sources, so such photos leave the outside test as well
    old = {"mendeley_sar_cld_2024", "mendeley_cotton_ripon", "groundnut_mendeley_10361", "groundnut_mendeley_1720"}
    for m in members.values():
        if any(items[i]["source"] in old for i in m):
            for i in m:
                if items[i]["source"] not in old and use[i][0] in order and items[i]["crop"] in ("cotton", "groundnut"):
                    use[i] = ["not_used", "copy_of_a_photo_in_an_old_source"]

    out = []
    for i, r in enumerate(items):
        version, licence, state, _ = ds.SOURCES.get(r["source"], ("see gate_manifest.csv", r["licence"] or "CC BY 4.0", "as published", ""))
        added = r["source"] in ("cotton_cosev", "groundnut_zenodo_17053222")
        fit = use[i][0] in ("train", "val")
        out.append({"image_id": f"v3_{i:05d}", "source": r["source"], "original_filename": os.path.basename(r["path"]), "original_path": r["path"],
                    "crop": r["crop"], "original_class": r["original_class"], "label": r["label"], "dataset_version": version, "licence": licence,
                    "licence_state": state, "acquisition_date": "not_recorded_by_publisher",
                    "verification_status": "PUBLISHER_LABEL_NOT_VERIFIED_BY_PROJECT_EXPERT", "split": use[i][0], "in_x0_x1": int(fit and not added),
                    "in_x2": int(fit), "reason": use[i][1], "near_duplicate_group": near[i] if len(members[near[i]]) > 1 else "",
                    "source_group": groups[i], "old_split": r["old_split"], **{k: r[k] for k in ("width", "height", "format", "blur", "sha256")}})
    with open(MANIFEST, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(out)
    with open(os.path.join(ds.HERE, "data", "review_queue.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, ["image_id", "source", "original_path", "crop", "label", "near_duplicate_group", "reason", "reviewer", "decision", "date"])
        w.writeheader()
        w.writerows({**{k: r[k] for k in w.fieldnames[:7]}, "reviewer": "", "decision": "", "date": ""} for r in out if r["split"] == "review")

    # numbers for the audit document
    table = defaultdict(Counter)
    seen, near_seen = set(), set()
    sizes = defaultdict(list)
    for i, r in enumerate(items):
        k = f"{r['crop'] if r['label'] not in ('other_crop', 'non_leaf') else r['label']} | {r['source']} | {r['label']} | {r['original_class']}"
        table[k]["total"] += 1
        table[k]["unreadable"] += r["usable"] != "True"
        table[k]["exact_copies"] += r["sha256"] in seen
        if len(members[near[i]]) > 1 and r["sha256"] not in seen:
            table[k]["near_duplicates"] += near[i] in near_seen
            near_seen.add(near[i])
        seen.add(r["sha256"])
        table[k]["possible_blur"] += float(r["blur"] or 0) < 100
        table[k][use[i][0]] += 1
        table[k]["format_" + r["format"]] += 1
        sizes[k].append((int(r["width"]), int(r["height"])))
    cross = Counter(tuple(sorted((items[a]["source"], items[b]["source"]))) for a, b in pairs if items[a]["source"] != items[b]["source"])
    by_group = defaultdict(set)
    for i in range(n):
        if use[i][0] in order:
            by_group[groups[i]].add({"train": "train", "val": "val"}.get(use[i][0], "test"))
    summary = {"photos": n, "near_duplicate_pairs": len(pairs), "pairs_between_sources": {" + ".join(k): v for k, v in cross.items()},
               "exact_copies": n - len({r["sha256"] for r in items}), "groups_with_two_labels": conflicts, "moved_for_leakage": dict(moved),
               "groups_shared_after_cleaning": {"train_test": sum({"train", "test"} <= v for v in by_group.values()),
                                                "train_val": sum({"train", "val"} <= v for v in by_group.values()),
                                                "val_test": sum({"val", "test"} <= v for v in by_group.values())},
               "split_counts": dict(Counter(u[0] for u in use)), "reasons": dict(Counter(u[1] for u in use if u[1])),
               "per_class": {k: {**dict(v), "typical_size": "x".join(map(str, Counter(sizes[k]).most_common(1)[0][0])), "different_sizes": len(set(sizes[k]))}
                             for k, v in sorted(table.items())},
               "use_by_label": {f"{s} | {src} | {lab}": c for (s, src, lab), c in
                                sorted(Counter((use[i][0], items[i]["source"], items[i]["label"]) for i in range(n)).items())}}
    with open(os.path.join(ds.HERE, "data", "audit_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps({k: v for k, v in summary.items() if k not in ("per_class",)}, indent=0))


if __name__ == "__main__":
    main()

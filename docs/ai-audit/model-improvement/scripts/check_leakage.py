"""Read-only check: do test photos of V1 and V3 come from the same shooting series as training photos?

    ml/.venv/Scripts/python.exe docs/ai-audit/model-improvement/scripts/check_leakage.py

Two independent signs, both only as totals: (1) camera time stored in the photo, (2) running number in the file name.
Camera names are replaced by letters. No time, place, serial number or file name is written.
"""

import csv
import json
import os
import re
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import numpy as np
from PIL import Image, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))


def table(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def head(path):
    """(seconds or None, camera or None). Only the header is read."""
    if "!" in path:
        return None, None
    try:
        with Image.open(os.path.join(ROOT, path)) as im:
            e = im.getexif()
            when = e.get_ifd(0x8769).get(0x9003)  # the moment of the photo, not the time of a later export
            return (datetime.strptime(str(when)[:19], "%Y:%m:%d %H:%M:%S").timestamp() if when else None), (str(e.get(0x0110)).strip() if e.get(0x0110) else None)
    except (OSError, ValueError, SyntaxError):
        return None, None


def number(path):
    """(text before the number, number) of the last number in the file name"""
    m = re.findall(r"\d+", os.path.splitext(os.path.basename(path))[0])
    return (re.sub(r"\d+", "#", os.path.basename(path)), int(m[-1])) if m and len(m[-1]) < 9 else (None, None)


def nearest(values, x):
    i = int(np.searchsorted(values, x))
    return min((abs(values[j] - x) for j in (i - 1, i) if 0 <= j < len(values)), default=None)


def series(rows, train, test):
    """For each source: how close is the nearest training photo with the same label?"""
    times, numbers = defaultdict(list), defaultdict(list)
    for r in rows:
        if train(r):
            if r["time"]:
                times[r["source"], r["label"]].append(r["time"])
            numbers[r["source"], r["label"], r["stem"]].append(r["number"])
    for v in (*times.values(), *numbers.values()):
        v.sort(key=lambda n: -1 if n is None else n)
    out = {}
    for source in sorted({r["source"] for r in rows if test(r)}):
        part = [r for r in rows if test(r) and r["source"] == source]
        gaps = [g for r in part if r["time"] and (g := nearest(times[r["source"], r["label"]], r["time"])) is not None]
        steps = [g for r in part if r["number"] is not None and numbers[r["source"], r["label"], r["stem"]]
                 and (g := nearest(numbers[r["source"], r["label"], r["stem"]], r["number"])) is not None]
        out[source] = {"test_photos": len(part), "with_camera_time": sum(r["time"] is not None for r in part),
                       "training_photo_within_10_s": sum(g <= 10 for g in gaps), "within_60_s": sum(g <= 60 for g in gaps), "within_10_min": sum(g <= 600 for g in gaps),
                       "median_gap_s": float(np.median(gaps)) if gaps else None, "same_name_pattern_in_training": len(steps),
                       "neighbouring_number_in_training": sum(g <= 1 for g in steps), "number_within_3": sum(g <= 3 for g in steps)}
    return out


def shooting(rows):
    """Days, cameras and shooting series (a new series starts after a break of 10 minutes) of each source with camera times."""
    out = {}
    for source in sorted({r["source"] for r in rows if r["time"]}):
        part = sorted((r for r in rows if r["source"] == source and r["time"]), key=lambda r: r["time"])
        t = np.array([r["time"] for r in part])
        number_of = np.r_[0, np.cumsum(np.diff(t) > 600)]
        per_label, splits = defaultdict(set), defaultdict(set)
        for r, n in zip(part, number_of):
            per_label[r["label"]].add(int(n)), splits[int(n)].add(r["split"])
        out[source] = {"photos_with_time": len(part), "of": sum(r["source"] == source for r in rows), "days": len({datetime.fromtimestamp(x).date() for x in t}),
                       "cameras": len({r["camera"] for r in part}), "series": int(number_of[-1]) + 1, "median_seconds_between_photos": float(np.median(np.diff(t))),
                       "series_per_label": {k: len(v) for k, v in sorted(per_label.items())},
                       "series_with_training_and_test_photos": sum("train" in v and "test_seen_source" in v for v in splits.values())}
    return out


def dhash(path):
    with Image.open(os.path.join(ROOT, path)) as im:
        g = ImageOps.grayscale(im)
        flat = np.asarray(g.resize((9, 8), Image.Resampling.BILINEAR), np.int16)
        return np.packbits((flat[:, 1:] > flat[:, :-1]).ravel())


def near_copies(crop):
    """Closest picture pairs between the training and the test copies of V1 (64 bit picture fingerprint)."""
    rows = [r for r in table(f"ml/datasets/processed/{crop}/metadata.csv") if r["is_augmented"].lower() != "true"]
    with ThreadPoolExecutor(4) as pool:
        h = np.stack(list(pool.map(dhash, [r["processed_image_path"].replace("\\", "/") for r in rows])))
    split = np.array([r["split"] for r in rows])
    bits = np.unpackbits(h, axis=1).astype(np.int16)
    a, b = bits[split == "test"], bits[split == "train"]
    d = (a.sum(1)[:, None] + b.sum(1)[None] - 2 * a @ b.T).min(1)
    sha = defaultdict(set)
    group = defaultdict(set)
    for r in rows:
        sha[r["sha256"]].add(r["split"]), group[r["dup_group_id"]].add(r["split"])
    return {"test_photos": len(a), "training_photos": len(b), "same_file_in_two_splits": sum(len(v) > 1 for v in sha.values()),
            "recorded_group_in_two_splits": sum(len(v) > 1 for v in group.values()),
            "test_photos_with_training_photo_at_distance": {f"<= {n}": int((d <= n).sum()) for n in (0, 2, 4, 6, 8)}}


def main():
    rows = [r for r in table("ml/v3_candidate/data/dataset_manifest.csv") if r["crop"] in ("cotton", "groundnut")]
    with ThreadPoolExecutor(8) as pool:
        for r, (t, camera) in zip(rows, pool.map(head, [r["original_path"] for r in rows])):
            r["time"], r["camera"] = t, camera
            r["stem"], r["number"] = number(r["original_path"])
    letters = {c: f"camera {chr(65 + i)}" for i, c in enumerate(sorted({r["camera"] for r in rows if r["camera"]}, key=str))}
    cameras = defaultdict(Counter)
    for r in rows:
        cameras[r["source"]][letters.get(r["camera"], "not stored")] += 1
    one_source = {}
    for crop in ("cotton", "groundnut"):
        seen = defaultdict(set)
        for r in rows:
            if r["crop"] == crop and r["old_split"] == "train":
                seen[r["label"]].add(r["source"])
        one_source[crop] = {k: sorted(v) for k, v in sorted(seen.items())}
    out = {"V1 test photos against V1 training photos": series(rows, lambda r: r["old_split"] == "train", lambda r: r["old_split"] == "test"),
           "V3 X2 test photos against X2 training photos": series(rows, lambda r: r["split"] == "train" and r["in_x2"] == "1",
                                                                 lambda r: r["split"] in ("test_seen_source", "holdout_new_source")),
           "shooting series": shooting(rows), "camera groups per source": {k: dict(v.most_common(8)) for k, v in cameras.items()}, "sources per class in V1 training": one_source,
           "picture fingerprints, V1": {c: near_copies(c) for c in ("cotton", "groundnut")}}
    with open(os.path.join(HERE, "..", "metrics", "leakage.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

"""Facts per photo source for 01_EXISTING_DATA_AND_SOURCE_AUDIT.md: cameras, days, backgrounds, near copies.

    ml\\.venv\\Scripts\\python.exe docs\\ai-reliability\\generalizable-crop-check\\calculations\\audit_sources.py [--every N]

Reads the photos and changes nothing. Prints totals only: no file names and no positions. About 6 minutes for all photos.
"""
import argparse
import collections
import csv
import hashlib
import io
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageOps

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 4))
Image.MAX_IMAGE_PIXELS = None


def rows(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def photos():
    out = [(r["source_dataset"], r["split"], r["image_path"]) for r in rows("ml/experiments/e5b2/data/gate_manifest.csv") if r["gate_class"] != "non_plant"]
    for name in ("groundnut_zenodo_17053222", "cotton_agml_6hm6pc3y43"):
        out += [(name, r["status"], r["path"]) for r in rows(f"ml/experiments/e7_missing_diseases/data/{name}_manifest.csv")]
    base = os.path.join(ROOT, "ml/datasets/raw/chilli/kaggle/Chilli Plant Diseases Dataset(Augmented)/Chilli Plant Diseases Dataset")
    for part in ("test", "valid"):
        out += [("chilli_kaggle", part, os.path.relpath(os.path.join(d, n), ROOT)) for d, _, names in os.walk(os.path.join(base, part)) for n in sorted(names)]
    return out


def measure(item):
    source, split, path = item
    with open(os.path.join(ROOT, *path.replace("\\", "/").split("/")), "rb") as f:
        raw = f.read()
    im = Image.open(io.BytesIO(raw))
    exif = im.getexif()
    day = str(exif.get_ifd(0x8769).get(36867) or exif.get(306) or "")[:10]
    camera = " ".join(str(exif.get(k) or "").strip("\x00 ") for k in (271, 272)).strip()
    gps = bool(exif.get_ifd(0x8825).get(2))
    im.draft("RGB", (300, 300))
    im = ImageOps.exif_transpose(im).convert("RGB")
    px = im.convert("L").resize((9, 8), Image.Resampling.LANCZOS).tobytes()
    mark = int("".join("1" if px[r * 9 + c] > px[r * 9 + c + 1] else "0" for r in range(8) for c in range(8)), 2)
    a = np.asarray(im.resize((128, 128)), dtype=float)
    edge = np.concatenate([a[:10].reshape(-1, 3), a[-10:].reshape(-1, 3), a[:, :10].reshape(-1, 3), a[:, -10:].reshape(-1, 3)])
    plain = edge.std(0).mean() < 25  # the outer 10 of 128 pixels have nearly one colour
    white = plain and edge.mean() > 150 and (edge.max(1) - edge.min(1)).mean() < 40
    return {"source": source, "split": split, "sha": hashlib.sha256(raw).hexdigest(), "mark": mark, "camera": camera,
            "day": day if day[:2] in ("19", "20") else "", "gps": gps, "plain": plain, "white": white, "light": a.mean()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--every", type=int, default=1, help="only every Nth photo, for a quick check")
    with ThreadPoolExecutor(4) as pool:
        data = list(pool.map(measure, photos()[::parser.parse_args().every]))
    groups = collections.defaultdict(list)
    for r in data:
        groups[r["source"]].append(r)
    for name, g in sorted(groups.items()):
        cameras = collections.Counter(r["camera"] for r in g if r["camera"])
        print(f"{name}: {len(g)} photos, camera known {sum(cameras.values())} ({len(cameras)} models, top {cameras.most_common(2)}), "
              f"{len({r['day'] for r in g if r['day']})} dates, position stored {sum(r['gps'] for r in g)}, plain edge {np.mean([r['plain'] for r in g]):.1%}, "
              f"white edge {np.mean([r['white'] for r in g]):.1%}, brightness {np.median([r['light'] for r in g]):.0f}")
    sources = collections.defaultdict(set)
    for r in data:
        sources[r["sha"]].add(r["source"])
    print("same file in two sources:", sum(len(s) > 1 for s in sources.values()))
    marks, near = np.array([r["mark"] for r in data], dtype=np.uint64), collections.Counter()
    for i in range(len(data)):
        for j in np.nonzero(np.bitwise_count(marks[i] ^ marks[i + 1:]) <= 5)[0] + i + 1:
            a, b = data[i], data[j]
            if a["source"] != b["source"]:
                near[" / ".join(sorted((a["source"], b["source"])))] += 1
            elif a["split"] != b["split"]:
                near[f"{a['source']}: {' / '.join(sorted((a['split'], b['split'])))}"] += 1
    print("near-copy pairs across sources or splits (fingerprints differ by 5 bits or fewer):", dict(near))

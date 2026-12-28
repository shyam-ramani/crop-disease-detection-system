"""Decode every photo completely, measure it, and keep one small copy of the photos that may be used.

    ml/.venv/Scripts/python.exe -m ml.v3_candidate.scan cotton|groundnut|new|other

The parts can run at the same time. Results: data/scan_<part>.csv and data/cache/ (not in Git).
"""

import csv
import hashlib
import io
import os
import shutil
import sys
import time
import warnings
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageFilter, ImageOps

from ml.datasets.audit.image_analyzer import compute_dhash
from ml.v3_candidate import data_sources as ds

CACHE = os.path.join(ds.HERE, "data", "cache")
FIELDS = ["source", "crop", "original_class", "label", "path", "old_split", "group", "note", "licence", "sha256", "bytes", "usable", "reason", "width",
          "height", "format", "dhash", "blur", "capture_hint"]


def blur(im):  # the same measure as ml.datasets.audit.image_analyzer.compute_blur_score, only faster
    small = im.convert("L")
    small.thumbnail((256, 256), Image.Resampling.BILINEAR)
    return float(np.asarray(small.filter(ImageFilter.Kernel((3, 3), [0, 1, 0, 1, -4, 1, 0, 1, 0], scale=1, offset=128)), dtype=np.float64).var())


def scan(r):
    out = {**r, "usable": False, "reason": "", "capture_hint": ds.capture_hint(r["path"])}
    thumb = np.zeros(1024, np.float32)
    try:
        data = ds.read_bytes(r["path"])
        out.update(sha256=hashlib.sha256(data).hexdigest(), bytes=len(data))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            with Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP", "BMP", "TIFF"]) as im:
                im.load()
                up = ImageOps.exif_transpose(im)
                out.update(width=up.width, height=up.height, format=im.format)
                up = up.convert("RGB")
        small = up.copy()
        scale = 256 / min(up.size)
        if scale < 1:
            small = up.resize((max(256, round(up.width * scale)), max(256, round(up.height * scale))), Image.Resampling.BILINEAR)
        out.update(usable=True, dhash=str(compute_dhash(up)), blur=round(blur(up), 1))
        grey = np.asarray(small.convert("L").resize((32, 32), Image.Resampling.BILINEAR), np.float32).ravel()
        grey -= grey.mean()
        thumb = grey / max(1e-6, np.linalg.norm(grey))
        copy = os.path.join(CACHE, out["sha256"][:2], out["sha256"] + ".jpg")
        if not os.path.exists(copy):
            os.makedirs(os.path.dirname(copy), exist_ok=True)
            small.save(copy, quality=92)
    except Exception as exc:
        out["reason"] = f"unreadable:{type(exc).__name__}"
    return out, thumb


def main(part):
    if shutil.disk_usage(ds.ROOT).free < 6e9:
        sys.exit("STOP: less than 6 GB free")
    made = {"cotton": lambda: ds.old_sources("cotton"), "groundnut": lambda: ds.old_sources("groundnut"), "new": ds.new_sources,
            "other": ds.other_photos}[part]()
    items, start = list(made), time.time()
    with ThreadPoolExecutor(4) as pool:
        done = list(pool.map(scan, items))
    with open(os.path.join(ds.HERE, "data", f"scan_{part}.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(d for d, _ in done)
    np.save(os.path.join(CACHE, f"thumbs_{part}.npy"), np.stack([t for _, t in done]))
    print(part, len(done), "photos,", sum(not d["usable"] for d, _ in done), "unreadable,", round(time.time() - start), "s")


if __name__ == "__main__":
    main(sys.argv[1])

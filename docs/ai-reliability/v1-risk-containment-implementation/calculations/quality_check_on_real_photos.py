"""What does the poor-photo warning do to real photos, and what if it looked at the whole photo?

Read-only. Needs the local datasets (not in Git). Prints totals only, no file names. Takes about a minute.
Run from the repository root:
  ai-service\\venv\\Scripts\\python.exe docs\\ai-reliability\\v1-risk-containment-implementation\\calculations\\quality_check_on_real_photos.py
Add --every 1 for all photos (several minutes); the default reads every third photo of the larger groups.
"""

import argparse
import os
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "ml", "evaluation"))
import crop_check_guard_trial as trial  # noqa: E402  also puts the service on the import path

from app.core.errors import ServiceError  # noqa: E402
from app.services.quality import load_quality_config, quality_warnings  # noqa: E402
from app.utils.image_validation import decode_rgb  # noqa: E402

CONFIG = load_quality_config(trial.staging.DEFAULT_ARTIFACTS_DIR)


def whole_photo_warnings(image, crop):
    """The same measures and limits on what V1 really sees: the whole photo squeezed to 224 x 224."""
    from PIL import Image
    gray = np.asarray(image.resize((224, 224), Image.Resampling.BILINEAR).convert("L"), dtype=np.float64)
    p = np.pad(gray, 1, mode="symmetric")
    sharpness = np.var(p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] - 4.0 * gray)
    out = ["BLURRY"] if sharpness < CONFIG["blur_min_by_crop"][crop] else []
    if gray.mean() < CONFIG["luma_min"]:
        out.append("TOO_DARK")
    elif gray.mean() > CONFIG["luma_max"]:
        out.append("OVEREXPOSED")
    return out


def measure(photo):
    try:
        image, _ = decode_rgb(photo.sample.read())
    except ServiceError:
        return photo, None, None, 0.0
    seen = min(image.size) / max(image.size) * (224 / 256) ** 2
    return photo, quality_warnings(image, photo.true_crop, CONFIG), whole_photo_warnings(image, photo.true_crop), seen


parser = argparse.ArgumentParser()
parser.add_argument("--every", type=int, default=3)
every = parser.parse_args().every
photos = trial.genuine() + trial.new_location()
fair = [p for p in photos if p.group == "A_independent"]
photos = fair + [p for p in photos if p.group != "A_independent"][::every]
table = defaultdict(Counter)
shares = []
with ThreadPoolExecutor(4) as pool:
    for photo, centre, whole, seen in pool.map(measure, photos):
        row = table[(photo.group, photo.true_crop)]
        if centre is None:
            row["unreadable"] += 1
            continue
        shares.append(seen)
        row["photos"] += 1
        row["centre warns"] += bool(centre)
        row["whole warns"] += bool(whole)
        row["only centre"] += bool(centre) and not whole
        row["only whole"] += bool(whole) and not centre
        for w in centre:
            row[f"centre {w}"] += 1
for key, row in sorted(table.items()):
    print(*key, dict(row))
print(f"share of the photo that the check looks at: lowest {min(shares):.0%}, median {np.median(shares):.0%}, highest {max(shares):.0%}")

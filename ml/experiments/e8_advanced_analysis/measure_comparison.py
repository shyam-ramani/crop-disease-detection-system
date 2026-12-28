"""Step 4: when may two photos count as "the same leaf", and how much does the colour value change without any real change?

    ai-service\\venv\\Scripts\\python.exe ml\\experiments\\e8_advanced_analysis\\measure_comparison.py [--write]

There is no plant with photos of several days. So "the same leaf" is ONE photo changed by software (angle, size, light, crop), and
"another leaf" is another photo of the same class and source. Real second photos will be harder. --write puts the limits into limits.json.
"""

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageEnhance, ImageOps

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.abspath(os.path.join(_HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(_ROOT, "ai-service"), _ROOT]
from app.services.image_analysis.progression import discoloured, line_up, same_light  # noqa: E402
from ml.experiments.e8_advanced_analysis.photos import fitting_photos, full_path  # noqa: E402

LIMITS = os.path.join(_ROOT, "ai-service", "app", "services", "image_analysis", "limits.json")
PHOTOS = 160


def warm(im, factor):
    r, g, b = im.split()
    return Image.merge("RGB", (r.point(lambda v: min(255, int(v * factor))), g, b.point(lambda v: int(v / factor))))


def zoom(im, share):
    w, h = im.size
    dx, dy = int(w * (1 - share) / 2), int(h * (1 - share) / 2)
    return im.crop((dx, dy, w - dx, h - dy))


CHANGES = {
    "turned 10 degrees": lambda im: im.rotate(10, Image.Resampling.BILINEAR, fillcolor=(128, 128, 128)),
    "turned 30 degrees": lambda im: im.rotate(30, Image.Resampling.BILINEAR, fillcolor=(128, 128, 128)),
    "closer, 80 percent visible": lambda im: zoom(im, 0.8),
    "darker": lambda im: ImageEnhance.Brightness(im).enhance(0.7),
    "brighter": lambda im: ImageEnhance.Brightness(im).enhance(1.25),
    "slightly warmer light": lambda im: warm(im, 1.05),
    "much warmer light": lambda im: warm(im, 1.15),
    "turned 90 degrees": lambda im: im.rotate(90, expand=True),
    "turned 8 degrees, closer, darker, warmer": lambda im: warm(ImageEnhance.Brightness(zoom(im.rotate(8, Image.Resampling.BILINEAR), 0.85)).enhance(0.8), 1.05),
    "smaller photo": lambda im: im.resize((im.width // 2, im.height // 2), Image.Resampling.BILINEAR),
}


def spots(im, share):
    """Brown squares on a part of the photo: the only case with a known real change."""
    out, side = im.copy(), max(8, min(im.size) // 10)
    rng = np.random.default_rng(1)
    for y in range(0, im.height, side):
        for x in range(0, im.width, side):
            if rng.random() < share:
                out.paste(Image.new("RGB", (side, side), (120, 75, 40)), (x, y))
    return out


def read(path):
    with Image.open(full_path(path)) as im:
        im.draft("RGB", (640, 640))
        rgb = ImageOps.exif_transpose(im).convert("RGB")
    rgb.thumbnail((640, 640))
    return rgb


def values(before, after):
    fit = line_up(before, after)
    if "shared" not in fit:
        return -1.0, 0.0, None, 0.0
    (a, la), (b, lb) = discoloured(same_light(fit["moved"], fit["new"], fit["shared"]), fit["shared"]), discoloured(fit["new"], fit["shared"])
    return fit["similarity"], fit["shared_share"], None if a is None or b is None else b - a, min(la, lb)


def main():
    pool_of = fitting_photos("val")
    picks = [pool_of[i] for i in sorted(np.random.default_rng(42).choice(len(pool_of), PHOTOS, replace=False))]
    by_class = {}
    for p in pool_of:
        by_class.setdefault(p[:2], []).append(p[2])

    def one(item):
        crop, label, path = item
        photo = read(path)
        out = {name: values(photo, f(photo)) for name, f in CHANGES.items()}
        out.update({f"brown patches on {n} percent": values(photo, spots(photo, n / 100)) for n in (10, 20, 30)})
        others = [p for p in by_class[(crop, label)] if p != path]
        for n in range(3):
            out[f"another leaf {n}"] = values(read(others[(len(path) * 31 + 7 * n) % len(others)]), photo)
        return out

    with ThreadPoolExecutor(5) as pool:
        found = list(pool.map(one, picks))
    others = np.array([r[k][0] for r in found for k in r if k.startswith("another")])
    similarity = round(float(np.percentile(others, 99.5)) + 0.02, 2)
    share, leaf = 0.5, 0.2

    def usable(k):
        return [r[k] for r in found if r[k][0] >= similarity and r[k][1] >= share and r[k][2] is not None and r[k][3] >= leaf]

    accepted = {k: usable(k) for k in CHANGES}
    calm = [abs(v[2]) for k, vs in accepted.items() for v in vs]
    noise = round(float(np.percentile(calm, 99)), 3)
    result = {
        "photos": len(found), "limit_status": "NOT_APPROVED",
        "limits": {"similarity_min": similarity, "shared_share_min": share, "leaf_share_min": leaf, "change_noise": noise},
        "same_leaf": {k: {"accepted": len(v), "median_similarity": round(float(np.median([r[k][0] for r in found])), 3),
                          "wrongly_called_a_change": sum(abs(x[2]) > noise for x in v)} for k, v in accepted.items()},
        "known_change": {k: {"accepted": len(v), "found_as_worse": sum(x[2] > noise for x in v), "called_better": sum(x[2] < -noise for x in v)}
                         for k in found[0] if k.startswith("brown") for v in [usable(k)]},
        "another_leaf": {"pairs": len(others), "accepted": int(sum(r[k][0] >= similarity and r[k][1] >= share for r in found for k in r if k.startswith("another"))),
                         "highest_similarity": round(float(others.max()), 3)}}
    print(json.dumps(result, indent=1))
    if "--write" in sys.argv:
        with open(LIMITS, encoding="utf-8") as f:
            limits = json.load(f)
        limits["comparison"] = result["limits"]
        for path, content in ((LIMITS, limits), (os.path.join(_HERE, "comparison_results.json"), result)):
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                json.dump(content, f, indent=2)
                f.write("\n")


if __name__ == "__main__":
    main()

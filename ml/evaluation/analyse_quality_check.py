"""How reliable is the photo check of V1? Analysis only: no limit and no image processing of the service is changed.

    ai-service\\venv\\Scripts\\python.exe ml\\evaluation\\analyse_quality_check.py stored
    ai-service\\venv\\Scripts\\python.exe ml\\evaluation\\analyse_quality_check.py photos --part 1/2
    ai-service\\venv\\Scripts\\python.exe ml\\evaluation\\analyse_quality_check.py simulate

stored    Do V1's warnings go along with wrong labels? Uses stored answers and opens no photo.
photos    The same measures on the middle of the photo (live), on the whole photo at the same scale, and on the whole photo
          squeezed to the model's 224 x 224. Real photos only. Nobody has judged their sharpness, so no result says "right".
simulate  Software-made defects on real photos. They show what the check can and cannot see. They are not evidence about real
          poor photos and must never be added to it.
Prints totals and photo codes only, no file names.
"""

import argparse
import hashlib
import json
import os
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

import crop_check_guard_trial as trial  # also puts the service on the import path
import staging_trial as staging

import torch

from app.core.errors import ServiceError
from app.services.quality import compute_224_quality_metrics_numpy, load_quality_config, quality_warnings
from app.utils.image_validation import decode_rgb

CONFIG = load_quality_config(staging.DEFAULT_ARTIFACTS_DIR)
V1_RUN = os.path.join(staging.DEFAULT_OUTPUT_ROOT, "v1-20261226T124929Z-68629c2f", "predictions.csv")
WARNINGS = ("BLURRY", "TOO_DARK", "OVEREXPOSED")


def measures(gray):
    """The service's two measures, on any gray picture."""
    p = np.pad(gray, 1, mode="symmetric")
    edges = p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] - 4.0 * gray
    return float(np.var(edges)), float(gray.mean())


def warns(sharpness, light, crop):
    out = ["BLURRY"] if sharpness < CONFIG["blur_min_by_crop"][crop] else []
    return out + (["TOO_DARK"] if light < CONFIG["luma_min"] else ["OVEREXPOSED"] if light > CONFIG["luma_max"] else [])


def views(image):
    """name -> (sharpness, light)."""
    live = compute_224_quality_metrics_numpy(image)
    scale = 256 / min(image.size)
    same = image.resize([max(1, round(s * scale)) for s in image.size], Image.Resampling.BILINEAR)
    squeezed = image.resize((224, 224), Image.Resampling.BILINEAR)
    gray = {n: np.asarray(im.convert("L"), dtype=np.float64) for n, im in (("whole", same), ("squeezed", squeezed))}
    return {"middle": (live["laplacian_var"], live["mean_luma"]), **{n: measures(g) for n, g in gray.items()}}


def share_seen(size):
    """Part of the photo's area that the check looks at."""
    return min(size) / max(size) * (224 / 256) ** 2


# ---------------------------------------------------------------- stored answers

def stored():
    with open(V1_RUN, encoding="utf-8") as f:
        import csv
        rows = [r for r in csv.DictReader(f) if r["photo_set"] == "labelled" and r["photo_v1_split"] == "test"]
    out = {}
    for crop in staging.CROPS:
        for name, part in (("warned", True), ("not_warned", False)):
            mine = [r for r in rows if r["photo_crop"] == crop and bool(set(r["reasons"].split("|")) & set(WARNINGS)) == part]
            wrong = [r for r in mine if r["label"] != r["photo_truth"]]
            out[f"{crop} {name}"] = {"photos": len(mine), "label_differs_from_publisher": len(wrong), "confidence_0.70_or_more": sum(float(r["confidence"]) >= 0.7 for r in mine),
                                     "sure_and_differs": sum(float(r["confidence"]) >= 0.7 for r in wrong),
                                     "warnings": dict(Counter(w for r in mine for w in r["reasons"].split("|") if w in WARNINGS))}
    return out


# ---------------------------------------------------------------- real photos

def real_photos(every):
    chosen = trial.genuine() + trial.new_location()
    fair = [p for p in chosen if p.group == "A_independent"]
    rest = defaultdict(list)
    for p in chosen:
        if p.group != "A_independent":
            rest[p.group].append(p)
    return fair + [p for name in sorted(rest) for p in rest[name][::every]]


def measure(photo):
    raw = photo.sample.read()
    code = hashlib.sha256(raw).hexdigest()[:8]
    try:
        image, _ = decode_rgb(raw)
    except ServiceError as exc:
        return {"code": code, "group": photo.group, "crop": photo.true_crop, "error": exc.error_code}
    seen = views(image)
    assert warns(*seen["middle"], photo.true_crop) == quality_warnings(image, photo.true_crop, CONFIG)
    return {"code": code, "group": photo.group, "crop": photo.true_crop, "source": photo.sample.source, "seen": share_seen(image.size), "views": seen,
            "warns": {n: warns(*v, photo.true_crop) for n, v in seen.items()}}


def summarise(rows):
    good = [r for r in rows if "error" not in r]
    flagged = {n: {r["code"] for r in good if r["warns"][n]} for n in ("middle", "whole", "squeezed")}
    table = defaultdict(Counter)
    for r in good:
        t = table[f"{r['group']} {r['crop']}"]
        t["photos"] += 1
        for n in flagged:
            t[n] += bool(r["warns"][n])
    ratio = {n: round(float(np.median([r["views"][n][0] / max(r["views"]["middle"][0], 1e-9) for r in good])), 2) for n in ("whole", "squeezed")}
    return {"photos": len(good), "unreadable": len(rows) - len(good), "share_seen": {n: round(float(f([r["seen"] for r in good])), 3) for n, f in (("lowest", min), ("median", np.median), ("highest", max))},
            "warned": {n: len(v) for n, v in flagged.items()},
            "warned_by_kind": {n: dict(Counter(w for r in good for w in r["warns"][n])) for n in flagged},
            "middle_only_not_whole": len(flagged["middle"] - flagged["whole"]), "whole_only_not_middle": len(flagged["whole"] - flagged["middle"]),
            "middle_only_not_squeezed": len(flagged["middle"] - flagged["squeezed"]), "squeezed_only_not_middle": len(flagged["squeezed"] - flagged["middle"]),
            "median_sharpness_compared_with_middle": ratio, "by_group": {k: dict(v) for k, v in sorted(table.items())}}


# ---------------------------------------------------------------- software-made defects

def _middle_box(size):
    w, h = size
    side = min(size) * 224 / 256
    return tuple(round(v) for v in ((w - side) / 2, (h - side) / 2, (w + side) / 2, (h + side) / 2))


def defects(image):
    """name -> picture. The photo is first reduced to at most 1,024 pixels, so the same blur means the same on every photo."""
    image = image.copy()
    image.thumbnail((1024, 1024))
    soft = image.filter(ImageFilter.GaussianBlur(max(image.size) / 60))
    box = _middle_box(image.size)
    edges_soft, middle_soft, shadow, covered = soft.copy(), image.copy(), image.copy(), image.copy()
    edges_soft.paste(image.crop(box), box[:2])
    middle_soft.paste(soft.crop(box), box[:2])
    w, h = image.size
    half = (0, 0, w, h // 2)
    shadow.paste(ImageEnhance.Brightness(image.crop(half)).enhance(0.2), half[:2])
    covered.paste((120, 90, 70), (round(w * .3), round(h * .3), round(w * .7), round(h * .7)))
    far = Image.new("RGB", image.size, (110, 85, 65))  # the whole photo made small on plain brown: a leaf too far away
    small = image.resize((w // 4, h // 4), Image.Resampling.LANCZOS)
    far.paste(small, ((w - w // 4) // 2, (h - h // 4) // 2))
    return {"unchanged": image, "blur everywhere": soft, "blur in the middle only": middle_soft, "blur outside the middle only": edges_soft,
            "very dark": ImageEnhance.Brightness(image).enhance(0.15), "too bright": ImageEnhance.Brightness(image).enhance(4),
            "deep shadow on the upper half": shadow, "middle 16% covered": covered, "subject at a quarter of its size": far}


def simulate(count, workers):
    fair = [p for p in real_photos(10 ** 9) if p.group == "A_independent"]
    fair = [fair[i * len(fair) // count] for i in range(min(count, len(fair)))]
    v1 = staging.StagingEvaluator("v1")

    def one(photo):
        image, _ = decode_rgb(photo.sample.read())
        out = {}
        for name, picture in defects(image).items():
            answer = trial.v1_routes._build_response(v1.manager.get_predictor(photo.true_crop), "", "x", picture, photo.true_crop, CONFIG)
            out[name] = (bool(answer.quality_warnings), answer.predicted_class, answer.prediction_status)
        return out

    with ThreadPoolExecutor(workers) as pool:
        rows = list(pool.map(one, fair))
    v1.verify_unchanged()
    return {"photos": len(rows), "note": "SOFTWARE-MADE DEFECTS. Not real poor photos.",
            "defects": {name: {"warned": sum(r[name][0] for r in rows), "label_changed": sum(r[name][1] != r["unchanged"][1] for r in rows),
                               "accepted": sum(r[name][2] == "ACCEPTED" for r in rows),
                               "accepted_with_a_changed_label": sum(r[name][2] == "ACCEPTED" and r[name][1] != r["unchanged"][1] for r in rows),
                               "accepted_as_healthy_after_change": sum(r[name][2] == "ACCEPTED" and r[name][1] == "healthy" != r["unchanged"][1] for r in rows)}
                        for name in rows[0]}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("stored", "photos", "simulate"))
    parser.add_argument("--every", type=int, default=1, help="photos: use only every Nth photo outside the fair group")
    parser.add_argument("--part", default="1/1", help="photos: K/N, to share the work between processes")
    parser.add_argument("--count", type=int, default=60, help="simulate: number of fair photos")
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--rows", help="photos: write one JSON row per photo to this new file")
    parser.add_argument("--join", nargs="+", help="photos: summarise these row files instead of opening photos")
    args = parser.parse_args(argv)
    torch.set_num_threads(1)
    if args.command == "stored":
        result = stored()
    elif args.command == "simulate":
        result = simulate(args.count, args.workers)
    else:
        if args.join:
            rows = [json.loads(line) for name in args.join for line in open(name, encoding="utf-8")]
        else:
            k, n = map(int, args.part.split("/"))
            with ThreadPoolExecutor(args.workers) as pool:
                rows = list(pool.map(measure, real_photos(args.every)[k - 1::n]))
        if args.rows:
            with open(args.rows, "x", encoding="utf-8", newline="\n") as f:
                f.writelines(json.dumps(r) + "\n" for r in rows)
        result = summarise(rows)
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()

"""Step 5: what does the whole chain change compared with V1 alone? Also: does the heat map show the part that matters?

    ai-service\\venv\\Scripts\\python.exe ml\\experiments\\e8_advanced_analysis\\evaluate_chain.py [photos per group and crop]

Uses the service's own code on the processor. "Right" means "same as the publisher's label". Nothing here comes from Gujarat.
"""

import collections
import json
import os
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.abspath(os.path.join(_HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(_ROOT, "ai-service"), _ROOT]
import torch  # noqa: E402

from app.core.config import Settings  # noqa: E402
from app.services.image_analysis.localization import SHOWN_FROM, Look  # noqa: E402
from app.services.image_analysis.models import AnalysisModels  # noqa: E402
from app.services.image_analysis.orchestrator import analyse  # noqa: E402
from app.services.model_manager import ModelManager  # noqa: E402
from app.services.quality import load_quality_config  # noqa: E402
from app.utils.image_validation import decode_rgb  # noqa: E402
from ml.experiments.e8_advanced_analysis.photos import full_path, photo_sets  # noqa: E402

CHECKS = {"crop signal": {"NOT_RECOGNISED_AS_PLANT", "NOT_RECOGNISED_AS_CHOSEN_CROP", "CROP_UNCERTAIN"}, "unfamiliar photo": {"UNFAMILIAR_PHOTO"},
          "second model": {"SECOND_MODEL_DISAGREES", "SECOND_MODEL_UNSURE"}, "enhanced copy": {"ENHANCED_COPY_DIFFERS"}}


POOR = {
    "made poor by software: blurred": lambda im: im.filter(ImageFilter.GaussianBlur(max(im.size) / 100)),
    "made poor by software: dark": lambda im: ImageEnhance.Brightness(im).enhance(0.15),
    "made poor by software: too bright": lambda im: im.point(lambda v: min(255, int(v * 0.5 + 170))),
}


def covered(rgb, fields, shape):
    """The photo with some fields of the map painted in the average colour."""
    a = np.asarray(rgb).copy()
    average, (h, w) = a.mean((0, 1)).astype(np.uint8), a.shape[:2]
    for r, c in fields:
        a[r * h // shape[0]:(r + 1) * h // shape[0], c * w // shape[1]:(c + 1) * w // shape[1]] = average
    return Image.fromarray(a)


def heat_check(predictor, rgb, label, rng):
    """How far does the score of the class fall if the shown part is covered, and if as many other fields are covered?"""
    heat = Look(predictor, rgb).heat_map(label)
    shown = [tuple(f) for f in np.argwhere(heat >= SHOWN_FROM)]
    rest = [tuple(f) for f in np.argwhere(heat < SHOWN_FROM)]
    if not heat.any() or len(rest) < len(shown):
        return None
    index = predictor.class_names.index(label)

    def share(im):
        with torch.no_grad():
            return float(torch.softmax(predictor.model(predictor.transform(im).unsqueeze(0))[0], 0)[index])

    base, small = share(rgb), rgb
    other = [rest[i] for i in rng.choice(len(rest), len(shown), replace=False)]
    return base - share(covered(small, shown, heat.shape)), base - share(covered(small, other, heat.shape))


def main(limit):
    torch.set_num_threads(2)
    s = Settings()
    v1 = ModelManager("cpu")
    v1.load_all()
    extra = AnalysisModels(s.models_dir, s.reliability_artifacts_dir, s.reliability_gate_config_relpath, "cpu", v1.registry)
    assert extra.crop_signal and len(extra.second) == 2 and not v1.errors
    cfg = load_quality_config(s.reliability_artifacts_dir)
    groups = collections.defaultdict(list)
    for group, crop, label, path in photo_sets():
        groups[(group, crop)].append((label, path))
    for crop in ("cotton", "groundnut"):  # the same photos three times, so that only the damage differs
        for name in POOR:
            groups[(name, crop)] = groups[("same sources, unseen by V1 and ResNet18", crop)][:20]
    todo = []
    for (group, crop), items in sorted(groups.items()):
        n = min(limit, len(items))
        todo += [(group, crop, *items[i]) for i in sorted(np.random.default_rng(42).choice(len(items), n, replace=False))]

    def one(job):
        number, (group, crop, label, path) = job
        with open(full_path(path), "rb") as f:
            rgb, _ = decode_rgb(f.read())
        rgb = POOR[group](rgb) if group in POOR else rgb
        predictor = v1.get_predictor(crop)
        a = analyse(predictor, v1.model_version(crop), extra, cfg, None, rgb, crop)
        added = {r for t in a.trace for r in t.reasons}
        # V1 alone accepts exactly if none of its own reasons is there.
        out = {"group": group, "crop": crop, "v1_accepts": not set(a.decision_reasons) - added, "accepts": a.final_status == "ACCEPTED",
               "right": a.disease_analysis.predicted_class == label, "stopped_by": [k for k, v in CHECKS.items() if v & added],
               "category": a.disease_analysis.unknown.category, "copy": a.image_analysis.enhanced_result,
               "missing": sum(t.status in ("FAILED", "NOT_AVAILABLE") for t in a.trace)}
        if group.startswith("same sources") and out["right"] and a.disease_analysis.predicted_class != "healthy":
            out["heat"] = heat_check(predictor, rgb, label, np.random.default_rng(number))
        return out

    t0 = time.time()
    with ThreadPoolExecutor(4) as pool:
        found = list(pool.map(one, enumerate(todo)))

    table = []
    for key in sorted({(f["group"], c) for f in found for c in (f["crop"], "both")}):
        mine = [f for f in found if f["group"] == key[0] and key[1] in (f["crop"], "both")]
        named = [f for f in mine if f["v1_accepts"]]
        row = {"group": key[0], "crop": key[1], "photos": len(mine),
               "v1_right": sum(f["right"] for f in named), "v1_wrong": sum(not f["right"] for f in named),
               "chain_right": sum(f["right"] for f in named if f["accepts"]), "chain_wrong": sum(not f["right"] for f in named if f["accepts"]),
               "wrong_stopped_by": {k: sum(k in f["stopped_by"] for f in named if not f["right"]) for k in CHECKS},
               "right_stopped_by": {k: sum(k in f["stopped_by"] for f in named if f["right"]) for k in CHECKS},
               "categories": dict(collections.Counter(f["category"] for f in mine)), "corrected_copy": dict(collections.Counter(f["copy"] for f in mine))}
        table.append(row)
        if key[1] == "both":
            print(f"{key[0]:44} n={len(mine):4} V1 {row['v1_right']}/{row['v1_wrong']} chain {row['chain_right']}/{row['chain_wrong']} {row['wrong_stopped_by']} {row['corrected_copy']}")
    heat = [f["heat"] for f in found if f.get("heat")]
    heat_result = {"photos": len(heat), "median_fall_if_the_shown_part_is_covered": round(statistics.median(h[0] for h in heat), 3),
                   "median_fall_if_other_fields_are_covered": round(statistics.median(h[1] for h in heat), 3),
                   "shown_part_matters_more": sum(h[0] > h[1] for h in heat)}

    # Times: one photo after another, all threads, as in the service.
    torch.set_num_threads(6)
    times, total = collections.defaultdict(list), []
    for group, crop, _, path in [t for t in todo if t[0].startswith("same sources")][::8]:
        with open(full_path(path), "rb") as f:
            rgb, _ = decode_rgb(f.read())
        a = analyse(v1.get_predictor(crop), "1.0.0", extra, cfg, None, rgb, crop)
        total.append(a.inference_time_ms)
        for t in a.trace:
            times[t.step].append(t.duration_ms)
    result = {
        "limit_status": "NOT_APPROVED", "photos": len(found), "steps_missing": sum(f["missing"] for f in found), "seconds": round(time.time() - t0),
        "table": table, "heat_map": heat_result,
        "time_ms": {"photos": len(total), "median": round(statistics.median(total), 1), "p95": round(float(np.percentile(total, 95)), 1),
                    "median_by_step": {k: round(statistics.median(v), 1) for k, v in times.items()}}}
    print(json.dumps({k: result[k] for k in ("photos", "steps_missing", "seconds", "heat_map", "time_ms")}))
    with open(os.path.join(_HERE, "chain_results.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 100)

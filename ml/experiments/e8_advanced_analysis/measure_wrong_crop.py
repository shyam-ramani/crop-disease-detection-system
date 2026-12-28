"""How often does V1 name a disease although the wrong crop was chosen, and would a rule without a new model stop it?

    ai-service\\venv\\Scripts\\python.exe ml\\experiments\\e8_advanced_analysis\\measure_wrong_crop.py [photos per group and crop]

Runs the real answer of /predict/{crop} on the processor, for both crops. It changes no model, no limit and no setting. The rules were written down
before the run and are only compared. "Right" means "same as the publisher's label". Nothing here comes from Gujarat.
"""

import collections
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.abspath(os.path.join(_HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(_ROOT, "ai-service"), _ROOT]
import torch  # noqa: E402

from app.api.routes import _build_response  # noqa: E402
from app.core.config import Settings  # noqa: E402
from app.services.model_manager import ModelManager  # noqa: E402
from app.services.quality import load_quality_config  # noqa: E402
from app.utils.image_validation import decode_rgb  # noqa: E402
from ml.experiments.e8_advanced_analysis.photos import CROPS, full_path, photo_sets  # noqa: E402

# Each rule says when a result that V1 accepts today would still be shown.
RULES = {
    "today": lambda mine, other: True,
    "limit 0.80": lambda mine, other: mine.confidence >= 0.80,
    "limit 0.90": lambda mine, other: mine.confidence >= 0.90,
    "limit 0.95": lambda mine, other: mine.confidence >= 0.95,
    "limit 0.99": lambda mine, other: mine.confidence >= 0.99,
    "model of the other crop is less sure": lambda mine, other: other.confidence < mine.confidence,
    "model of the other crop accepts nothing": lambda mine, other: other.prediction_status != "ACCEPTED",
}


def jobs(limit):
    groups = collections.defaultdict(list)
    for group, crop, label, path in photo_sets():
        if group.startswith("same sources"):
            groups[("right crop, same sources", crop)].append((label, path))
            groups[("wrong crop, same sources", CROPS[1 - CROPS.index(crop)])].append((None, path))
        elif group in ("new source, known disease", "new source, wrong crop chosen", "other crops"):
            name = {"new source, known disease": "right crop, new source", "new source, wrong crop chosen": "wrong crop, new source"}.get(group, group)
            groups[(name, crop)].append((label, path))
    for number, ((group, crop), items) in enumerate(sorted(groups.items())):
        for i in sorted(np.random.default_rng(2026 + number).choice(len(items), min(limit, len(items)), replace=False)):
            yield group, crop, *items[i]


def main(limit):
    torch.set_num_threads(2)
    settings, manager = Settings(), ModelManager("cpu")
    manager.load_all()
    assert not manager.errors
    quality = load_quality_config(settings.reliability_artifacts_dir)

    def one(job):
        group, crop, label, path = job
        with open(full_path(path), "rb") as f:
            rgb, _ = decode_rgb(f.read())
        mine, other = (_build_response(manager.get_predictor(c), manager.model_version(c), "x", rgb, c, quality) for c in (crop, CROPS[1 - CROPS.index(crop)]))
        named = mine.prediction_status == "ACCEPTED"
        return group, crop, mine.predicted_class == label, {name: named and rule(mine, other) for name, rule in RULES.items()}, mine.crop_identity_checked

    start = time.time()
    with ThreadPoolExecutor(4) as pool:
        found = list(pool.map(one, jobs(limit)))
    table = []
    for group in sorted({f[0] for f in found}):
        for crop in (*CROPS, "both"):
            part = [f for f in found if f[0] == group and crop in (f[1], "both")]
            table.append({"group": group, "chosen_crop": crop, "photos": len(part),
                          "named": {rule: {"right": sum(f[3][rule] and f[2] for f in part), "wrong": sum(f[3][rule] and not f[2] for f in part)} for rule in RULES}})
            if crop == "both":
                print(f"{group:28} n={len(part):4} " + "  ".join(f"{r}: {v['right']}/{v['wrong']}" for r, v in table[-1]["named"].items()))
    result = {"status": "MEASUREMENT_ONLY_NOTHING_CHANGED", "photos": len(found), "seconds": round(time.time() - start),
              "crop_identity_checked": sorted({f[4] for f in found}), "groups": table}
    with open(os.path.join(_HERE, "wrong_crop_results.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(len(found), "photos,", result["seconds"], "s, crop_identity_checked:", result["crop_identity_checked"])


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 60)

"""Run whole photos through quality check, crop check and E7, and count the statuses.

Run: ml/.venv python -m ml.experiments.e7_missing_diseases.check_statuses
"""

import json
import os
from collections import Counter

import torch

from ml.experiments.e1.train_e1 import E1_DATA_DIR
from ml.experiments.e1.transforms import load_rgb_exif
from ml.experiments.e7_missing_diseases import common as C
from ml.experiments.e7_missing_diseases.evaluate_e7 import read, sample
from ml.experiments.e7_missing_diseases.predict_e7 import E7Predictor
from ml.experiments.e7_missing_diseases.train_e7 import DATASET, MODEL_ID

PER_GROUP = 60


def main() -> None:
    predictor = E7Predictor(MODEL_ID, "cuda" if torch.cuda.is_available() else "cpu")
    kenya = [r for r in read(C.manifest_path(DATASET)) if r["status"] == "ok"]
    e1 = {crop: [r["original_image_path"] for r in read(os.path.join(E1_DATA_DIR, crop, "metadata.csv"))
                 if r["split"] == "test"] for crop in ("cotton", "groundnut")}
    non_plant = read(os.path.join(C.REPO_ROOT, "ml/experiments/e5b2/data/non_plant_manifest.csv"))
    groups = {
        "kenya_holdout_trained_classes": [r["path"] for r in kenya if r["split"] == "holdout" and r["unified_class"] != "rosette_virus"],
        "kenya_rosette_not_trained": [r["path"] for r in kenya if r["unified_class"] == "rosette_virus"],
        "indian_groundnut": e1["groundnut"], "cotton": e1["cotton"],
        "non_plant": [r["verified_path"] for r in non_plant if r["split"] == "test"],
    }
    out = {}
    for name, paths in groups.items():
        files = sample(paths, PER_GROUP)
        counts = Counter(predictor.predict(load_rgb_exif(p))["status"] for p in files)
        out[name] = {"images": len(files), "statuses": dict(counts)} if files else "not_tested: photos are not on this machine"
        print(name, out[name], flush=True)
    with open(os.path.join(C.OUT_DIR, "pipeline_statuses.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=2)


if __name__ == "__main__":
    main()

"""Look for test photos in the existing V2 split that closely resemble a training photo, and re-score V2 without them.

Read-only: V2 is neither trained nor changed. The 0.92 limit was checked by eye on Kenyan photos only, so treat the counts as a warning sign.
Run: ml/.venv python -m ml.experiments.e7_missing_diseases.check_existing_split
"""

import csv
import json
import os
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import torch
from PIL import Image, ImageOps

from sklearn.metrics import f1_score

from ml.experiments.e5b2.reliability_pipeline import ReliabilityPipeline
from ml.experiments.e7_missing_diseases import common as C
from ml.experiments.e7_missing_diseases.evaluate_e7 import cached
from ml.experiments.e7_missing_diseases.prepare_e7 import _EMBED_TF, embed
from ml.experiments.e7_missing_diseases.train_e7 import logits_of


def load(row: dict):
    with Image.open(os.path.join(C.REPO_ROOT, *row["original_image_path"].split("\\"))) as im:
        im.draft("RGB", (256, 256))
        return _EMBED_TF(ImageOps.exif_transpose(im).convert("RGB"))


def features(rows: list) -> np.ndarray:
    out = []
    with ThreadPoolExecutor(6) as pool:
        for i in range(0, len(rows), 512):  # small blocks keep memory use low
            out.append(embed(list(pool.map(load, rows[i:i + 512]))))
    return np.concatenate(out)


def main() -> None:
    out = {"same_leaf_cosine": C.SAME_LEAF_COSINE}
    pipe = ReliabilityPipeline(device="cuda" if torch.cuda.is_available() else "cpu")
    for crop in ("cotton", "groundnut"):
        with open(os.path.join(C.REPO_ROOT, "ml", "experiments", "e1", "data", crop, "metadata.csv"), encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        train, test = ([r for r in rows if r["split"] == s] for s in ("train", "test"))
        sim = features(test) @ features(train).T
        best = sim.argmax(1)
        hits = [i for i in range(len(test)) if sim[i, best[i]] >= C.SAME_LEAF_COSINE]
        totals, close = Counter(r["unified_class"] for r in test), Counter(test[i]["unified_class"] for i in hits)
        paths = [os.path.join(C.REPO_ROOT, *r["original_image_path"].split("\\")) for r in test]
        pred = np.array(pipe.disease_cfgs[crop]["class_names"])[logits_of(pipe.disease_models[crop], cached(paths)).argmax(1)]
        truth, clean = np.array([r["unified_class"] for r in test]), np.ones(len(test), bool)
        clean[hits] = False
        out[crop] = {"v2_macro_f1_all": round(f1_score(truth, pred, average="macro"), 4),
                     "v2_macro_f1_without_close": round(f1_score(truth[clean], pred[clean], average="macro"), 4),
                     "v2_accuracy_all": round(float((truth == pred).mean()), 4),
                     "v2_accuracy_without_close": round(float((truth == pred)[clean].mean()), 4),
                     "test_images": len(test), "close_to_a_training_image": len(hits),
                     "by_class": {c: f"{close[c]}/{totals[c]}" for c in sorted(totals)},
                     "examples": [[test[i]["original_image_path"], train[best[i]]["original_image_path"],
                                   round(float(sim[i, best[i]]), 3)] for i in hits[:: max(1, len(hits) // 6)][:6]]}
    with open(os.path.join(C.OUT_DIR, "existing_split_similarity.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

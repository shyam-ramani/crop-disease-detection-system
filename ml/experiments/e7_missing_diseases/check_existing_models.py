"""Test the current V1 and V2 groundnut models on photos from a new source.

Read-only for V1 and V2: nothing is trained, tuned or written to their folders.
Run: ml/.venv python -m ml.experiments.e7_missing_diseases.check_existing_models
"""

import json
import os
from collections import Counter

import numpy as np
import torch
from sklearn.metrics import f1_score
from torch.torch_version import TorchVersion

from ml.experiments.e1.train_e1 import build_efficientnet_b0
from ml.experiments.e5b2.reliability_pipeline import ReliabilityPipeline
from ml.experiments.e7_missing_diseases import common as C
from ml.experiments.e7_missing_diseases.evaluate_e7 import absolute, cached, read
from ml.experiments.e7_missing_diseases.train_e7 import DATASET, logits_of


def main() -> None:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    rows = [r for r in read(C.manifest_path(DATASET)) if r["status"] == "ok"]
    items = cached([absolute(r["path"]) for r in rows])
    truth = np.array([r["unified_class"] for r in rows])
    pipe = ReliabilityPipeline(device=device)
    with torch.serialization.safe_globals([TorchVersion]):
        state = torch.load(os.path.join(C.REPO_ROOT, "ml/models/groundnut_efficientnet_b0_best.pt"), map_location=device,
                           weights_only=True)
    v1 = build_efficientnet_b0(len(state["class_names"]))
    v1.load_state_dict(state["model_state_dict"])
    gate_names = np.array(pipe.gate_cfg["class_names"])
    gate = gate_names[logits_of(pipe.gate_model, items).argmax(1)]
    out = {"images": len(rows), "source": DATASET,
           "v2_crop_check": {c: dict(Counter(gate[truth == c].tolist())) for c in sorted(set(truth))}}
    shared = ["early_leaf_spot", "healthy", "late_leaf_spot", "rust"]
    keep = np.isin(truth, shared)
    for name, net, classes in (("v1_disease_model", v1.to(device).eval(), state["class_names"]),
                               ("v2_disease_model_without_crop_check", pipe.disease_models["groundnut"],
                                pipe.disease_cfgs["groundnut"]["class_names"])):
        pred = np.array(classes)[logits_of(net, items).argmax(1)]
        out[name] = {"macro_f1_shared_classes": round(f1_score(truth[keep], pred[keep], labels=shared, average="macro", zero_division=0), 4),
                     "recall": {c: round(float((pred[truth == c] == c).mean()), 4) for c in shared},
                     "web_blotch_is_called": dict(Counter(pred[truth == "web_blotch"].tolist()).most_common()),
                     "rosette_is_called": dict(Counter(pred[truth == "rosette_virus"].tolist()).most_common())}
    with open(os.path.join(C.OUT_DIR, "existing_models_on_kenya.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

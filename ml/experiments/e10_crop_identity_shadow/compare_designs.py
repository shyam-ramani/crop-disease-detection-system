"""For the plan of a future crop identity model: is another model design enough to recognise the crop in collections it never saw?

    ml\\.venv\\Scripts\\python.exe -m ml.experiments.e10_crop_identity_shadow.compare_designs

The same photos go to V2's crop check and to the three research models of V3. No limit and no "uncertain": the crop with the highest share
wins. X0 and X1 of V3 learned from the same crops and collections as V1, plus other crops. X2 also learned from a part of the photos from
Kenya and Pakistan. V3 is not a crop check and stays research only. Nothing is trained, chosen or changed here.
"""

import json
import os
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import torch

from ml.experiments.e10_crop_identity_shadow.evaluate import HERE, share
from ml.experiments.e10_crop_identity_shadow.photos import GATE_LIST, draw
from ml.pipeline.evaluation import load_model, softmax
from ml.v3_candidate import data_sources as ds
from ml.v3_candidate.evaluate import V3, run
from ml.v3_candidate.prepare_tests import v3_input

sys.path.insert(0, os.path.join(ds.ROOT, "ai-service"))
from app.core.config import Settings  # noqa: E402
from app.services.reliability_manager import ReliabilityManager, _build_eval_transform  # noqa: E402

RESULTS = os.path.join(HERE, "design_comparison_results.json")
CROPS = ("cotton", "groundnut", "other")
KENYA, PAKISTAN = "groundnut_zenodo_17053222", "cotton_cosev"
# Same collections as in X2's training, but photos that no model learned from.
KEPT_BACK = ("holdout_new_source", "unknown_test", "two_condition_test")


def photo_groups():
    """{group: (true crop, V3 models that learned from this collection, photos)}"""
    v3 = ds.rows("ml/v3_candidate/data/dataset_manifest.csv")
    check_split = {r["image_path"].replace("\\", "/"): r["split"] for r in ds.rows(GATE_LIST)}

    def some(source, splits, count, both_tests=False):
        found = [r["original_path"] for r in v3 if r["source"] in source and r["split"] in splits
                 and (not both_tests or check_split.get(r["original_path"]) == "test")]
        return draw(found, count)

    every, seen_leaves = ("X0", "X1", "X2"), ("chilli_mendeley_resized_raw", "plantdoc", "tomato_mendeley_khan", "tomato_mendeley_real_world")
    return {
        "familiar: cotton": ("cotton", every, some(("mendeley_cotton_ripon", "mendeley_sar_cld_2024"), ("test_seen_source",), 150, True)),
        "familiar: groundnut": ("groundnut", every, some(("groundnut_mendeley_10361", "groundnut_mendeley_1720"), ("test_seen_source",), 150, True)),
        "familiar: other crops": ("other", every, some(seen_leaves, ("other_crop_test",), 150, True)),
        "Kenya: groundnut": ("groundnut", ("X2",), some((KENYA,), KEPT_BACK, 300)),
        "Pakistan: cotton": ("cotton", ("X2",), some((PAKISTAN,), KEPT_BACK, 300)),
        "6hm6pc3y43: cotton": ("cotton", (), some(("cotton_agml_6hm6pc3y43",), ("external_test", "unknown_test", "review"), 300)),
        "17011709, origin unclear: cotton": ("cotton", (), some(("cotton_zenodo_17011709",), ("external_test",), 300)),
    }


def main():
    settings, device = Settings(), "cuda" if torch.cuda.is_available() else "cpu"
    check = ReliabilityManager(settings.reliability_artifacts_dir, settings.reliability_gate_config_relpath, device)
    check.gate_cfg = check._load_json(check._resolve_contained_path(settings.reliability_gate_config_relpath))
    check.gate_model, check.gate_tf = check._load_and_verify_model(check.gate_cfg, is_gate=True), _build_eval_transform(check.gate_cfg["preprocessing"])
    names = check.gate_cfg["class_names"]
    models = {x: load_model(os.path.join(ds.HERE, "checkpoints", f"v3_{x.lower()}_best.pt"), device)[0] for x in ("X0", "X1", "X2")}

    def read(path):
        photo = ds.open_photo(path)
        return check.gate_tf(photo), np.asarray(v3_input(photo))

    out = {"what": "Share of photos for which the model gives the true crop the highest share. No limits, no 'uncertain'.", "groups": {}}
    for group, (truth, learned, paths) in photo_groups().items():
        with ThreadPoolExecutor(3) as pool:
            ready = list(pool.map(read, paths))
        with torch.no_grad():
            z = np.concatenate([check.gate_model(torch.stack([r[0] for r in ready[s:s + 64]]).to(device)).cpu().numpy() for s in range(0, len(ready), 64)])
        said = {"V2 crop check": [{"cotton_leaf": "cotton", "groundnut_leaf": "groundnut", "other_crop_leaf": "other"}.get(names[i], "no plant") for i in z.argmax(1)]}
        photos = np.stack([r[1] for r in ready])
        for x, model in models.items():
            p = softmax(run(model, photos, torch.device(device)))
            shares = np.column_stack([p[:, V3.part["cotton"]].sum(1), p[:, V3.part["groundnut"]].sum(1), p[:, 17]])
            said[f"V3 {x}"] = [CROPS[i] for i in shares.argmax(1)]
        out["groups"][group] = {"true_crop": truth, "v3_models_that_learned_from_this_collection": list(learned),
                                "models": {m: {"right": share(sum(a == truth for a in answers), len(answers)), "answers": dict(Counter(answers).most_common())}
                                           for m, answers in said.items()}}
        print(group, len(paths), {m: v["right"].get("percent") for m, v in out["groups"][group]["models"].items()}, flush=True)
    with open(RESULTS, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main()

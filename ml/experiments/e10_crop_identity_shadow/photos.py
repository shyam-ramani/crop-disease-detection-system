"""Which photos the crop identity evaluation uses, what they show, and who says so.

Only photos that are already on this computer. A photo counts only if its published dataset says what it shows. File names are never
labels. No label was checked by an expert of this project, and no photo comes from Gujarat.
"""

import os
import sys

import numpy as np

from ml.v3_candidate.data_sources import ROOT, WIKI, rows

TRUTHS = ("COTTON", "GROUNDNUT", "OTHER_CROP", "NON_LEAF")
FAMILIAR, UNSEEN = "familiar", "unseen"  # collections that the check was trained on, and collections it never saw
GATE_LIST = "ml/experiments/e5b2/data/gate_manifest.csv"
KIND = {"environment": "surroundings", "hands_tools": "hands and tools", "other_objects": "other objects", "soil_ground": "soil"}

# Asked for, but no trustworthy label or no photo exists. Nothing is estimated for these.
NOT_EVALUABLE = {
    "tomato from a new source": "Every tomato collection on this computer was also used to train the check.",
    "photos without a leaf from a new source": "The only collection was also used to train the check.",
    "several leaves": "Only one tomato collection marks leaves, and only 7 of its 1,028 photos hold more than one.",
    "complex backgrounds": "No collection says what the background is.",
    "really blurred, dark or overexposed photos": "No collection marks them. Copies made poor by software are measured instead.",
    "Gujarat": "No photo exists.",
    "photos without a known origin": "Only their file name says what they show.",
}


def photo(group, truth, kind, source, path, pooled=True):
    """pooled=False: measured and shown, but kept out of the numbers over several collections."""
    return {"set": group, "truth": truth, "kind": kind, "source": source, "path": path.replace("\\", "/"), "pooled": pooled}


def draw(items, count, seed=42):
    if len(items) <= count:
        return items
    return [items[i] for i in sorted(np.random.default_rng(seed).choice(len(items), count, replace=False))]


def plant_kind(source, path):
    """The species from the name of the dataset or, for PlantDoc, from its class folder."""
    for name in ("chilli", "wheat", "tomato"):
        if source.startswith(name):
            return name
    return "tomato" if "tomato" in path.replace("\\", "/").split("/")[-2].lower() else "other plants"


def familiar():
    """The test photos of the check's own split. It learned from other photos of the same collections."""
    out, easy = [], []
    for r in rows(GATE_LIST):
        if r["split"] != "test" or r["gate_class"] == "non_plant":
            continue
        source, path = r["source_dataset"], r["image_path"]
        if r["gate_class"] == "other_crop_leaf":
            kind = plant_kind(source, path)
            (easy if source == "wheat_mendeley_nitrogen_leaf_rust" else out).append(
                photo(FAMILIAR, "OTHER_CROP", kind, source, path, pooled=source != "wheat_mendeley_nitrogen_leaf_rust"))
        else:
            crop = r["gate_class"].removesuffix("_leaf")
            out.append(photo(FAMILIAR, crop.upper(), crop, source, path))
    # 927 wheat blades on black paper: too easy to say anything, and they would hide weak results.
    out += draw(easy, 100)
    for r in rows("ml/experiments/e5b2/data/non_plant_manifest.csv"):
        path = f"{WIKI}/{r['image_id']}.jpg"
        if r["split"] == "test" and os.path.exists(os.path.join(ROOT, path)):
            out.append(photo(FAMILIAR, "NON_LEAF", KIND[r["subcategory"]], "wikimedia_commons", path))
    return out


def unseen():
    out = []
    for source, crop in (("cotton_agml_6hm6pc3y43", "cotton"), ("groundnut_zenodo_17053222", "groundnut")):
        out += [photo(UNSEEN, crop.upper(), crop, source, r["path"])
                for r in rows(f"ml/experiments/e7_missing_diseases/data/{source}_manifest.csv") if r["status"] == "ok"]
    known = [r for r in rows("ml/v3_candidate/data/dataset_manifest.csv") if r["split"] != "not_used"]
    out += [photo(UNSEEN, "COTTON", "cotton", "cotton_cosev", r["original_path"]) for r in known if r["source"] == "cotton_cosev"]
    # The publisher does not make clear where these photos come from.
    unclear = [r["original_path"] for r in known if r["source"] == "cotton_zenodo_17011709"]
    out += [photo(UNSEEN, "COTTON", "cotton", "cotton_zenodo_17011709", p, pooled=False) for p in draw(unclear, 300)]
    sys.path.append(os.path.join(ROOT, "ml", "evaluation"))
    import crop_check_guard_trial  # its list leaves out copies, near copies and flipped photos
    out += [photo(UNSEEN, "OTHER_CROP", "chilli", "chilli_kaggle", p.sample.path) for p in crop_check_guard_trial.other_crop_new_source()]
    return out

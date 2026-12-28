"""The photo groups that the advanced-analysis measurements share. Labels are those of the publishers, not of an expert."""

import csv
import json
import os

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
CROPS = ("cotton", "groundnut")


def rows(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def photo_sets():
    """(set name, crop asked for, label or None, path). None: no class of the model can be right."""
    out = []
    for crop in CROPS:
        v2_test = {r["sha256"] for r in rows("ml", "experiments", "e1", "data", crop, "metadata.csv") if r["split"] == "test"}
        for r in rows("ml", "datasets", "processed", crop, "metadata.csv"):
            if r["split"] == "test" and r["is_augmented"].lower() != "true":
                name = "same sources, unseen by all three" if r["sha256"] in v2_test else "same sources, unseen by V1 and ResNet18"
                out.append((name, crop, r["unified_class"], r["original_image_path"]))
    with open(os.path.join(ROOT, "ai-service", "model_registry.json"), encoding="utf-8") as f:
        known = {c: set(e["class_names"]) for c, e in json.load(f)["models"].items()}
    for crop, name in (("cotton", "cotton_agml_6hm6pc3y43"), ("groundnut", "groundnut_zenodo_17053222")):
        for r in rows("ml", "experiments", "e7_missing_diseases", "data", f"{name}_manifest.csv"):
            if r["status"] == "ok":
                is_known = r["unified_class"] in known[crop]
                out.append(("new source, known disease" if is_known else "new source, unknown disease", crop,
                            r["unified_class"] if is_known else None, r["path"]))
                out.append(("new source, wrong crop chosen", CROPS[1 - CROPS.index(crop)], None, r["path"]))
    other = [r for r in rows("ml", "experiments", "e5b2", "data", "gate_manifest.csv")
             if r["split"] == "test" and r["gate_class"] == "other_crop_leaf"]
    picks = sorted(np.random.default_rng(42).choice(len(other), 300, replace=False))  # the 300 photos of earlier reports
    return out + [("other crops", CROPS[n % 2], None, other[i]["image_path"]) for n, i in enumerate(picks)]


def fitting_photos(split):
    """V1's own training or tuning photos, without the software-made copies: (crop, label, path)."""
    return [(crop, r["unified_class"], r["original_image_path"]) for crop in CROPS
            for r in rows("ml", "datasets", "processed", crop, "metadata.csv")
            if r["split"] == split and r["is_augmented"].lower() != "true"]


def full_path(path):
    return os.path.join(ROOT, *path.replace("\\", "/").split("/"))

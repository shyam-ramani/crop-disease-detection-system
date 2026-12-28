"""Which photos the V3 experiment may use, where they come from, and how one photo is read. Nothing here changes a source file."""

import csv
import io
import json
import os
import re
import threading
import zipfile

from PIL import Image, ImageOps

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HERE = os.path.join(ROOT, "ml", "v3_candidate")
ZIP = "ml/datasets/raw/cotton/zenodo_17011709/Cotton_Crop_Dataset.zip"
COSEV = "ml/datasets/raw/cotton/cosev_hf_clean"
WIKI = "ml/datasets/raw/non_leaf/wikimedia_commons"
SOURCES = {  # source: (version, licence as published, licence state, date published or None, origin)
    "mendeley_sar_cld_2024": ("10.17632/b3jy2p6k8w.2", "CC BY 4.0", "record and article agree", "Bangladesh"),
    "mendeley_cotton_ripon": ("10.17632/t9hgvk2h9p.1", "CC BY 4.0 (record), CC BY-NC (article)", "UNRESOLVED", "Bangladesh"),
    "groundnut_mendeley_10361": ("10.17632/22p2vcbxfk.3", "CC BY 4.0", "record and article agree", "India"),
    "groundnut_mendeley_1720": ("10.17632/x6x5jkk873.1", "CC BY 4.0 (record), CC BY-NC-ND (article)", "UNRESOLVED", "India"),
    "groundnut_zenodo_17053222": ("10.5281/zenodo.17053222", "CC BY 4.0", "as published", "Kenya"),
    "cotton_agml_6hm6pc3y43": ("10.17632/6hm6pc3y43", "CC BY 4.0", "as published", "not stated"),
    "cotton_cosev": ("10.17632/y7544ghy3y.1", "CC BY 4.0", "as published", "Punjab, Pakistan"),
    "cotton_zenodo_17011709": ("10.5281/zenodo.17011709", "CC BY 4.0", "ORIGIN UNCLEAR, test only", "stated: Southern Punjab"),
}


def rows(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def record(source, crop, original_class, label, path, **more):
    return {"source": source, "crop": crop, "original_class": original_class, "label": label, "path": path.replace("\\", "/"),
            "old_split": "", "group": "", **more}


def old_sources(crop):
    """Every photo in the raw folders, also those that the earlier preparation left out."""
    known = {r["original_image_path"].replace("\\", "/"): r for r in rows(f"ml/datasets/processed/{crop}/metadata.csv")
             if r["is_augmented"].lower() != "true"}
    folders = {os.path.dirname(p): r for p, r in known.items()}
    for folder, sample in sorted(folders.items()):
        for name in sorted(os.listdir(os.path.join(ROOT, folder))):
            path = f"{folder}/{name}"
            r = known.get(path)
            if os.path.isfile(os.path.join(ROOT, path)):
                yield record(sample["source_dataset"], crop, sample["original_class"], sample["unified_class"], path,
                             old_split=r["split"] if r else "left_out", group=r["dup_group_id"] if r else "")


def new_sources():
    for name, crop in (("groundnut_zenodo_17053222", "groundnut"), ("cotton_agml_6hm6pc3y43", "cotton")):
        for r in rows(f"ml/experiments/e7_missing_diseases/data/{name}_manifest.csv"):
            split = f"fold{r['fold']}" if r["split"] == "dev" else r["split"]
            yield record(name, crop, r["original_class"], r["unified_class"], r["path"], group=r["group_id"],
                         old_split=split if r["status"] == "ok" else r["status"])
    names = {"healthy": "healthy", "curl_stage1": "curl_virus", "curl_stage2": "curl_virus"}
    with open(os.path.join(ROOT, COSEV, "manifest.json"), encoding="utf-8") as f:
        for r in json.load(f):
            yield record("cotton_cosev", "cotton", r["label"], names.get(r["label"], "two_conditions" if "sooty" in r["label"] else r["label"]),
                         f"{COSEV}/images/{r['path']}", old_split=f"fold{r['fold']}", group=f"cosev_{r['group']}")
    with zipfile.ZipFile(os.path.join(ROOT, ZIP)) as z:
        for name in sorted(z.namelist()):
            folder = name.split("/")[-2] if name.count("/") > 1 else ""
            if folder.lower() in ("healthy cotton leaf", "diseased cotton leaf") and not name.endswith("/"):
                yield record("cotton_zenodo_17011709", "cotton", folder, "healthy" if folder.startswith("Healthy") else "diseased_not_named",
                             f"{ZIP}!{name}", old_split="published_" + name.split("/")[1])


def other_photos():
    """Leaves of other crops (a fixed draw from the project's earlier list) and photos without plants."""
    import numpy as np
    leaves = [r for r in rows("ml/experiments/e5b2/data/gate_manifest.csv") if r["gate_class"] == "other_crop_leaf"]
    rng = np.random.default_rng(42)
    seen = ("plantdoc", "chilli", "tomato")
    for split, families, count in (("train", seen, 500), ("val", seen, 100), ("test", seen, 100), ("test", ("wheat",), 300)):
        for family in families:
            pool = [r for r in leaves if r["split"] == split and r["source_dataset"].startswith(family)]
            for i in sorted(rng.choice(len(pool), min(count, len(pool)), replace=False)):
                r = pool[i]
                yield record(r["source_dataset"], family if family != "plantdoc" else "mixed", family, "other_crop", r["image_path"],
                             old_split=split, group=r["dup_group_id"])
    log = {r["image_id"]: r["status"] for r in rows(f"{WIKI}/fetch_log.csv")} if os.path.exists(os.path.join(ROOT, WIKI, "fetch_log.csv")) else {}
    for r in rows("ml/experiments/e5b2/data/non_plant_manifest.csv"):
        path = f"{WIKI}/{r['image_id']}.jpg"
        if os.path.exists(os.path.join(ROOT, path)):
            yield record("wikimedia_commons", "none", r["subcategory"], "non_leaf", path, old_split=r["split"], group=r["dup_group_id"],
                         note=log.get(r["image_id"], ""), licence=r["license"])


_zip, _lock = {}, threading.Lock()


def read_bytes(path):
    if "!" not in path:
        with open(os.path.join(ROOT, path), "rb") as f:
            return f.read()
    archive, member = path.split("!", 1)
    with _lock:
        if archive not in _zip:
            _zip[archive] = zipfile.ZipFile(os.path.join(ROOT, archive))
        return _zip[archive].read(member)


def open_photo(path):
    """The photo upright and in RGB, as the service reads it."""
    with Image.open(io.BytesIO(read_bytes(path)), formats=["JPEG", "PNG", "WEBP", "BMP", "TIFF"]) as im:
        return ImageOps.exif_transpose(im).convert("RGB")


def capture_hint(path):
    """Camera date from the file name, if there is one. It is the only capture information that the old sources carry."""
    found = re.search(r"(20[12]\d)[-_]?([01]\d)[-_]?([0-3]\d)", os.path.basename(path))
    return "-".join(found.groups()) if found else ""

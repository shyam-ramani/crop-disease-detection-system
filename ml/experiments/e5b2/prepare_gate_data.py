"""Prepare and verify the isolated 4-class dataset manifest for E5-B2 Crop/Leaf Gate.

Classes:
  0: cotton_leaf      (inherited from E1 cotton metadata.csv)
  1: groundnut_leaf   (inherited from E1 groundnut metadata.csv)
  2: other_crop_leaf  (CC BY 4.0 Chilli/Wheat/Tomato/PlantDoc, dup_group_id isolated)
  3: non_plant        (inherited from E5-B2 non_plant_manifest.csv, excluding np_00446)

Outputs under ml/experiments/e5b2/data/:
  - gate_manifest.csv
  - gate_stress_manifest.csv (np_00446 blurry_candidate)
  - gate_data_summary.json
"""

import csv
import hashlib
import json
import os
import random
import sys
from collections import Counter, defaultdict
from typing import Dict, List, Set, Tuple

from PIL import Image, ImageOps

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ml.datasets.audit.image_analyzer import compute_dhash

SEED = 42
CLASSES = ["cotton_leaf", "groundnut_leaf", "other_crop_leaf", "non_plant"]
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
E5B2_DATA_DIR = os.path.join(_REPO_ROOT, "ml", "experiments", "e5b2", "data")

OTHER_CROP_SOURCES = [
    ("chilli_mendeley_resized_raw", "CC BY 4.0", os.path.join("ml", "datasets", "raw", "chilli", "mendeley", "resized_raw_images")),
    ("wheat_mendeley_leaf", "CC BY 4.0", os.path.join("ml", "datasets", "raw", "wheat", "mendeley_wheat_leaf", "extracted")),
    ("wheat_mendeley_nitrogen_leaf_rust", "CC BY 4.0", os.path.join("ml", "datasets", "raw", "wheat", "mendeley_nitrogen_leaf_rust", "extracted")),
    ("tomato_mendeley_real_world", "CC BY 4.0", os.path.join("ml", "datasets", "raw", "tomato", "mendeley_tomato_real_world", "extracted")),
    ("tomato_mendeley_khan", "CC BY 4.0", os.path.join("ml", "datasets", "raw", "tomato", "mendeley_tomato_khan", "extracted")),
    ("plantdoc", "CC BY 4.0", os.path.join("ml", "datasets", "raw", "plantdoc")),
]


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _infer_orig_split(rel_path: str) -> str:
    low = rel_path.replace("\\", "/").lower()
    if "/train/" in low:
        return "train"
    if "/valid/" in low or "/validation/" in low or "/val/" in low:
        return "val"
    if "/test/" in low:
        return "test"
    return ""


def prepare_gate_manifests() -> dict:
    manifest: List[dict] = []
    stress_rows: List[dict] = []
    id_shas: Set[str] = set()
    id_dhashes: List[int] = []

    # 1. Cotton & Groundnut from E1 manifests (exact splits preserved)
    for crop, cls_name in (("cotton", "cotton_leaf"), ("groundnut", "groundnut_leaf")):
        e1_csv = os.path.join(_REPO_ROOT, "ml", "experiments", "e1", "data", crop, "metadata.csv")
        with open(e1_csv, "r", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                abs_p = os.path.join(_REPO_ROOT, r["original_image_path"])
                if not os.path.exists(abs_p):
                    raise FileNotFoundError(f"Missing E1 image: {abs_p}")
                id_shas.add(r["sha256"])
                if r.get("dhash_hex"):
                    id_dhashes.append(int(r["dhash_hex"], 16))
                manifest.append({
                    "gate_class": cls_name,
                    "split": r["split"],
                    "source_dataset": r["source_dataset"],
                    "license": r["license"],
                    "sha256": r["sha256"],
                    "dhash_hex": r.get("dhash_hex", ""),
                    "dup_group_id": f"{crop}_{r['dup_group_id']}",
                    "author_group": f"{crop}_{r['source_dataset']}",
                    "image_path": r["original_image_path"],
                })

    # 2. Non-plant from E5-B2 manifest (exclude np_00446 blurry_candidate)
    np_csv = os.path.join(E5B2_DATA_DIR, "non_plant_manifest.csv")
    with open(np_csv, "r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            abs_p = os.path.join(_REPO_ROOT, r["split_path"])
            if not os.path.exists(abs_p):
                raise FileNotFoundError(f"Missing non_plant image: {abs_p}")
            row_out = {
                "gate_class": "non_plant",
                "split": r["split"],
                "source_dataset": f"{r['source_name']}:{r['subcategory']}",
                "license": r["license"],
                "sha256": r["sha256"],
                "dhash_hex": r["dhash_hex"],
                "dup_group_id": r["dup_group_id"],
                "author_group": r["author_group"],
                "image_path": r["split_path"],
            }
            if r["image_id"] == "np_00446" or r["quality_stress_flag"] != "clean":
                stress_rows.append({**row_out, "image_id": r["image_id"], "quality_stress_flag": r["quality_stress_flag"]})
                continue
            id_shas.add(r["sha256"])
            if r.get("dhash_hex"):
                id_dhashes.append(int(r["dhash_hex"], 16))
            manifest.append(row_out)

    # 3. Other crop leaf from CC BY 4.0 raw directories (deduplicated & group-split)
    raw_other: List[dict] = []
    seen_other_shas: Dict[str, str] = {}
    seen_other_dhs: List[Tuple[int, str]] = []
    grp_seq = 0
    corrupt_other = 0
    dup_other = 0

    for src_name, lic, rel_dir in OTHER_CROP_SOURCES:
        abs_dir = os.path.join(_REPO_ROOT, rel_dir)
        for dp, _, fns in os.walk(abs_dir):
            if ".git" in dp.split(os.sep):
                continue
            if src_name == "plantdoc":
                rel_p = os.path.relpath(dp, abs_dir)
                if rel_p == "." or "bell_pepper" in rel_p.lower():
                    continue
            for fn in sorted(fns):
                if os.path.splitext(fn)[1].lower() not in IMAGE_EXTS:
                    continue
                fp = os.path.join(dp, fn)
                rel_fp = os.path.relpath(fp, _REPO_ROOT)
                try:
                    sha = sha256_file(fp)
                    if sha in id_shas:
                        dup_other += 1
                        continue
                    with Image.open(fp) as im:
                        im = ImageOps.exif_transpose(im).convert("RGB")
                        dh = compute_dhash(im)
                except Exception:
                    corrupt_other += 1
                    continue

                if any((dh ^ ref).bit_count() <= 5 for ref in id_dhashes):
                    dup_other += 1
                    continue

                if sha in seen_other_shas:
                    dup_other += 1
                    continue

                matched_grp = None
                for ref_dh, ref_g in seen_other_dhs:
                    if (dh ^ ref_dh).bit_count() <= 5:
                        matched_grp = ref_g
                        break
                if matched_grp is None:
                    grp_seq += 1
                    matched_grp = f"other_grp_{grp_seq:05d}"
                    seen_other_shas[sha] = matched_grp
                    seen_other_dhs.append((dh, matched_grp))
                else:
                    # Keep near-duplicates in the same dup_group_id so they never cross splits
                    seen_other_shas[sha] = matched_grp

                raw_other.append({
                    "gate_class": "other_crop_leaf",
                    "source_dataset": src_name,
                    "license": lic,
                    "sha256": sha,
                    "dhash_hex": f"{dh:016x}",
                    "dup_group_id": matched_grp,
                    "author_group": src_name,
                    "image_path": rel_fp,
                    "orig_split": _infer_orig_split(rel_fp) if src_name == "wheat_mendeley_nitrogen_leaf_rust" else "",
                })

    # Assign splits for other_crop_leaf respecting dup_group_id and pre-split wheat_mendeley_nitrogen_leaf_rust
    by_grp: Dict[str, List[dict]] = defaultdict(list)
    for r in raw_other:
        by_grp[r["dup_group_id"]].append(r)

    rng = random.Random(SEED)
    by_src_grps: Dict[str, List[Tuple[str, List[dict]]]] = defaultdict(list)
    for gid, items in by_grp.items():
        by_src_grps[items[0]["source_dataset"]].append((gid, items))

    for src_name in sorted(by_src_grps.keys()):
        grps = by_src_grps[src_name]
        if src_name == "wheat_mendeley_nitrogen_leaf_rust":
            for _, items in grps:
                sp = items[0]["orig_split"] or "train"
                for it in items:
                    it_clean = {k: v for k, v in it.items() if k != "orig_split"}
                    manifest.append({**it_clean, "split": sp})
        else:
            rng.shuffle(grps)
            total_n = sum(len(items) for _, items in grps)
            t_tr = int(round(total_n * 0.70))
            t_va = int(round(total_n * 0.15))
            c = {"train": 0, "val": 0, "test": 0}
            for _, items in grps:
                if c["train"] < t_tr:
                    sp = "train"
                elif c["val"] < t_va:
                    sp = "val"
                else:
                    sp = "test"
                c[sp] += len(items)
                for it in items:
                    it_clean = {k: v for k, v in it.items() if k != "orig_split"}
                    manifest.append({**it_clean, "split": sp})

    # Integrity assertions
    split_shas = {sp: {r["sha256"] for r in manifest if r["split"] == sp} for sp in ("train", "val", "test")}
    split_grps = {sp: {r["dup_group_id"] for r in manifest if r["split"] == sp} for sp in ("train", "val", "test")}
    sha_overlap = len(split_shas["train"] & split_shas["val"]) + len(split_shas["train"] & split_shas["test"]) + len(split_shas["val"] & split_shas["test"])
    grp_overlap = len(split_grps["train"] & split_grps["val"]) + len(split_grps["train"] & split_grps["test"]) + len(split_grps["val"] & split_grps["test"])

    if sha_overlap != 0 or grp_overlap != 0:
        raise RuntimeError(f"Split leakage detected! sha_overlap={sha_overlap}, grp_overlap={grp_overlap}")

    fields = ["gate_class", "split", "source_dataset", "license", "sha256", "dhash_hex", "dup_group_id", "author_group", "image_path"]
    with open(os.path.join(E5B2_DATA_DIR, "gate_manifest.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(manifest)

    with open(os.path.join(E5B2_DATA_DIR, "gate_stress_manifest.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields + ["image_id", "quality_stress_flag"])
        w.writeheader()
        w.writerows(stress_rows)

    summary = {
        "total_images": len(manifest),
        "excluded_stress_samples": len(stress_rows),
        "other_crop_corrupt_skipped": corrupt_other,
        "other_crop_exact_or_cross_dups_skipped": dup_other,
        "sha256_overlap_across_splits": sha_overlap,
        "dup_group_overlap_across_splits": grp_overlap,
        "by_class_and_split": {
            cls: dict(Counter(r["split"] for r in manifest if r["gate_class"] == cls))
            for cls in CLASSES
        },
        "by_split_total": dict(Counter(r["split"] for r in manifest)),
    }
    with open(os.path.join(E5B2_DATA_DIR, "gate_data_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print("E5B2_GATE_DATA_READY:", json.dumps(summary), flush=True)
    return summary


if __name__ == "__main__":
    prepare_gate_manifests()

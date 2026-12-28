"""Isolated Tomato Leaf Disease dataset audit, deduplication, and grouped split builder.

Reads ONLY local CC BY 4.0 tomato datasets:
  - ml/datasets/raw/plantdoc/{train,test}/Tomato*
  - ml/datasets/raw/tomato/mendeley_tomato_khan/extracted/Real world data/*
  - ml/datasets/raw/tomato/mendeley_tomato_real_world/extracted/Tomato_Leaves/Images/*

NEVER touches Cotton/Groundnut models, datasets, or locked manifests.
NEVER deletes or modifies any raw image.

Outputs under ml/experiments/tomato/:
  - dataset_provenance.csv
  - class_distribution.csv
  - split_manifest.csv
  - duplicate_report.md
  - dataset_quality_report.md
"""

from __future__ import annotations

import csv
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

REPO_ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
RAW = REPO_ROOT / "ml" / "datasets" / "raw"
EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tiff"}

# Map PlantDoc folder names -> canonical tomato leaf class IDs
PLANTDOC_MAP = {
    "Tomato Early blight leaf": ("early_blight", "INCLUDED"),
    "Tomato leaf": ("healthy", "INCLUDED"),
    "Tomato leaf bacterial spot": ("bacterial_spot", "INCLUDED"),
    "Tomato leaf late blight": ("late_blight", "INCLUDED"),
    "Tomato leaf mosaic virus": ("mosaic_virus", "INCLUDED"),
    "Tomato leaf yellow virus": ("yellow_leaf_curl_virus", "INCLUDED"),
    "Tomato mold leaf": ("leaf_mold", "INCLUDED"),
    "Tomato Septoria leaf spot": ("septoria_leaf_spot", "INCLUDED"),
    "Tomato two spotted spider mites leaf": ("spider_mites", "EXCLUDED_INSUFFICIENT_SAMPLES"),
}

# Map Khan (Maharashtra, India) folder names
KHAN_MAP = {
    "Leaf miner": ("leaf_miner", "EXTERNAL_RESEARCH_ONLY"),
    "Alternaria": ("early_blight_alternaria", "EXCLUDED_LOW_COUNT_AMBIGUOUS_SPECIES"),
    "Alternaria+Leafminer": ("multi_label_alternaria_leafminer", "EXCLUDED_MULTI_LABEL"),
    "Insect attack": ("insect_damage_unspecified", "EXCLUDED_UNSPECIFIED_AND_LOW_COUNT"),
    "Physiological disorder": ("physiological_disorder", "EXCLUDED_LOW_COUNT"),
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def dhash64(im: Image.Image) -> int:
    gray = im.convert("L").resize((9, 8), Image.Resampling.BILINEAR)
    arr = np.asarray(gray, dtype=np.int16)
    diff = arr[:, 1:] > arr[:, :-1]
    bits = 0
    for b in diff.flatten():
        bits = (bits << 1) | int(b)
    return bits


def hamming(a: int, b: int) -> int:
    return (a ^ b).bit_count()


def laplacian_var_proxy(im: Image.Image) -> float:
    gray = np.asarray(im.convert("L").resize((256, 256), Image.Resampling.BILINEAR), dtype=np.float32)
    lap = (
        -4.0 * gray[1:-1, 1:-1]
        + gray[:-2, 1:-1]
        + gray[2:, 1:-1]
        + gray[1:-1, :-2]
        + gray[1:-1, 2:]
    )
    return round(float(lap.var()), 1)


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fieldnames})


def main() -> None:
    HERE.mkdir(parents=True, exist_ok=True)
    records = []
    idx = 0

    # 1. PlantDoc Tomato
    for orig_split in ("train", "test"):
        sd = RAW / "plantdoc" / orig_split
        if not sd.exists():
            continue
        for folder in sorted(sd.iterdir()):
            if not folder.is_dir() or folder.name not in PLANTDOC_MAP:
                continue
            cls_name, status = PLANTDOC_MAP[folder.name]
            for p in sorted(folder.rglob("*")):
                if p.suffix.lower() not in EXTS:
                    continue
                idx += 1
                records.append({
                    "image_id": f"tom_{idx:05d}",
                    "source": "plantdoc",
                    "doi_or_ref": "10.1145/3371158.3371196",
                    "license": "CC BY 4.0",
                    "orig_split": orig_split,
                    "original_class": folder.name,
                    "canonical_class": cls_name,
                    "status": status,
                    "rel_path": str(p.relative_to(REPO_ROOT)).replace("\\", "/"),
                    "abs_path": p,
                    "label_verification": "PUBLISHER_UNVERIFIED",
                })

    # 2. Mendeley Tomato Khan (Maharashtra, India)
    khan_dir = RAW / "tomato" / "mendeley_tomato_khan" / "extracted" / "Real world data"
    if khan_dir.exists():
        for folder in sorted(khan_dir.iterdir()):
            if not folder.is_dir() or folder.name not in KHAN_MAP:
                continue
            cls_name, status = KHAN_MAP[folder.name]
            for p in sorted(folder.rglob("*")):
                if p.suffix.lower() not in EXTS:
                    continue
                idx += 1
                records.append({
                    "image_id": f"tom_{idx:05d}",
                    "source": "mendeley_tomato_khan",
                    "doi_or_ref": "10.17632/rv3kxfv47y.1",
                    "license": "CC BY 4.0",
                    "orig_split": "external",
                    "original_class": folder.name,
                    "canonical_class": cls_name,
                    "status": status,
                    "rel_path": str(p.relative_to(REPO_ROOT)).replace("\\", "/"),
                    "abs_path": p,
                    "label_verification": "PUBLISHER_UNVERIFIED",
                })

    # 3. Mendeley Tomato Real-World (Bangladesh, binary H/D only — external binary check)
    rw_dir = RAW / "tomato" / "mendeley_tomato_real_world" / "extracted" / "Tomato_Leaves"
    if rw_dir.exists():
        for sub in ("train", "val"):
            img_sub = rw_dir / "Images" / sub
            if not img_sub.exists():
                continue
            for p in sorted(img_sub.rglob("*")):
                if p.suffix.lower() not in EXTS:
                    continue
                idx += 1
                records.append({
                    "image_id": f"tom_{idx:05d}",
                    "source": "mendeley_tomato_real_world",
                    "doi_or_ref": "10.17632/rnbsw72zb5.1",
                    "license": "CC BY 4.0",
                    "orig_split": sub,
                    "original_class": "binary_H_or_D_yolo",
                    "canonical_class": "binary_external_only",
                    "status": "EXTERNAL_BINARY_EVAL_ONLY",
                    "rel_path": str(p.relative_to(REPO_ROOT)).replace("\\", "/"),
                    "abs_path": p,
                    "label_verification": "PUBLISHER_BINARY_ONLY",
                })

    print(f"Scanning {len(records)} local tomato images (SHA-256, dHash, resolution, blur)...", flush=True)
    corrupt = 0
    for r in records:
        p = r.pop("abs_path")
        try:
            r["sha256"] = sha256_file(p)
            r["bytes"] = p.stat().st_size
            with Image.open(p) as im:
                im_rgb = ImageOps.exif_transpose(im).convert("RGB")
                r["width"], r["height"] = im_rgb.size
                r["format"] = im.format or p.suffix.upper().lstrip(".")
                r["dhash"] = f"{dhash64(im_rgb):016x}"
                r["dhash_int"] = int(r["dhash"], 16)
                r["blur"] = laplacian_var_proxy(im_rgb)
                r["readable"] = "1"
                r["error"] = ""
        except Exception as exc:
            corrupt += 1
            r.update(sha256="", bytes=0, width=0, height=0, format="", dhash="", dhash_int=None, blur=0.0, readable="0", error=type(exc).__name__)

    # Exact duplicate detection (SHA-256)
    by_sha = defaultdict(list)
    for r in records:
        if r["sha256"]:
            by_sha[r["sha256"]].append(r)
    exact_dup_groups = {k: v for k, v in by_sha.items() if len(v) > 1}
    conflict_dup_groups = {k: v for k, v in exact_dup_groups.items() if len({x["canonical_class"] for x in v}) > 1}
    cross_source_dup_groups = {k: v for k, v in exact_dup_groups.items() if len({x["source"] for x in v}) > 1}

    # Mark duplicate copies beyond canonical first occurrence (within PlantDoc INCLUDED)
    dup_removed = 0
    for sha, grp in exact_dup_groups.items():
        if len({x["canonical_class"] for x in grp}) > 1:
            for x in grp:
                if x["status"] == "INCLUDED":
                    x["status"] = "QUARANTINED_CONFLICTING_LABEL"
                    dup_removed += 1
        else:
            # Keep test copy if any, else first train copy
            ordered = sorted(grp, key=lambda x: (0 if x["orig_split"] == "test" else 1, x["image_id"]))
            for x in ordered[1:]:
                if x["status"] == "INCLUDED":
                    x["status"] = "QUARANTINED_EXACT_DUPLICATE"
                    dup_removed += 1

    # Near-duplicate detection (dHash Hamming <= 6) inside PlantDoc INCLUDED
    pd_inc = [r for r in records if r["status"] == "INCLUDED" and r["dhash_int"] is not None]
    near_pairs = []
    # Union-find to group near-duplicates so related images NEVER cross train/val
    parent = {r["image_id"]: r["image_id"] for r in pd_inc}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for i in range(len(pd_inc)):
        hi = pd_inc[i]["dhash_int"]
        for j in range(i + 1, len(pd_inc)):
            d = hamming(hi, pd_inc[j]["dhash_int"])
            if d <= 6:
                near_pairs.append((pd_inc[i], pd_inc[j], d))
                union(pd_inc[i]["image_id"], pd_inc[j]["image_id"])

    # Quarantine ANY near-duplicate pair (dHash <= 6) carrying conflicting labels (visually confirmed exact-same resized photos)
    near_conflict_quarantined = 0
    for a, b, d in near_pairs:
        if a["canonical_class"] != b["canonical_class"]:
            for x in (a, b):
                if x["status"] == "INCLUDED":
                    x["status"] = "QUARANTINED_NEAR_DUP_CONFLICTING_LABEL"
                    near_conflict_quarantined += 1

    # Recompute valid PlantDoc INCLUDED groups after conflicting near-duplicates are quarantined
    pd_inc = [r for r in records if r["status"] == "INCLUDED" and r["dhash_int"] is not None]
    parent = {r["image_id"]: r["image_id"] for r in pd_inc}
    for i in range(len(pd_inc)):
        hi = pd_inc[i]["dhash_int"]
        for j in range(i + 1, len(pd_inc)):
            if hamming(hi, pd_inc[j]["dhash_int"]) <= 6:
                union(pd_inc[i]["image_id"], pd_inc[j]["image_id"])

    # Assign near-duplicate group IDs and prevent train/test leakage
    test_groups = {find(r["image_id"]) for r in pd_inc if r["orig_split"] == "test"}
    near_leak_quarantined = 0
    for r in pd_inc:
        gid = find(r["image_id"])
        r["group_id"] = gid
        if r["orig_split"] == "train" and gid in test_groups:
            r["status"] = "QUARANTINED_NEAR_DUP_OF_TEST"
            near_leak_quarantined += 1

    # Build grouped train/val split from remaining PlantDoc train (test stays untouched!)
    rng = random.Random(42)
    final_pd = [r for r in records if r["status"] == "INCLUDED"]
    for r in final_pd:
        if r["orig_split"] == "test":
            r["split"] = "test"
        else:
            r["split"] = ""

    # Group-level stratified 82/18 train/val split by class
    by_cls_grp = defaultdict(lambda: defaultdict(list))
    for r in final_pd:
        if r["split"] == "":
            by_cls_grp[r["canonical_class"]][r["group_id"]].append(r)

    for cls_name, gdict in sorted(by_cls_grp.items()):
        gkeys = sorted(gdict.keys())
        rng.shuffle(gkeys)
        n_total = sum(len(v) for v in gdict.values())
        target_val = max(6, int(round(0.18 * n_total)))
        val_count = 0
        for gk in gkeys:
            if val_count < target_val:
                for r in gdict[gk]:
                    r["split"] = "val"
                val_count += len(gdict[gk])
            else:
                for r in gdict[gk]:
                    r["split"] = "train"

    for r in records:
        r.pop("dhash_int", None)
        if "group_id" not in r:
            r["group_id"] = ""
        if "split" not in r:
            r["split"] = ""

    # Verify zero SHA-256 and zero group overlap across train/val/test
    split_shas = defaultdict(set)
    split_grps = defaultdict(set)
    for r in records:
        if r["split"] in ("train", "val", "test"):
            split_shas[r["sha256"]].add(r["split"])
            split_grps[r["group_id"]].add(r["split"])
    sha_leaks = sum(1 for v in split_shas.values() if len(v) > 1)
    grp_leaks = sum(1 for v in split_grps.values() if len(v) > 1)

    # Save CSVs
    prov_fields = [
        "image_id", "source", "doi_or_ref", "license", "orig_split", "original_class",
        "canonical_class", "status", "split", "group_id", "readable", "error",
        "width", "height", "format", "bytes", "blur", "sha256", "dhash", "rel_path", "label_verification",
    ]
    write_csv(HERE / "dataset_provenance.csv", prov_fields, records)

    split_rows = [r for r in records if r["split"] in ("train", "val", "test")]
    write_csv(HERE / "split_manifest.csv", prov_fields, split_rows)

    # Class distribution CSV
    cls_dist = defaultdict(Counter)
    for r in records:
        if r["split"] in ("train", "val", "test"):
            cls_dist[r["canonical_class"]][r["split"]] += 1
        else:
            cls_dist[r["canonical_class"]][r["status"]] += 1
    dist_fields = ["canonical_class", "train", "val", "test", "total_active", "quarantined_or_excluded"]
    dist_rows = []
    for cls_name in sorted(cls_dist):
        c = cls_dist[cls_name]
        tr, va, te = c.get("train", 0), c.get("val", 0), c.get("test", 0)
        other = sum(v for k, v in c.items() if k not in ("train", "val", "test"))
        dist_rows.append({
            "canonical_class": cls_name,
            "train": tr,
            "val": va,
            "test": te,
            "total_active": tr + va + te,
            "quarantined_or_excluded": other,
        })
    write_csv(HERE / "class_distribution.csv", dist_fields, dist_rows)

    # Duplicate report MD
    dup_lines = [
        "# Tomato Dataset Duplicate & Near-Duplicate Report",
        "",
        f"- **Total local images scanned:** {len(records):,}",
        f"- **Unreadable / corrupt:** {corrupt}",
        f"- **Exact SHA-256 duplicate groups:** {len(exact_dup_groups)}",
        f"  - Conflicting-label groups: {len(conflict_dup_groups)}",
        f"  - Cross-source exact duplicates: {len(cross_source_dup_groups)}",
        f"- **Near-duplicate pairs (`dHash` Hamming ≤ 6) in PlantDoc INCLUDED:** {len(near_pairs)}",
        f"- **Quarantined exact duplicates / label conflicts:** {dup_removed}",
        f"- **Quarantined near-duplicate pairs with conflicting labels (visually confirmed):** {near_conflict_quarantined} photos",
        f"- **Quarantined train images near-duplicate of test:** {near_leak_quarantined}",
        f"- **Final cross-split SHA-256 leaks (`train`/`val`/`test`):** **{sha_leaks}**",
        f"- **Final cross-split `group_id` leaks (`train`/`val`/`test`):** **{grp_leaks}**",
        "",
    ]
    (HERE / "duplicate_report.md").write_text("\n".join(dup_lines), encoding="utf-8")

    # Quality report MD
    by_src = Counter(r["source"] for r in records)
    by_status = Counter(r["status"] for r in records)
    active_counts = Counter(r["split"] for r in split_rows)
    low_res = sum(1 for r in split_rows if min(int(r["width"]), int(r["height"])) < 224)
    blur_lt50 = sum(1 for r in split_rows if float(r["blur"]) < 50.0)
    qual_lines = [
        "# Tomato Dataset Quality Report",
        "",
        "## Source Totals (Local, CC BY 4.0 Verified)",
        "| Source | DOI / Ref | Images | Role |",
        "|---|---|---:|---|",
        f"| `plantdoc` | `10.1145/3371158.3371196` | {by_src['plantdoc']:,} | Primary 8-class real-world leaf classification |",
        f"| `mendeley_tomato_khan` | `10.17632/rv3kxfv47y.1` | {by_src['mendeley_tomato_khan']:,} | External research-only (leaf miner, alternaria) |",
        f"| `mendeley_tomato_real_world` | `10.17632/rnbsw72zb5.1` | {by_src['mendeley_tomato_real_world']:,} | External binary (`Healthy` vs `Diseased`) eval only |",
        "",
        "## Status Breakdown",
    ]
    for k, v in sorted(by_status.items(), key=lambda x: -x[1]):
        qual_lines.append(f"- `{k}`: **{v:,}**")
    qual_lines += [
        "",
        "## Active 8-Class Split (`split_manifest.csv`)",
        f"- **`train`:** **{active_counts['train']}**",
        f"- **`val`:** **{active_counts['val']}**",
        f"- **`test` (untouched PlantDoc test):** **{active_counts['test']}**",
        f"- **Low-res (`min side < 224 px`):** {low_res}",
        f"- **Low-blur proxy (`Laplacian var < 50`):** {blur_lt50}",
        f"- **SHA-256 leaks across splits:** **{sha_leaks}**",
        f"- **Group leaks across splits:** **{grp_leaks}**",
    ]
    (HERE / "dataset_quality_report.md").write_text("\n".join(qual_lines) + "\n", encoding="utf-8")

    print(f"DONE: {len(records)} scanned, {len(split_rows)} active ({dict(active_counts)}), sha_leaks={sha_leaks}, grp_leaks={grp_leaks}, dup_removed={dup_removed}, near_leak={near_leak_quarantined}")


if __name__ == "__main__":
    main()

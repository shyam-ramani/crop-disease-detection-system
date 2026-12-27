"""Read-only E6.1 Independent Field Collection Audit CLI.

Zero network access, zero modification of original photographs, no GPU required.
"""

import argparse
import csv
import hashlib
import json
import os
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np
from PIL import Image, ImageOps

SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
UNSUPPORTED_IMAGE_EXTS = {".bmp", ".tif", ".tiff", ".gif", ".heic"}
ALLOWED_CROPS = {"cotton", "groundnut", "wheat", "chilli", "other", "unknown"}
ALLOWED_KNOWN_STATUS = {"known", "suspected_unknown", "confirmed_unknown", "healthy", "unverified"}
ALLOWED_EXPERT_STATUS = {"pending", "confirmed", "rejected", "disagreement"}
REQUIRED_META_FIELDS = (
    "image_id",
    "farm_id",
    "image_relative_path",
    "crop_type",
    "collection_date",
    "collector_id",
    "dataset_partition",
)


@dataclass(frozen=True)
class QualityConfig:
    min_width: int = 224
    min_height: int = 224
    blur_min: float = 50.0
    luma_min: float = 35.0
    luma_max: float = 225.0
    dhash_threshold: int = 6


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _compute_dhash_hex(rgb_image: Image.Image) -> str:
    """Compute 64-bit difference hash using Pillow + NumPy (zero extra dependencies)."""
    gray = rgb_image.convert("L").resize((9, 8), Image.Resampling.BILINEAR)
    arr = np.asarray(gray, dtype=np.int16)
    diff = arr[:, 1:] > arr[:, :-1]
    bits = diff.flatten()
    val = 0
    for b in bits:
        val = (val << 1) | int(bool(b))
    return f"{val:016x}"


def _hamming_hex(h1: str, h2: str) -> int:
    return (int(h1, 16) ^ int(h2, 16)).bit_count()


def _compute_quality_metrics(rgb_image: Image.Image) -> Tuple[float, float]:
    """Compute 224x224 Laplacian variance (float64) and mean luma."""
    w, h = rgb_image.size
    short = min(w, h)
    scale = 256.0 / short if short > 0 else 1.0
    nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    resized = rgb_image.resize((nw, nh), Image.Resampling.BILINEAR)
    left = max(0, (nw - 224) // 2)
    top = max(0, (nh - 224) // 2)
    cropped = resized.crop((left, top, min(nw, left + 224), min(nh, top + 224)))
    gray = np.asarray(cropped.convert("L"), dtype=np.float64)
    if gray.shape[0] < 3 or gray.shape[1] < 3:
        return 0.0, float(np.mean(gray)) if gray.size else 0.0
    p = np.pad(gray, 1, mode="symmetric")
    lap = p[0:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, 0:-2] + p[1:-1, 2:] - 4.0 * p[1:-1, 1:-1]
    return float(np.var(lap)), float(np.mean(gray))


def _norm_rel(path: str) -> str:
    return path.replace("\\", "/").lstrip("./")


def _load_csv_rows(path: str) -> List[Dict[str, str]]:
    if not os.path.isfile(path):
        return []
    with open(path, "r", encoding="utf-8-sig", newline="") as f:  # Excel adds a byte-order mark
        return [{k: (v or "").strip() for k, v in row.items()} for row in csv.DictReader(f)]


def _scan_image_files(data_dir: str, output_dir: str) -> List[str]:
    out_abs = os.path.abspath(output_dir)
    found: List[str] = []
    for root, _, files in os.walk(data_dir):
        if os.path.abspath(root).startswith(out_abs):
            continue
        for fn in sorted(files):
            ext = os.path.splitext(fn)[1].lower()
            if ext in SUPPORTED_EXTS or ext in UNSUPPORTED_IMAGE_EXTS:
                rel = _norm_rel(os.path.relpath(os.path.join(root, fn), data_dir))
                found.append(rel)
    return sorted(found)


def _write_csv(path: str, fieldnames: List[str], rows: List[Dict[str, Any]]) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k, "") for k in fieldnames})


def run_audit(data_dir: str, output_dir: str, qcfg: Optional[QualityConfig] = None) -> Dict[str, Any]:
    """Run read-only collection audit and write all 8 output artifacts."""
    cfg = qcfg or QualityConfig()
    data_abs = os.path.abspath(data_dir)
    out_abs = os.path.abspath(output_dir)
    if not os.path.isdir(data_abs):
        raise FileNotFoundError(f"Collection data directory not found: {data_abs}")
    os.makedirs(out_abs, exist_ok=True)

    farm_reg_path = os.path.join(data_abs, "farm_registry.csv")
    img_meta_path = os.path.join(data_abs, "image_metadata.csv")
    farm_rows = _load_csv_rows(farm_reg_path)
    meta_rows = _load_csv_rows(img_meta_path)

    metadata_errors: List[Dict[str, str]] = []
    if not os.path.isfile(farm_reg_path):
        metadata_errors.append({"image_id": "", "image_relative_path": "", "farm_id": "", "error_code": "missing_farm_registry", "details": "farm_registry.csv not found"})
    if not os.path.isfile(img_meta_path):
        metadata_errors.append({"image_id": "", "image_relative_path": "", "farm_id": "", "error_code": "missing_image_metadata", "details": "image_metadata.csv not found"})

    farms_by_id: Dict[str, Dict[str, str]] = {r["farm_id"]: r for r in farm_rows if r.get("farm_id")}
    scanned_files = _scan_image_files(data_abs, out_abs)
    scanned_set = set(scanned_files)

    meta_by_rel: Dict[str, Dict[str, str]] = {}
    farm_partitions: Dict[str, Set[str]] = defaultdict(set)
    for row in meta_rows:
        rel = _norm_rel(row.get("image_relative_path", ""))
        if rel:
            meta_by_rel[rel] = row
        fid = row.get("farm_id", "")
        part = row.get("dataset_partition", "")
        if fid and part:
            farm_partitions[fid].add(part)

    conflicted_farms = {fid for fid, parts in farm_partitions.items() if len(parts) > 1}
    for fid in sorted(conflicted_farms):
        metadata_errors.append({
            "image_id": "",
            "image_relative_path": "",
            "farm_id": fid,
            "error_code": "farm_partition_conflict",
            "details": f"Farm {fid} spans multiple partitions: {sorted(farm_partitions[fid])}",
        })

    for rel, row in sorted(meta_by_rel.items()):
        if rel not in scanned_set:
            metadata_errors.append({
                "image_id": row.get("image_id", ""),
                "image_relative_path": rel,
                "farm_id": row.get("farm_id", ""),
                "error_code": "missing_image_file",
                "details": f"Referenced image file missing on disk: {rel}",
            })

    # Inspect every scanned image on disk
    inventory: List[Dict[str, Any]] = []
    quality_flags: List[Dict[str, Any]] = []
    sha_to_rels: Dict[str, List[str]] = defaultdict(list)
    dhash_records: List[Tuple[str, str, str]] = []  # (rel, sha256, dhash)

    for rel in scanned_files:
        full_path = os.path.join(data_abs, rel.replace("/", os.sep))
        ext = os.path.splitext(rel)[1].lower()
        row = meta_by_rel.get(rel)
        img_id = row.get("image_id", "") if row else ""
        fid = row.get("farm_id", "") if row else ""
        sha = _sha256_file(full_path)
        sha_to_rels[sha].append(rel)

        readable = False
        width, height, blur_var, mean_luma = 0, 0, 0.0, 0.0
        dhash_hex = ""
        flags: List[str] = []

        if ext not in SUPPORTED_EXTS:
            flags.append("unsupported_format")
        else:
            try:
                with Image.open(full_path) as im:
                    rgb = ImageOps.exif_transpose(im).convert("RGB")
                    width, height = rgb.size
                    blur_var, mean_luma = _compute_quality_metrics(rgb)
                    dhash_hex = _compute_dhash_hex(rgb)
                    readable = True
            except Exception:
                flags.append("corrupt_unreadable")

        if readable:
            dhash_records.append((rel, sha, dhash_hex))
            if width < cfg.min_width or height < cfg.min_height:
                flags.append("below_min_dimensions")
            if blur_var < cfg.blur_min:
                flags.append("low_blur_score")
            if mean_luma < cfg.luma_min:
                flags.append("underexposed")
            if mean_luma > cfg.luma_max:
                flags.append("overexposed")

        if flags:
            quality_flags.append({
                "image_id": img_id,
                "image_relative_path": rel,
                "farm_id": fid,
                "flags": ";".join(flags),
                "width": width,
                "height": height,
                "blur_var": round(blur_var, 2),
                "mean_luma": round(mean_luma, 2),
            })

        # Metadata & consent checks
        row_errors: List[str] = []
        if row is None:
            row_errors.append("unregistered_image_file")
            metadata_errors.append({
                "image_id": "",
                "image_relative_path": rel,
                "farm_id": "",
                "error_code": "unregistered_image_file",
                "details": f"No row in image_metadata.csv for {rel}",
            })
        else:
            for req in REQUIRED_META_FIELDS:
                if not row.get(req):
                    row_errors.append(f"missing_{req}")
                    metadata_errors.append({"image_id": img_id, "image_relative_path": rel, "farm_id": fid, "error_code": f"missing_{req}", "details": f"Required field {req} is empty"})
            crop = row.get("crop_type", "").lower()
            if crop and crop not in ALLOWED_CROPS:
                row_errors.append("invalid_crop_type")
                metadata_errors.append({"image_id": img_id, "image_relative_path": rel, "farm_id": fid, "error_code": "invalid_crop_type", "details": f"Unsupported crop_type: {crop}"})
            dks = row.get("disease_known_status", "").lower()
            if dks and dks not in ALLOWED_KNOWN_STATUS:
                row_errors.append("invalid_disease_known_status")
                metadata_errors.append({"image_id": img_id, "image_relative_path": rel, "farm_id": fid, "error_code": "invalid_disease_known_status", "details": f"Invalid disease_known_status: {dks}"})
            ers = row.get("expert_review_status", "").lower()
            if ers and ers not in ALLOWED_EXPERT_STATUS:
                row_errors.append("invalid_expert_review_status")
                metadata_errors.append({"image_id": img_id, "image_relative_path": rel, "farm_id": fid, "error_code": "invalid_expert_review_status", "details": f"Invalid expert_review_status: {ers}"})
            if fid and fid not in farms_by_id:
                row_errors.append("unknown_farm_id")
                metadata_errors.append({"image_id": img_id, "image_relative_path": rel, "farm_id": fid, "error_code": "unknown_farm_id", "details": f"farm_id {fid} not found in farm_registry.csv"})
            img_consent = row.get("consent_status", "").lower()
            farm_consent = farms_by_id.get(fid, {}).get("collection_consent_status", "").lower()
            if img_consent != "verified" or (fid in farms_by_id and farm_consent != "verified"):
                row_errors.append("consent_missing_or_unverified")
                metadata_errors.append({"image_id": img_id, "image_relative_path": rel, "farm_id": fid, "error_code": "consent_missing_or_unverified", "details": f"image consent={img_consent or 'missing'}, farm consent={farm_consent or 'missing'}"})

        inventory.append({
            "image_id": img_id,
            "image_relative_path": rel,
            "farm_id": fid,
            "crop_type": (row.get("crop_type", "") if row else "").lower(),
            "disease_known_status": (row.get("disease_known_status", "") if row else "").lower(),
            "expert_review_status": (row.get("expert_review_status", "") if row else "").lower(),
            "consent_status": (row.get("consent_status", "") if row else "").lower(),
            "dataset_partition": row.get("dataset_partition", "") if row else "",
            "readable": readable,
            "width": width,
            "height": height,
            "sha256": sha,
            "dhash_hex": dhash_hex,
            "duplicate_group_id": "",
            "quality_flags": ";".join(flags),
            "metadata_errors": ";".join(row_errors),
            "acceptance_status": "",
        })

    # Exact & near-duplicate grouping
    dup_candidates: List[Dict[str, Any]] = []
    rel_to_dup_group: Dict[str, str] = {}
    non_primary_dups: Set[str] = set()
    grp_idx = 1

    for sha, rels in sorted(sha_to_rels.items()):
        if len(rels) > 1:
            gid = f"DUP_EXACT_{grp_idx:04d}"
            grp_idx += 1
            for idx, r in enumerate(rels):
                rel_to_dup_group[r] = gid
                if idx > 0:
                    non_primary_dups.add(r)
                dup_candidates.append({"duplicate_group_id": gid, "match_type": "exact_sha256", "hamming_distance": 0, "image_relative_path": r, "sha256": sha})

    for i in range(len(dhash_records)):
        r1, s1, h1 = dhash_records[i]
        for j in range(i + 1, len(dhash_records)):
            r2, s2, h2 = dhash_records[j]
            if s1 == s2:
                continue
            dist = _hamming_hex(h1, h2)
            if dist <= cfg.dhash_threshold:
                gid = rel_to_dup_group.get(r1) or rel_to_dup_group.get(r2) or f"DUP_NEAR_{grp_idx:04d}"
                if r1 not in rel_to_dup_group and r2 not in rel_to_dup_group:
                    grp_idx += 1
                rel_to_dup_group[r1] = gid
                rel_to_dup_group[r2] = gid
                non_primary_dups.add(r2)
                dup_candidates.append({"duplicate_group_id": gid, "match_type": "near_dhash", "hamming_distance": dist, "image_relative_path": r1, "sha256": s1})
                dup_candidates.append({"duplicate_group_id": gid, "match_type": "near_dhash", "hamming_distance": dist, "image_relative_path": r2, "sha256": s2})

    # Assign acceptance_status bucket
    acceptance_counts = Counter()
    farm_stats: Dict[str, Counter] = defaultdict(Counter)
    class_stats: Dict[Tuple[str, str], int] = Counter()

    for item in inventory:
        rel = item["image_relative_path"]
        item["duplicate_group_id"] = rel_to_dup_group.get(rel, "")
        errs = set(item["metadata_errors"].split(";")) - {""}
        qfs = set(item["quality_flags"].split(";")) - {""}

        if not item["readable"] or "corrupt_unreadable" in qfs or "unsupported_format" in qfs:
            status = "corrupt_unreadable"
        elif "consent_missing_or_unverified" in errs:
            status = "consent_missing"
        elif "invalid_crop_type" in errs or item["farm_id"] in conflicted_farms or item["expert_review_status"] == "rejected":
            status = "excluded_documented"
        elif errs:
            status = "pending_metadata"
        elif rel in non_primary_dups:
            status = "duplicate_candidate"
        elif item["expert_review_status"] != "confirmed":  # empty, pending or disagreement: no agreed label yet
            status = "pending_expert_review"
        else:
            status = "accepted_for_evaluation"

        item["acceptance_status"] = status
        acceptance_counts[status] += 1
        if item["farm_id"]:
            farm_stats[item["farm_id"]]["total_images"] += 1
            farm_stats[item["farm_id"]][status] += 1
        class_stats[(item["crop_type"] or "missing", item["disease_known_status"] or "missing")] += 1

    farm_summary_rows = [
        {"farm_id": fid, "total_images": c["total_images"], "accepted_for_evaluation": c["accepted_for_evaluation"], "pending_expert_review": c["pending_expert_review"], "issues_or_quarantined": c["total_images"] - c["accepted_for_evaluation"] - c["pending_expert_review"]}
        for fid, c in sorted(farm_stats.items())
    ]
    class_dist_rows = [
        {"crop_type": crop, "disease_known_status": dks, "count": cnt}
        for (crop, dks), cnt in sorted(class_stats.items())
    ]

    summary = {
        "data_dir": data_abs,
        "total_images_scanned": len(inventory),
        "distinct_farms_in_registry": len(farms_by_id),
        "distinct_farms_with_images": len(farm_stats),
        "acceptance_counts": dict(acceptance_counts),
        "metadata_error_count": len(metadata_errors),
        "quality_flag_count": len(quality_flags),
        "duplicate_candidate_rows": len(dup_candidates),
        "farm_partition_conflicts": sorted(conflicted_farms),
        "quality_thresholds": cfg.__dict__,
    }

    with open(os.path.join(out_abs, "collection_audit.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    md_lines = [
        "# E6.1 Field Collection Audit Report",
        "",
        f"- **Total images scanned:** {summary['total_images_scanned']}",
        f"- **Distinct farms (registry / with images):** {summary['distinct_farms_in_registry']} / {summary['distinct_farms_with_images']}",
        f"- **Metadata errors:** {summary['metadata_error_count']}",
        f"- **Quality flags:** {summary['quality_flag_count']}",
        f"- **Duplicate candidate entries:** {summary['duplicate_candidate_rows']}",
        f"- **Farm partition conflicts:** {len(conflicted_farms)}",
        "",
        "## Acceptance Buckets",
        "",
        "| Bucket | Count |",
        "| :--- | :---: |",
    ]
    for k, v in sorted(acceptance_counts.items()):
        md_lines.append(f"| `{k}` | {v} |")
    with open(os.path.join(out_abs, "collection_audit.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines) + "\n")

    _write_csv(os.path.join(out_abs, "image_inventory.csv"), list(inventory[0].keys()) if inventory else ["image_id", "image_relative_path", "acceptance_status"], inventory)
    _write_csv(os.path.join(out_abs, "duplicate_candidates.csv"), ["duplicate_group_id", "match_type", "hamming_distance", "image_relative_path", "sha256"], dup_candidates)
    _write_csv(os.path.join(out_abs, "metadata_errors.csv"), ["image_id", "image_relative_path", "farm_id", "error_code", "details"], metadata_errors)
    _write_csv(os.path.join(out_abs, "quality_flags.csv"), ["image_id", "image_relative_path", "farm_id", "flags", "width", "height", "blur_var", "mean_luma"], quality_flags)
    _write_csv(os.path.join(out_abs, "farm_summary.csv"), ["farm_id", "total_images", "accepted_for_evaluation", "pending_expert_review", "issues_or_quarantined"], farm_summary_rows)
    _write_csv(os.path.join(out_abs, "class_distribution.csv"), ["crop_type", "disease_known_status", "count"], class_dist_rows)

    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Read-only E6.1 independent field collection audit CLI")
    parser.add_argument("--data-dir", required=True, help="Configured local collection directory (outside Git)")
    parser.add_argument("--output", required=True, help="Output directory for audit reports and CSVs")
    parser.add_argument("--min-width", type=int, default=224)
    parser.add_argument("--min-height", type=int, default=224)
    parser.add_argument("--blur-min", type=float, default=50.0)
    parser.add_argument("--luma-min", type=float, default=35.0)
    parser.add_argument("--luma-max", type=float, default=225.0)
    parser.add_argument("--dhash-threshold", type=int, default=6)
    args = parser.parse_args()

    qcfg = QualityConfig(
        min_width=args.min_width,
        min_height=args.min_height,
        blur_min=args.blur_min,
        luma_min=args.luma_min,
        luma_max=args.luma_max,
        dhash_threshold=args.dhash_threshold,
    )
    summary = run_audit(args.data_dir, args.output, qcfg=qcfg)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

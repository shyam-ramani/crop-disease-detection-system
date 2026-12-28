"""Phase 2 — Reproducible Non-Destructive Cleaning & Quarantine Pipeline.

Does NOT modify raw images, original manifests, or locked X3 splits.
Does NOT silently relabel or delete any image.

Produces:
- data/cleaned_manifest.csv          (active research-pool rows: train, val, locked eval sets)
- data/quarantine_manifest.csv       (all excluded/held rows with explicit reason codes)
- data/original_to_cleaned_map.csv   (1-to-1 mapping for all 12,927 original photos)
- reports/cleaning_audit_log.json
- reports/phase2_cleaning_report.md
"""

from __future__ import annotations

from collections import Counter

from ml.experiments.x3_accuracy.common import (
    DATA_DIR,
    REPORTS_DIR,
    V3_CANDIDATE_DATA,
    X3_LOCKED_DATA,
    ensure_dirs,
    read_csv,
    utc_now,
    verify_locked_hashes,
    write_csv,
    write_json,
)

# Roles kept in the active cleaned pool (evaluation roles stay strictly isolated in Phase 3)
ACTIVE_ROLES = {
    "train",
    "val",
    "familiar_test",
    "unseen_test",
    "unknown_test",
    "two_condition_test",
    "names_only_test",
    "other_crop_test",
    "non_leaf_test",
}


def _quarantine_category(role: str, why: str) -> str:
    if role == "review_first" or "two_labels" in why:
        return "CONFLICTING_LABEL"
    if role == "decision_first" or "overlaps_early_and_late" in why:
        return "OVERLAPPING_COMBINED_CLASS"
    if "disputed_label" in why:
        return "DISPUTED_LABEL"
    if "exact_copy" in why:
        return "EXACT_DUPLICATE"
    if "related_to_" in why:
        return "NEAR_DUPLICATE_OR_LEAKAGE_BUFFER"
    if "gap_between_blocks" in why:
        return "SERIES_GAP_BUFFER"
    if "left_out_by_earlier_preparation" in why:
        return "EARLIER_PREP_EXCLUSION"
    if "publisher_gives_no_disease" in why:
        return "DISEASE_NAME_MISSING"
    return "OTHER_EXCLUDED"


def main() -> None:
    ensure_dirs()
    hash_check = verify_locked_hashes()
    if not hash_check["all_match"]:
        raise RuntimeError(f"Locked X3 manifest hash mismatch: {hash_check}")

    dm_rows = {r["image_id"]: r for r in read_csv(V3_CANDIDATE_DATA / "dataset_manifest.csv")}
    files_rows = {r["image_id"]: r for r in read_csv(X3_LOCKED_DATA / "files.csv")}
    tv_rows = read_csv(X3_LOCKED_DATA / "train_val_manifest.csv")
    lt_rows = read_csv(X3_LOCKED_DATA / "locked_test_manifest.csv")
    lo_rows = read_csv(X3_LOCKED_DATA / "left_out_manifest.csv")

    cleaned = []
    quarantine = []
    mapping = []
    reason_counts = Counter()
    qcat_counts = Counter()
    role_counts = Counter()
    low_blur_flags = Counter()

    def process(rows, origin_manifest: str):
        for r in rows:
            iid = r["image_id"]
            dm = dm_rows.get(iid, {})
            fi = files_rows.get(iid, {})
            file_ok = fi.get("file", "missing") == "ok"
            role = r["role"]
            why = r.get("why", "")
            blur_val = dm.get("blur", "")
            try:
                is_very_blurry = float(blur_val) < 50.0
            except (TypeError, ValueError):
                is_very_blurry = False

            label_ver = "PUBLISHER_UNVERIFIED"
            if role == "review_first":
                label_ver = "CONFLICTING_UNRESOLVED"
            elif role == "decision_first":
                label_ver = "CLASS_OVERLAP_DECISION_REQUIRED"

            base = {
                "image_id": iid,
                "sha256": r["sha256"],
                "crop": r["crop"],
                "label": r["label"],
                "source": r["source"],
                "source_group": r.get("source_group", ""),
                "origin_manifest": origin_manifest,
                "role": role,
                "why": why,
                "D1": r.get("D1", ""),
                "D2": r.get("D2", ""),
                "output": r.get("output", ""),
                "licence_state": dm.get("licence_state", "UNKNOWN"),
                "label_verification_status": label_ver,
                "width": dm.get("width", ""),
                "height": dm.get("height", ""),
                "format": dm.get("format", ""),
                "blur": blur_val,
                "blur_warning_lt50": "1" if is_very_blurry else "0",
                "original_path": dm.get("original_path", ""),
            }

            if not file_ok:
                cat = "CORRUPT_OR_MISSING_FILE"
                quarantine.append({**base, "quarantine_category": cat})
                mapping.append({"image_id": iid, "sha256": r["sha256"], "status": "QUARANTINED", "role": role, "reason_code": cat, "detail": fi.get("file", "missing")})
                qcat_counts[cat] += 1
                reason_counts[fi.get("file", "missing")] += 1
            elif role in ACTIVE_ROLES:
                cleaned.append(base)
                mapping.append({"image_id": iid, "sha256": r["sha256"], "status": "CLEANED_ACTIVE", "role": role, "reason_code": "ACTIVE_KEEP", "detail": ""})
                role_counts[role] += 1
                if is_very_blurry:
                    low_blur_flags[role] += 1
            else:
                cat = _quarantine_category(role, why)
                quarantine.append({**base, "quarantine_category": cat})
                mapping.append({"image_id": iid, "sha256": r["sha256"], "status": "QUARANTINED", "role": role, "reason_code": cat, "detail": why})
                qcat_counts[cat] += 1
                reason_counts[why or role] += 1

    process(tv_rows, "train_val_manifest.csv")
    process(lt_rows, "locked_test_manifest.csv")
    process(lo_rows, "left_out_manifest.csv")

    assert len(cleaned) + len(quarantine) == len(mapping) == 12927, "Total conservation check failed!"

    c_fields = list(cleaned[0].keys())
    q_fields = list(quarantine[0].keys())
    m_fields = ["image_id", "sha256", "status", "role", "reason_code", "detail"]

    cleaned_sha = write_csv(DATA_DIR / "cleaned_manifest.csv", c_fields, cleaned)
    quarantine_sha = write_csv(DATA_DIR / "quarantine_manifest.csv", q_fields, quarantine)
    map_sha = write_csv(DATA_DIR / "original_to_cleaned_map.csv", m_fields, mapping)

    audit_log = {
        "generated_at_utc": utc_now(),
        "total_original": len(mapping),
        "total_cleaned_active": len(cleaned),
        "total_quarantined": len(quarantine),
        "conservation_check_passed": (len(cleaned) + len(quarantine) == len(mapping)),
        "active_role_counts": dict(role_counts),
        "quarantine_category_counts": dict(qcat_counts),
        "quarantine_raw_reason_counts": dict(reason_counts),
        "blur_lt50_flagged_in_cleaned_not_removed": dict(low_blur_flags),
        "outputs_sha256": {
            "cleaned_manifest.csv": cleaned_sha,
            "quarantine_manifest.csv": quarantine_sha,
            "original_to_cleaned_map.csv": map_sha,
        },
        "policy": {
            "raw_images_modified": False,
            "labels_relabelled": False,
            "locked_split_modified": False,
            "blurry_photos_note": "Flagged for robustness evaluation; NOT silently dropped from train/test.",
        },
    }
    write_json(REPORTS_DIR / "cleaning_audit_log.json", audit_log)

    lines = [
        "# Phase 2 — Cleaning & Quarantine Pipeline Report",
        "",
        f"**Generated (UTC):** {audit_log['generated_at_utc']}  ",
        "**Conservation check:** `12,927 = " + f"{len(cleaned):,} active + {len(quarantine):,} quarantined` (**PASS**)",
        "",
        "- **Raw datasets modified:** None",
        "- **Silent relabelling:** None",
        "- **Locked split modified:** None",
        "",
        "## Active Cleaned Pool",
        "| Role | Count | Blur <50 Flagged (kept) |",
        "|---|---:|---:|",
    ]
    for k, v in sorted(role_counts.items()):
        lines.append(f"| `{k}` | {v:,} | {low_blur_flags.get(k, 0):,} |")

    lines += [
        "",
        "## Quarantine Breakdown by Category",
        "| Category | Count |",
        "|---|---:|",
    ]
    for k, v in sorted(qcat_counts.items(), key=lambda x: -x[1]):
        lines.append(f"| `{k}` | {v:,} |")

    lines += [
        "",
        "## Generated Artifacts",
        f"- `data/cleaned_manifest.csv` (`sha256`: `{cleaned_sha[:16]}...`)",
        f"- `data/quarantine_manifest.csv` (`sha256`: `{quarantine_sha[:16]}...`)",
        f"- `data/original_to_cleaned_map.csv` (`sha256`: `{map_sha[:16]}...`)",
        "- `reports/cleaning_audit_log.json`",
    ]
    (REPORTS_DIR / "phase2_cleaning_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Phase 2 complete: {len(cleaned)} active, {len(quarantine)} quarantined (total {len(mapping)}).")


if __name__ == "__main__":
    main()

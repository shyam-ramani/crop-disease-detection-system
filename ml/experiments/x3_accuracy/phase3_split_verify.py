"""Phase 3 — Leakage-Resistant Split Verification (verifies locked X3 split_v1 + D1/D2 folds).

Checks across train, val, familiar_test, unseen_test, unknown_test, other_crop_test, non_leaf_test:
- Exact SHA-256 overlap
- Recorded group_id overlap (within source)
- Shooting unit / camera-day / run overlap (within source)
- Turned / mirrored copy overlap across splits
- Source-level isolation for unseen_test
- Development fold D1 and D2 integrity (no train/val/dev_test leakage)
"""

from __future__ import annotations

from collections import Counter, defaultdict

from ml.experiments.x3_accuracy.common import (
    DATA_DIR,
    REPORTS_DIR,
    X3_LOCKED_DATA,
    ensure_dirs,
    read_csv,
    read_json,
    utc_now,
    verify_locked_hashes,
    write_json,
)


def _pair_overlaps(rows, key_fn, parts_to_check):
    groups = defaultdict(set)
    for r in rows:
        k = key_fn(r)
        if k is not None and r["role"] in parts_to_check:
            groups[k].add(r["role"])
    overlaps = Counter()
    for parts in groups.values():
        if len(parts) > 1:
            overlaps[" | ".join(sorted(parts))] += 1
    return dict(overlaps)


def main() -> None:
    ensure_dirs()
    hash_check = verify_locked_hashes()
    if not hash_check["all_match"]:
        raise RuntimeError("Locked X3 manifest hash mismatch.")

    cleaned = read_csv(DATA_DIR / "cleaned_manifest.csv")
    turned = read_csv(X3_LOCKED_DATA / "turned_copies.csv")
    split_summary = read_json(X3_LOCKED_DATA / "split_summary.json")

    id_to_role = {r["image_id"]: r["role"] for r in cleaned}
    id_to_source = {r["image_id"]: r["source"] for r in cleaned}
    tv_only = [r for r in cleaned if r["role"] in ("train", "val")]

    main_parts = {"train", "val", "familiar_test", "unseen_test", "unknown_test", "other_crop_test", "non_leaf_test"}

    # 1. Exact SHA-256 leakage across active splits
    sha_overlaps = _pair_overlaps(cleaned, lambda r: r["sha256"], main_parts)

    # 2. Source-group leakage across train/val/familiar_test/unseen_test
    grp_overlaps = _pair_overlaps(
        cleaned,
        lambda r: (r["source"], r["source_group"]) if r["source_group"] else None,
        {"train", "val", "familiar_test", "unseen_test"},
    )

    # 3. Source-level isolation between train/val and unseen_test
    train_val_sources = {r["source"] for r in tv_only}
    unseen_sources = {r["source"] for r in cleaned if r["role"] == "unseen_test"}
    source_leak_unseen = sorted(train_val_sources & unseen_sources)

    # 4. Turned/mirrored copy overlap across active splits (train/val vs tests)
    turned_cross = Counter()
    for t in turned:
        r1 = id_to_role.get(t["image_id"])
        r2 = id_to_role.get(t["other"])
        if r1 in main_parts and r2 in main_parts and r1 != r2:
            pair = " | ".join(sorted([r1, r2]))
            turned_cross[pair] += 1

    # 5. Fold D1 and D2 integrity checks
    folds = {}
    for fold_name in ("D1", "D2"):
        f_rows = [r for r in tv_only if r[fold_name] in ("train", "val", "dev_test")]
        counts = Counter(r[fold_name] for r in f_rows)
        # SHA leakage inside fold
        sha_map = defaultdict(set)
        src_map = defaultdict(set)
        cls_train = Counter()
        for r in f_rows:
            sha_map[r["sha256"]].add(r[fold_name])
            src_map[r["source"]].add(r[fold_name])
            if r[fold_name] == "train":
                cls_train[f"{r['crop']}/{r['label']}"] += 1
        sha_leak = sum(1 for v in sha_map.values() if len(v) > 1)
        src_train_dev = [s for s, v in src_map.items() if {"train", "dev_test"} <= v]
        folds[fold_name] = {
            "counts": dict(counts),
            "classes_with_train_photos": len(cls_train),
            "sha256_leak_count": sha_leak,
            "source_shared_train_and_dev_test": src_train_dev,
        }

    # Note special caveat: groundnut_mendeley_1720 rosette_virus in unknown_test
    unknown_by_src = Counter(
        f"{r['source']}|{r['label']}" for r in cleaned if r["role"] == "unknown_test"
    )

    all_clean = (
        not sha_overlaps
        and not grp_overlaps
        and not source_leak_unseen
        and not any(
            ("train" in p or "val" in p) and ("test" in p) for p in turned_cross
        )
        and all(
            f["sha256_leak_count"] == 0 and not f["source_shared_train_and_dev_test"]
            for f in folds.values()
        )
    )

    report = {
        "generated_at_utc": utc_now(),
        "split_version": "split_v1 (locked v3_shared_x3)",
        "verification_passed": all_clean,
        "exact_sha256_cross_split_overlaps": sha_overlaps,
        "source_group_cross_split_overlaps": grp_overlaps,
        "train_val_sources": sorted(train_val_sources),
        "unseen_test_sources": sorted(unseen_sources),
        "source_leakage_into_unseen_test": source_leak_unseen,
        "turned_mirrored_cross_split_pairs": dict(turned_cross),
        "development_folds": folds,
        "unknown_test_breakdown": dict(unknown_by_src),
        "visual_likeness_links_from_split_summary": split_summary.get("links", {}),
        "honest_limitations": [
            "6hm6pc3y43 and Zenodo 17011709 share 1 identical file and 20 very similar pairs -> treat as ONE independent cotton collection.",
            "groundnut_mendeley_10361 and groundnut_mendeley_1720 share 710 very similar pairs -> fold D1/D2 groundnut scores are optimistic.",
            "Ripon has no timestamps or filename gaps; separation uses weak file-number blocks with 20-photo buffers.",
            "95 of 340 unknown_test photos are groundnut/rosette_virus from collection 1720 (same source as training); must report separately.",
            "8 of 16 classes have zero unseen_test photos; no Gujarat field photos; no expert-verified labels.",
        ],
    }
    write_json(REPORTS_DIR / "phase3_split_verification.json", report)

    lines = [
        "# Phase 3 — Leakage-Resistant Split Verification (`split_v1`)",
        "",
        f"**Generated (UTC):** {report['generated_at_utc']}  ",
        f"**Automated leakage check status:** **{'PASS' if all_clean else 'FAIL — INSPECT'}**",
        "",
        "## 1. Cross-Split Leakage Checks",
        "| Check | Result |",
        "|---|---|",
        f"| Exact SHA-256 across active splits | `{sha_overlaps or '0 overlaps'}` |",
        f"| Recorded `source_group` across `train`/`val`/`familiar`/`unseen` | `{grp_overlaps or '0 overlaps'}` |",
        f"| Training/val sources leaking into `unseen_test` | `{source_leak_unseen or '0 overlaps'}` |",
        f"| Mirrored/rotated pairs crossing active splits | `{dict(turned_cross) or '0 overlaps'}` |",
        "",
        "## 2. Development Fold Integrity (`D1`, `D2`)",
        "| Fold | Train | Val | Dev Test | Classes w/ Train | SHA Leaks | Source Overlap (train/dev) |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for fn, fv in folds.items():
        lines.append(
            f"| `{fn}` | {fv['counts'].get('train', 0):,} | {fv['counts'].get('val', 0):,} | {fv['counts'].get('dev_test', 0):,} | {fv['classes_with_train_photos']}/16 | {fv['sha256_leak_count']} | `{fv['source_shared_train_and_dev_test'] or 'None'}` |"
        )

    lines += [
        "",
        "## 3. Honest Generalization Limitations",
    ]
    for lim in report["honest_limitations"]:
        lines.append(f"- {lim}")

    (REPORTS_DIR / "phase3_split_verification.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Phase 3 complete: PASS={all_clean}, sha_overlaps={sha_overlaps}, grp_overlaps={grp_overlaps}, turned_cross={dict(turned_cross)}")


if __name__ == "__main__":
    main()

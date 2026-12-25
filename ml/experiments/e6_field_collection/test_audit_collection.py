"""Synthetic unit tests for E6.1 read-only collection audit CLI (synthetic fixtures only)."""

import csv
import os
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from audit_collection import run_audit


def _save_textured_rgb(path: str, size=(256, 256), seed=42) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rng = np.random.default_rng(seed)
    arr = rng.integers(55, 200, size=(size[1], size[0], 3), dtype=np.uint8)
    Image.fromarray(arr, mode="RGB").save(path, format="JPEG", quality=95)


def _write_csv(path: str, fieldnames, rows) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


FARM_COLS = [
    "farm_id", "anonymized_farm_code", "district", "taluka", "village_code",
    "crop_types", "collection_consent_status", "collection_start_date",
    "collection_end_date", "collector_id", "farm_group_id", "notes",
]

META_COLS = [
    "image_id", "farm_id", "anonymized_farm_code", "image_relative_path",
    "crop_type", "plant_part", "suspected_condition", "expert_confirmed_label",
    "expert_review_status", "disease_known_status", "collection_date", "growth_stage",
    "lighting_condition", "background_type", "camera_type", "capture_distance",
    "capture_angle", "image_quality_status", "blur_status", "exposure_status",
    "consent_status", "collector_id", "original_sha256", "duplicate_group_id",
    "dataset_partition", "notes",
]


def _make_meta_row(**overrides):
    base = {c: "" for c in META_COLS}
    base.update({
        "image_id": "IMG_SYN_01",
        "farm_id": "FARM_SYN_01",
        "anonymized_farm_code": "FG_SYN_01",
        "image_relative_path": "raw/FARM_SYN_01/img1.jpg",
        "crop_type": "cotton",
        "plant_part": "leaf",
        "suspected_condition": "healthy",
        "expert_confirmed_label": "healthy",
        "expert_review_status": "confirmed",
        "disease_known_status": "healthy",
        "collection_date": "2026-12-25",
        "collector_id": "COL_01",
        "consent_status": "verified",
        "dataset_partition": "field_holdout",
    })
    base.update(overrides)
    return base


def _make_farm_row(farm_id="FARM_SYN_01", consent="verified"):
    return {
        "farm_id": farm_id, "anonymized_farm_code": "FG_SYN", "district": "Anand",
        "taluka": "Anand", "village_code": "VIL_01", "crop_types": "cotton",
        "collection_consent_status": consent, "collection_start_date": "2026-12-25",
        "collection_end_date": "", "collector_id": "COL_01", "farm_group_id": "FGRP_1", "notes": "synthetic",
    }


def test_valid_and_unknown_disease_cases(tmp_path):
    data = tmp_path / "data"
    out = tmp_path / "out"
    _save_textured_rgb(str(data / "raw/FARM_SYN_01/valid.jpg"), seed=1)
    _save_textured_rgb(str(data / "raw/FARM_SYN_01/unknown.jpg"), seed=2)
    _write_csv(str(data / "farm_registry.csv"), FARM_COLS, [_make_farm_row()])
    _write_csv(str(data / "image_metadata.csv"), META_COLS, [
        _make_meta_row(image_id="IMG_1", image_relative_path="raw/FARM_SYN_01/valid.jpg"),
        _make_meta_row(
            image_id="IMG_2", image_relative_path="raw/FARM_SYN_01/unknown.jpg",
            suspected_condition="novel_spot", expert_confirmed_label="unknown_unresolved",
            disease_known_status="confirmed_unknown",
        ),
    ])
    res = run_audit(str(data), str(out))
    assert res["acceptance_counts"]["accepted_for_evaluation"] == 2
    assert res["metadata_error_count"] == 0
    for fn in [
        "collection_audit.json", "collection_audit.md", "image_inventory.csv",
        "duplicate_candidates.csv", "metadata_errors.csv", "quality_flags.csv",
        "farm_summary.csv", "class_distribution.csv",
    ]:
        assert (out / fn).is_file()


def test_corrupt_image_and_missing_metadata(tmp_path):
    data = tmp_path / "data"
    out = tmp_path / "out"
    os.makedirs(data / "raw/FARM_SYN_01", exist_ok=True)
    (data / "raw/FARM_SYN_01/corrupt.jpg").write_bytes(b"not-an-image")
    _save_textured_rgb(str(data / "raw/FARM_SYN_01/unregistered.jpg"), seed=3)
    _write_csv(str(data / "farm_registry.csv"), FARM_COLS, [_make_farm_row()])
    _write_csv(str(data / "image_metadata.csv"), META_COLS, [
        _make_meta_row(image_id="IMG_CORRUPT", image_relative_path="raw/FARM_SYN_01/corrupt.jpg"),
    ])
    res = run_audit(str(data), str(out))
    assert res["acceptance_counts"]["corrupt_unreadable"] == 1
    assert res["acceptance_counts"]["pending_metadata"] == 1


def test_exact_and_near_duplicate_detection_non_destructive(tmp_path):
    data = tmp_path / "data"
    out = tmp_path / "out"
    p1 = str(data / "raw/FARM_SYN_01/orig.jpg")
    p2 = str(data / "raw/FARM_SYN_01/exact_copy.jpg")
    p3 = str(data / "raw/FARM_SYN_01/near_copy.jpg")
    _save_textured_rgb(p1, seed=10)
    (data / "raw/FARM_SYN_01/exact_copy.jpg").write_bytes((data / "raw/FARM_SYN_01/orig.jpg").read_bytes())
    with Image.open(p1) as im:
        im.save(p3, format="JPEG", quality=60)

    _write_csv(str(data / "farm_registry.csv"), FARM_COLS, [_make_farm_row()])
    _write_csv(str(data / "image_metadata.csv"), META_COLS, [
        _make_meta_row(image_id="IMG_1", image_relative_path="raw/FARM_SYN_01/orig.jpg"),
        _make_meta_row(image_id="IMG_2", image_relative_path="raw/FARM_SYN_01/exact_copy.jpg"),
        _make_meta_row(image_id="IMG_3", image_relative_path="raw/FARM_SYN_01/near_copy.jpg"),
    ])
    res = run_audit(str(data), str(out))
    assert res["acceptance_counts"]["accepted_for_evaluation"] == 1
    assert res["acceptance_counts"]["duplicate_candidate"] == 2
    assert os.path.isfile(p2) and os.path.isfile(p3)  # never deleted


def test_missing_consent_farm_invalid_crop_and_partition_conflict(tmp_path):
    data = tmp_path / "data"
    out = tmp_path / "out"
    for i in range(4):
        _save_textured_rgb(str(data / f"raw/F/img{i}.jpg"), seed=20 + i)
    _write_csv(str(data / "farm_registry.csv"), FARM_COLS, [_make_farm_row("FARM_SYN_01", "verified")])
    _write_csv(str(data / "image_metadata.csv"), META_COLS, [
        _make_meta_row(image_id="IMG_NOCONSENT", image_relative_path="raw/F/img0.jpg", consent_status="missing"),
        _make_meta_row(image_id="IMG_NOFARM", farm_id="", image_relative_path="raw/F/img1.jpg"),
        _make_meta_row(image_id="IMG_BADCROP", image_relative_path="raw/F/img2.jpg", crop_type="banana", dataset_partition="part_a"),
        _make_meta_row(image_id="IMG_CONFLICT", image_relative_path="raw/F/img3.jpg", dataset_partition="part_b"),
    ])
    res = run_audit(str(data), str(out))
    assert res["acceptance_counts"]["consent_missing"] == 1
    assert res["acceptance_counts"]["pending_metadata"] == 1
    assert res["acceptance_counts"]["excluded_documented"] == 2
    assert "FARM_SYN_01" in res["farm_partition_conflicts"]

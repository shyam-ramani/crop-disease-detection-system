"""Unit tests for E5-B2 non_plant license filtering, metadata, deduplication & split isolation."""

import os
import tempfile
import unittest

import numpy as np
from PIL import Image

from ml.experiments.e5b2.non_plant_pipeline import (
    assign_source_author_splits,
    is_approved_license,
    validate_and_deduplicate,
    validate_metadata_record,
)


class TestNonPlantPipeline(unittest.TestCase):
    def test_license_filtering(self) -> None:
        self.assertEqual(is_approved_license("CC0"), (True, "CC0"))
        self.assertEqual(is_approved_license("CC-BY-4.0"), (True, "CC BY 4.0"))
        self.assertEqual(is_approved_license("CC BY 4.0"), (True, "CC BY 4.0"))

        self.assertFalse(is_approved_license("CC BY-SA 4.0")[0])
        self.assertFalse(is_approved_license("CC BY-NC 4.0")[0])
        self.assertFalse(is_approved_license("CC BY-ND 4.0")[0])
        self.assertFalse(is_approved_license("GFDL")[0])
        self.assertFalse(is_approved_license("")[0])

    def test_attribution_metadata_validation(self) -> None:
        ok, _ = validate_metadata_record({
            "license": "CC BY 4.0",
            "source_url": "https://commons.wikimedia.org/wiki/File:Test.jpg",
            "author": "Test Photographer",
        })
        self.assertTrue(ok)

        missing_author, reason = validate_metadata_record({
            "license": "CC BY 4.0",
            "source_url": "https://commons.wikimedia.org/wiki/File:Test.jpg",
            "author": "",
        })
        self.assertFalse(missing_author)
        self.assertEqual(reason, "missing_attribution")

    def test_deduplication_and_quarantine(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p1 = os.path.join(tmp, "a.jpg")
            p2 = os.path.join(tmp, "b.jpg")
            arr = np.random.default_rng(1).integers(0, 255, (128, 128, 3), dtype=np.uint8)
            Image.fromarray(arr).save(p1, format="JPEG", quality=95)
            Image.fromarray(arr).save(p2, format="JPEG", quality=95)

            base = {
                "subcategory": "soil_ground",
                "source_name": "wikimedia_commons",
                "source_url": "https://example.com",
                "download_url": "https://example.com/img.jpg",
                "original_filename": "img.jpg",
                "author": "AuthorA",
                "license": "CC0",
                "attribution": "AuthorA",
                "author_group": "grp_a",
                "download_timestamp": "2026-12-21T00:00:00Z",
            }
            cands = [{**base, "raw_path": p1}, {**base, "raw_path": p2}]
            ver, rej, dups = validate_and_deduplicate(
                cands,
                set(),
                [],
                os.path.join(tmp, "q"),
                os.path.join(tmp, "r"),
                os.path.join(tmp, "v"),
            )
            self.assertEqual(len(ver), 1)
            self.assertEqual(len(rej), 0)
            self.assertEqual(len(dups), 1)
            self.assertEqual(dups[0]["dup_type"], "exact_sha256")

    def test_split_author_group_isolation(self) -> None:
        items = []
        for g in range(12):
            for k in range(3):
                items.append({"subcategory": "environment", "author_group": f"auth_{g}", "id": f"{g}_{k}"})
        assigned = assign_source_author_splits(items, train_ratio=0.5, val_ratio=0.25, seed=42)
        by_sp = {sp: {r["author_group"] for r in assigned if r["split"] == sp} for sp in ("train", "val", "test")}
        self.assertEqual(len(by_sp["train"] & by_sp["val"]), 0)
        self.assertEqual(len(by_sp["train"] & by_sp["test"]), 0)
        self.assertEqual(len(by_sp["val"] & by_sp["test"]), 0)


if __name__ == "__main__":
    unittest.main()

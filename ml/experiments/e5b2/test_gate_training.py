"""Unit tests for E5-B2 gate preprocessing, label mapping, split integrity & class weights."""

import csv
import os
import unittest

from PIL import Image

from ml.experiments.e1.transforms import get_e1_eval_transform
from ml.experiments.e5b2.train_gate import (
    CLASSES,
    E5B2_DATA_DIR,
    build_mobilenet_v3_small,
    compute_sqrt_class_weights,
)


class TestE5B2GateTraining(unittest.TestCase):
    def test_label_mapping_and_head(self) -> None:
        self.assertEqual(CLASSES, ["cotton_leaf", "groundnut_leaf", "other_crop_leaf", "non_plant"])
        model = build_mobilenet_v3_small(len(CLASSES), pretrained=False)
        self.assertEqual(model.classifier[3].out_features, 4)

    def test_preprocessing_shape_and_determinism(self) -> None:
        tf = get_e1_eval_transform()
        img = Image.new("RGB", (480, 320), color=(100, 150, 80))
        t1 = tf(img)
        t2 = tf(img)
        self.assertEqual(tuple(t1.shape), (3, 224, 224))
        self.assertTrue((t1 == t2).all())

    def test_sqrt_class_weights(self) -> None:
        labels = [0] * 100 + [1] * 100 + [2] * 100 + [3] * 25
        w = compute_sqrt_class_weights(labels, num_classes=4)
        self.assertEqual(len(w), 4)
        self.assertGreater(w[3], w[0])
        self.assertAlmostEqual(sum(w) / 4.0, 1.0, places=2)

    def test_gate_manifest_integrity_and_safeguards(self) -> None:
        manifest_path = os.path.join(E5B2_DATA_DIR, "gate_manifest.csv")
        stress_path = os.path.join(E5B2_DATA_DIR, "gate_stress_manifest.csv")
        with open(manifest_path, "r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        with open(stress_path, "r", encoding="utf-8") as f:
            stress = list(csv.DictReader(f))

        # Safeguard 1: np_00446 excluded from gate_manifest.csv and preserved in stress manifest
        self.assertFalse(any("np_00446" in r["image_path"] for r in rows))
        self.assertTrue(any(r["image_id"] == "np_00446" for r in stress))

        # Safeguard 2: SoilClass 100% in train, 0 in val/test
        sc_splits = {r["split"] for r in rows if "mendeley_soilclass" in r["source_dataset"]}
        self.assertEqual(sc_splits, {"train"})

        # Safeguard 3: zero sha256 & dup_group_id overlap across splits
        by_sp_sha = {sp: {r["sha256"] for r in rows if r["split"] == sp} for sp in ("train", "val", "test")}
        by_sp_grp = {sp: {r["dup_group_id"] for r in rows if r["split"] == sp} for sp in ("train", "val", "test")}
        self.assertEqual(len(by_sp_sha["train"] & by_sp_sha["val"]), 0)
        self.assertEqual(len(by_sp_sha["train"] & by_sp_sha["test"]), 0)
        self.assertEqual(len(by_sp_sha["val"] & by_sp_sha["test"]), 0)
        self.assertEqual(len(by_sp_grp["train"] & by_sp_grp["val"]), 0)
        self.assertEqual(len(by_sp_grp["train"] & by_sp_grp["test"]), 0)
        self.assertEqual(len(by_sp_grp["val"] & by_sp_grp["test"]), 0)


if __name__ == "__main__":
    unittest.main()

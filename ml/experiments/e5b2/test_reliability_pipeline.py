"""14-scenario integration test suite for E5-B5.5 ReliabilityPipeline.

Clearly distinguishes [GENUINE] model inference tests from [SIMULATED] fixture tests.
"""

import csv
import json
import os
import shutil
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import torch
from PIL import ImageFilter

from ml.experiments.e1.transforms import load_rgb_exif
from ml.experiments.e5b2.reliability_pipeline import DEFAULT_ARTIFACTS_DIR, ReliabilityPipeline

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))


def _find_manifest_sample(csv_rel: str, filters: dict) -> str:
    with open(os.path.join(_REPO_ROOT, csv_rel), "r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if all(r.get(k) == v for k, v in filters.items()):
                return os.path.join(_REPO_ROOT, r["image_path"])
    raise FileNotFoundError(f"No sample matching {filters} in {csv_rel}")


class TestReliabilityPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.pipeline = ReliabilityPipeline(DEFAULT_ARTIFACTS_DIR, device="cpu")
        # Genuine test-split images
        with open(os.path.join(_REPO_ROOT, "ml", "experiments", "e1", "data", "cotton", "metadata.csv"), "r", encoding="utf-8") as f:
            cls.cotton_test_img = os.path.join(_REPO_ROOT, next(r["original_image_path"] for r in csv.DictReader(f) if r["split"] == "test"))
        with open(os.path.join(_REPO_ROOT, "ml", "experiments", "e1", "data", "groundnut", "metadata.csv"), "r", encoding="utf-8") as f:
            cls.groundnut_test_img = os.path.join(_REPO_ROOT, next(r["original_image_path"] for r in csv.DictReader(f) if r["split"] == "test"))
        cls.other_crop_test_img = _find_manifest_sample("ml/experiments/e5b2/data/gate_manifest.csv", {"split": "test", "gate_class": "other_crop_leaf"})
        cls.non_plant_test_img = _find_manifest_sample("ml/experiments/e5b2/data/gate_manifest.csv", {"split": "test", "gate_class": "non_plant", "source_dataset": "wikimedia_commons:environment"})

    # 1. [GENUINE] Valid Cotton leaf
    def test_01_genuine_valid_cotton_leaf(self) -> None:
        res = self.pipeline.predict(self.cotton_test_img, target_crop="cotton")
        self.assertEqual(res["status"], "ACCEPTED")
        self.assertEqual(res["detected_crop"], "cotton_leaf")
        self.assertIsNotNone(res["disease_prediction"])

    # 2. [GENUINE] Valid Groundnut leaf
    def test_02_genuine_valid_groundnut_leaf(self) -> None:
        res = self.pipeline.predict(self.groundnut_test_img, target_crop="groundnut")
        self.assertEqual(res["status"], "ACCEPTED")
        self.assertEqual(res["detected_crop"], "groundnut_leaf")
        self.assertIsNotNone(res["disease_prediction"])

    # 3. [GENUINE] Blurry image
    def test_03_genuine_blurry_image(self) -> None:
        blurry = load_rgb_exif(self.cotton_test_img).filter(ImageFilter.GaussianBlur(radius=8.0))
        res = self.pipeline.predict(blurry, target_crop="cotton")
        self.assertEqual(res["status"], "REJECTED_QUALITY")
        self.assertIsNone(res["disease_prediction"])

    # 4. [SIMULATED] Invalid / corrupted image bytes
    def test_04_simulated_invalid_image(self) -> None:
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
            tmp.write(b"not_a_valid_jpeg")
            bad_path = tmp.name
        try:
            res = self.pipeline.predict(bad_path, target_crop="cotton")
            self.assertEqual(res["status"], "INTERNAL_ERROR")
            self.assertIsNone(res["disease_prediction"])
        finally:
            os.remove(bad_path)

    # 5. [GENUINE] Unsupported crop
    def test_05_genuine_unsupported_crop(self) -> None:
        res = self.pipeline.predict(self.other_crop_test_img, target_crop="cotton")
        self.assertEqual(res["status"], "REJECTED_UNSUPPORTED_CROP")
        self.assertIsNone(res["disease_prediction"])

    # 6. [GENUINE] Non-plant image
    def test_06_genuine_non_plant_image(self) -> None:
        res = self.pipeline.predict(self.non_plant_test_img, target_crop="cotton")
        self.assertEqual(res["status"], "REJECTED_NON_PLANT")
        self.assertIsNone(res["disease_prediction"])

    # 7. [SIMULATED] Low crop-gate margin (< 0.30)
    def test_07_simulated_low_gate_margin(self) -> None:
        with patch.object(self.pipeline, "_gate_probs", return_value=np.array([0.55, 0.35, 0.05, 0.05])):
            res = self.pipeline.predict(self.cotton_test_img, target_crop="cotton")
        self.assertEqual(res["status"], "REJECTED_LOW_GATE_MARGIN")
        self.assertEqual(res["detected_crop"], "uncertain")
        self.assertIsNone(res["disease_prediction"])

    # 8. [SIMULATED] Gate margin exactly 0.30 (boundary passes)
    def test_08_simulated_exact_margin_boundary(self) -> None:
        # 0.64 - 0.34 = 0.30 -> passes abstention check (>= 0.30)
        with patch.object(self.pipeline, "_gate_probs", return_value=np.array([0.64, 0.34, 0.01, 0.01])):
            res = self.pipeline.predict(self.cotton_test_img, target_crop="cotton")
        self.assertEqual(res["status"], "ACCEPTED")
        self.assertEqual(res["detected_crop"], "cotton_leaf")

    # 9. [SIMULATED] OOD Cotton-like image
    def test_09_simulated_ood_cotton_like(self) -> None:
        ood_fwd = {
            "emb": np.full(1280, 100.0, dtype=np.float64),
            "logits": torch.zeros(10, dtype=torch.float32),
            "temp": 0.6496,
        }
        with patch.object(self.pipeline, "_disease_and_ood_forward", return_value=ood_fwd):
            res = self.pipeline.predict(self.cotton_test_img, target_crop="cotton")
        self.assertEqual(res["status"], "REJECTED_OOD")
        self.assertIsNone(res["disease_prediction"])

    # 10. [SIMULATED] OOD Groundnut-like image
    def test_10_simulated_ood_groundnut_like(self) -> None:
        ood_fwd = {
            "emb": np.full(1280, 100.0, dtype=np.float64),
            "logits": torch.zeros(8, dtype=torch.float32),
            "temp": 0.8007,
        }
        with patch.object(self.pipeline, "_disease_and_ood_forward", return_value=ood_fwd):
            res = self.pipeline.predict(self.groundnut_test_img, target_crop="groundnut")
        self.assertEqual(res["status"], "REJECTED_OOD")
        self.assertIsNone(res["disease_prediction"])

    # 11. [SIMULATED] Missing checkpoint fails closed
    def test_11_simulated_missing_checkpoint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            art = os.path.join(tmp, "art")
            shutil.copytree(DEFAULT_ARTIFACTS_DIR, art)
            os.remove(os.path.join(art, "checkpoints", "cotton_efficientnet_b0_e3a_best.pt"))
            with self.assertRaises(FileNotFoundError):
                ReliabilityPipeline(art, device="cpu")

    # 12. [SIMULATED] Corrupted / SHA-256 mismatch checkpoint fails closed
    def test_12_simulated_corrupted_checkpoint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            art = os.path.join(tmp, "art")
            shutil.copytree(DEFAULT_ARTIFACTS_DIR, art)
            with open(os.path.join(art, "checkpoints", "mobilenet_v3_small_gate_weighted_best.pt"), "wb") as f:
                f.write(b"tampered")
            with self.assertRaises(ValueError):
                ReliabilityPipeline(art, device="cpu")

    # 13. [SIMULATED] Missing OOD artifact fails closed
    def test_13_simulated_missing_ood_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            art = os.path.join(tmp, "art")
            shutil.copytree(DEFAULT_ARTIFACTS_DIR, art)
            os.remove(os.path.join(art, "ood", "groundnut_e5_ood_params.npz"))
            with self.assertRaises(FileNotFoundError):
                ReliabilityPipeline(art, device="cpu")

    # 14. [SIMULATED] Invalid/NaN model probabilities fail closed
    def test_14_simulated_invalid_nan_probabilities(self) -> None:
        with patch.object(self.pipeline, "_gate_probs", return_value=np.array([np.nan, 0.5, 0.3, 0.2])):
            res = self.pipeline.predict(self.cotton_test_img, target_crop="cotton")
        self.assertEqual(res["status"], "INTERNAL_ERROR")
        self.assertIsNone(res["disease_prediction"])


if __name__ == "__main__":
    unittest.main()

"""Additional independent audit tests for E5-B5.6 ReliabilityPipeline."""

import csv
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


def _first_test_img(crop: str) -> str:
    with open(os.path.join(_REPO_ROOT, "ml", "experiments", "e1", "data", crop, "metadata.csv"), "r", encoding="utf-8") as f:
        return os.path.join(_REPO_ROOT, next(r["original_image_path"] for r in csv.DictReader(f) if r["split"] == "test"))


class TestReliabilityPipelineAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.pipeline = ReliabilityPipeline(DEFAULT_ARTIFACTS_DIR, device="cpu")
        cls.cotton_img = _first_test_img("cotton")
        with open(os.path.join(_REPO_ROOT, "ml", "experiments", "e5b2", "data", "gate_manifest.csv"), "r", encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f) if r["split"] == "test"]
        cls.other_img = os.path.join(_REPO_ROOT, next(r["image_path"] for r in rows if r["gate_class"] == "other_crop_leaf"))
        cls.non_plant_img = os.path.join(
            _REPO_ROOT,
            next(r["image_path"] for r in rows if r["gate_class"] == "non_plant" and r["source_dataset"] == "wikimedia_commons:environment"),
        )

    def test_individual_artifact_hash_mismatches(self) -> None:
        targets = [
            os.path.join("checkpoints", "cotton_efficientnet_b0_e3a_best.pt"),
            os.path.join("checkpoints", "groundnut_efficientnet_b0_e4_best.pt"),
            os.path.join("checkpoints", "mobilenet_v3_small_gate_weighted_best.pt"),
            os.path.join("ood", "cotton_e5_ood_params.npz"),
            os.path.join("ood", "groundnut_e5_ood_params.npz"),
        ]
        for rel in targets:
            with self.subTest(artifact=rel):
                with tempfile.TemporaryDirectory() as tmp:
                    art = os.path.join(tmp, "art")
                    shutil.copytree(DEFAULT_ARTIFACTS_DIR, art)
                    with open(os.path.join(art, rel), "wb") as f:
                        f.write(b"tampered_hash_bytes")
                    with self.assertRaises(ValueError):
                        ReliabilityPipeline(art, device="cpu")

    def test_ood_detector_failure_nan_fails_closed(self) -> None:
        orig_means = self.pipeline.ood_arrays["cotton"]["means"]
        bad_means = orig_means.copy()
        bad_means[0, 0] = np.nan
        with patch.dict(self.pipeline.ood_arrays["cotton"], {"means": bad_means}):
            res = self.pipeline.predict(self.cotton_img, target_crop="cotton")
        self.assertEqual(res["status"], "INTERNAL_ERROR")
        self.assertIsNone(res["disease_prediction"])

    def test_disease_classifier_failure_fails_closed(self) -> None:
        with patch.object(self.pipeline, "_disease_and_ood_forward", side_effect=RuntimeError("CUDA OOM")):
            res = self.pipeline.predict(self.cotton_img, target_crop="cotton")
        self.assertEqual(res["status"], "INTERNAL_ERROR")
        self.assertIsNone(res["disease_prediction"])

        nan_fwd = {"emb": np.zeros(1280, dtype=np.float64), "logits": torch.full((10,), float("nan")), "temp": 0.6496}
        with patch.object(self.pipeline, "_disease_and_ood_forward", return_value=nan_fwd):
            res_nan = self.pipeline.predict(self.cotton_img, target_crop="cotton")
        self.assertEqual(res_nan["status"], "INTERNAL_ERROR")
        self.assertIsNone(res_nan["disease_prediction"])

    def test_unexpected_crop_gate_output_fails_closed(self) -> None:
        fake_gate = {"predicted_class": "unexpected_class", "raw_top_class": "unexpected_class", "confidence": 0.99, "margin": 0.98, "abstained": False}
        with patch("ml.experiments.e5b2.reliability_pipeline.apply_abstention_policy", return_value=fake_gate):
            with patch.object(self.pipeline, "_disease_and_ood_forward") as mock_dis:
                res = self.pipeline.predict(self.cotton_img, target_crop="cotton")
        mock_dis.assert_not_called()
        self.assertEqual(res["status"], "REJECTED_UNSUPPORTED_CROP")
        self.assertIsNone(res["disease_prediction"])

    def test_empty_and_malformed_image_inputs(self) -> None:
        # Empty 0-byte file
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
            empty_path = tmp.name
        try:
            res_empty = self.pipeline.predict(empty_path, target_crop="cotton")
            self.assertEqual(res_empty["status"], "INTERNAL_ERROR")
            self.assertIsNone(res_empty["disease_prediction"])
        finally:
            os.remove(empty_path)

        # Malformed non-image types
        for bad_in in (None, 12345, b"rawbytes"):
            res_bad = self.pipeline.predict(bad_in, target_crop="cotton")  # type: ignore[arg-type]
            self.assertEqual(res_bad["status"], "INTERNAL_ERROR")
            self.assertIsNone(res_bad["disease_prediction"])

    def test_no_disease_inference_after_upstream_rejections(self) -> None:
        blurry = load_rgb_exif(self.cotton_img).filter(ImageFilter.GaussianBlur(radius=8.0))
        with patch.object(self.pipeline, "_disease_and_ood_forward") as mock_dis:
            r_q = self.pipeline.predict(blurry, target_crop="cotton")
            r_o = self.pipeline.predict(self.other_img, target_crop="cotton")
            r_n = self.pipeline.predict(self.non_plant_img, target_crop="cotton")
            with patch.object(self.pipeline, "_gate_probs", return_value=np.array([0.55, 0.35, 0.05, 0.05])):
                r_m = self.pipeline.predict(self.cotton_img, target_crop="cotton")

        mock_dis.assert_not_called()
        self.assertEqual(r_q["status"], "REJECTED_QUALITY")
        self.assertEqual(r_o["status"], "REJECTED_UNSUPPORTED_CROP")
        self.assertEqual(r_n["status"], "REJECTED_NON_PLANT")
        self.assertEqual(r_m["status"], "REJECTED_LOW_GATE_MARGIN")


if __name__ == "__main__":
    unittest.main()

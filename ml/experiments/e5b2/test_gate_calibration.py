"""Unit tests for E5-B5.1 validation-calibrated Crop/Leaf Gate abstention policy."""

import json
import os
import unittest

import numpy as np

from ml.experiments.e5b2.calibrate_gate_abstention import apply_abstention_policy
from ml.experiments.e5b2.train_gate import CLASSES

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
_CAL_CFG_PATH = os.path.join(
    _REPO_ROOT,
    "ml",
    "experiments",
    "e5b2",
    "inference_artifacts",
    "configs",
    "crop_gate_e5b2_calibrated_v1_config.json",
)
_ORIG_CFG_PATH = os.path.join(
    _REPO_ROOT,
    "ml",
    "experiments",
    "e5b2",
    "inference_artifacts",
    "configs",
    "crop_gate_e5b2_config.json",
)


class TestGateCalibration(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        with open(_CAL_CFG_PATH, "r", encoding="utf-8") as f:
            cls.cal_cfg = json.load(f)
        with open(_ORIG_CFG_PATH, "r", encoding="utf-8") as f:
            cls.orig_cfg = json.load(f)
        cls.tau_conf = float(cls.cal_cfg["abstention_threshold"])
        cls.tau_margin = float(cls.cal_cfg["abstention_margin_threshold"])

    def test_original_e5b5_config_untouched(self) -> None:
        self.assertIsNone(self.orig_cfg["abstention_threshold"])
        self.assertEqual(self.cal_cfg["config_version"], "calibrated_v1")

    def test_confident_supported_crop(self) -> None:
        probs = np.array([0.95, 0.02, 0.02, 0.01])
        res = apply_abstention_policy(probs, CLASSES, self.tau_conf, self.tau_margin)
        self.assertFalse(res["abstained"])
        self.assertEqual(res["predicted_class"], "cotton_leaf")

    def test_low_confidence_prediction(self) -> None:
        # Even if margin check is paired with explicit confidence threshold (e.g. 0.70)
        probs = np.array([0.52, 0.25, 0.13, 0.10])
        res = apply_abstention_policy(probs, CLASSES, tau_conf=0.70, tau_margin=self.tau_margin)
        self.assertTrue(res["abstained"])
        self.assertEqual(res["predicted_class"], "uncertain")

    def test_low_margin_prediction(self) -> None:
        # Top-1 = 0.65, Top-2 = 0.30 -> margin 0.35 < tau_margin (0.50)
        probs = np.array([0.65, 0.30, 0.03, 0.02])
        res = apply_abstention_policy(probs, CLASSES, self.tau_conf, self.tau_margin)
        self.assertTrue(res["abstained"])
        self.assertEqual(res["predicted_class"], "uncertain")

    def test_unsupported_crop(self) -> None:
        probs = np.array([0.02, 0.03, 0.92, 0.03])
        res = apply_abstention_policy(probs, CLASSES, self.tau_conf, self.tau_margin)
        self.assertFalse(res["abstained"])
        self.assertEqual(res["predicted_class"], "other_crop_leaf")

    def test_non_plant(self) -> None:
        probs = np.array([0.01, 0.01, 0.06, 0.92])
        res = apply_abstention_policy(probs, CLASSES, self.tau_conf, self.tau_margin)
        self.assertFalse(res["abstained"])
        self.assertEqual(res["predicted_class"], "non_plant")

    def test_invalid_probabilities(self) -> None:
        for bad in (
            np.array([0.5, 0.5, 0.5, 0.5]),
            np.array([-0.1, 0.6, 0.3, 0.2]),
            np.array([np.nan, 0.5, 0.3, 0.2]),
            np.array([0.5, 0.5]),
        ):
            with self.assertRaises(ValueError):
                apply_abstention_policy(bad, CLASSES, self.tau_conf, self.tau_margin)


if __name__ == "__main__":
    unittest.main()

"""Inference parity tests for E5-B5 exported frozen reliability artifacts."""

import json
import os
import shutil
import tempfile
import unittest

import numpy as np
import torch
import torch.nn.functional as F

from ml.experiments.e1.train_e1 import build_efficientnet_b0
from ml.experiments.e1.transforms import get_e1_eval_transform, load_rgb_exif
from ml.experiments.e5.run_e5 import score_energy, score_mahalanobis
from ml.experiments.e5b2.exported_inference import ExportedReliabilityBundle
from ml.experiments.e5b2.sample_images import BLOCKED_REASON, leaf_photo, trained_weights_available
from ml.experiments.e5b2.train_gate import CLASSES as GATE_CLASSES
from ml.experiments.e5b2.train_gate import build_mobilenet_v3_small

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
_ART_DIR = os.path.join(_REPO_ROOT, "ml", "experiments", "e5b2", "inference_artifacts")


_SOURCE_CHECKPOINTS = (
    "ml/experiments/e3/outputs/e3a_label_smoothing/cotton/cotton_efficientnet_b0_e3a_best.pt",
    "ml/experiments/e4/outputs/groundnut/groundnut_efficientnet_b0_e4_best.pt",
    "ml/experiments/e5b2/outputs/weighted/mobilenet_v3_small_gate_weighted_best.pt",
)


@unittest.skipUnless(trained_weights_available(*_SOURCE_CHECKPOINTS), BLOCKED_REASON)
class TestInferenceParity(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle_cpu = ExportedReliabilityBundle(_ART_DIR, device="cpu")
        with open(os.path.join(_ART_DIR, "manifest.json"), "r", encoding="utf-8") as f:
            cls.manifest = json.load(f)

    def test_cpu_disease_and_ood_parity_with_original_experiments(self) -> None:
        tf = get_e1_eval_transform()
        for crop, src_ckpt_rel, expected_T in [
            ("cotton", "ml/experiments/e3/outputs/e3a_label_smoothing/cotton/cotton_efficientnet_b0_e3a_best.pt", 0.6496),
            ("groundnut", "ml/experiments/e4/outputs/groundnut/groundnut_efficientnet_b0_e4_best.pt", 0.8007),
        ]:
            img_path = leaf_photo(crop)
            rgb = load_rgb_exif(img_path)

            # Original experiment calculation on CPU
            ckpt = torch.load(os.path.join(_REPO_ROOT, src_ckpt_rel), map_location="cpu", weights_only=False)
            orig_model = build_efficientnet_b0(len(ckpt["class_names"]))
            orig_model.load_state_dict(ckpt["model_state_dict"])
            orig_model.eval()
            with torch.no_grad():
                x = tf(rgb).unsqueeze(0)
                emb = orig_model.avgpool(orig_model.features(x)).flatten(1)
                logits = orig_model.classifier(emb)
                orig_probs = F.softmax(logits / expected_T, dim=1).squeeze(0).numpy()

            orig_energy = float(score_energy(logits.numpy(), expected_T)[0])
            exp_res = self.bundle_cpu.predict_disease_and_ood(rgb, crop)

            # 1, 2, 3, 4: Class ordering, preprocessing, temperature, predictions match
            self.assertEqual(self.bundle_cpu.disease_cfgs[crop]["class_names"], list(ckpt["class_names"]))
            self.assertAlmostEqual(float(self.bundle_cpu.disease_cfgs[crop]["temperature"]), expected_T, places=6)
            self.assertEqual(exp_res["predicted_class"], ckpt["class_names"][int(np.argmax(orig_probs))])
            np.testing.assert_allclose(exp_res["probs"], orig_probs, atol=1e-5)

            # 5, 6: Energy_T & Mahalanobis & threshold decision parity
            self.assertAlmostEqual(exp_res["energy_t"], orig_energy, places=5)
            orig_maha = float(
                score_mahalanobis(
                    emb.numpy().astype(np.float64),
                    self.bundle_cpu.ood_arrays[crop]["means"],
                    self.bundle_cpu.ood_arrays[crop]["precision"],
                )[0]
            )
            self.assertAlmostEqual(exp_res["mahalanobis"], orig_maha, places=4)
            self.assertEqual(
                exp_res["ood_rejected"],
                exp_res["combined_ood_score"] > self.bundle_cpu.ood_cfgs[crop]["threshold_val95"],
            )

    def test_cpu_crop_gate_parity(self) -> None:
        rgb = load_rgb_exif(leaf_photo("cotton"))
        tf = get_e1_eval_transform()
        src_ckpt = os.path.join(_REPO_ROOT, "ml", "experiments", "e5b2", "outputs", "weighted", "mobilenet_v3_small_gate_weighted_best.pt")
        ckpt = torch.load(src_ckpt, map_location="cpu", weights_only=False)
        orig_gate = build_mobilenet_v3_small(len(GATE_CLASSES), pretrained=False)
        orig_gate.load_state_dict(ckpt["model_state_dict"])
        orig_gate.eval()
        with torch.no_grad():
            probs_orig = F.softmax(orig_gate(tf(rgb).unsqueeze(0)) / 1.6212, dim=1).squeeze(0).numpy()

        res_exp = self.bundle_cpu.predict_gate(rgb)
        self.assertEqual(self.bundle_cpu.gate_cfg["class_names"], GATE_CLASSES)
        self.assertEqual(res_exp["predicted_class"], GATE_CLASSES[int(np.argmax(probs_orig))])
        np.testing.assert_allclose(res_exp["probs"], probs_orig, atol=1e-5)
        self.assertIsNone(self.bundle_cpu.gate_cfg["abstention_threshold"])

    def test_quality_gate_threshold_parity(self) -> None:
        rgb = load_rgb_exif(leaf_photo("cotton"))
        q = self.bundle_cpu.check_quality(rgb, "cotton")
        self.assertAlmostEqual(q["blur_min"], 76.094838, places=6)
        self.assertTrue(isinstance(q["passed"], bool))

    def test_missing_or_corrupted_artifacts_fail_safely(self) -> None:
        with self.assertRaises(FileNotFoundError):
            ExportedReliabilityBundle(os.path.join(_ART_DIR, "nonexistent_dir"), device="cpu")

        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(_ART_DIR, os.path.join(tmp, "art"))
            bad_ckpt = os.path.join(tmp, "art", "checkpoints", "cotton_efficientnet_b0_e3a_best.pt")
            with open(bad_ckpt, "wb") as f:
                f.write(b"corrupted_bytes")
            with self.assertRaises(Exception):
                ExportedReliabilityBundle(os.path.join(tmp, "art"), device="cpu")


if __name__ == "__main__":
    unittest.main()

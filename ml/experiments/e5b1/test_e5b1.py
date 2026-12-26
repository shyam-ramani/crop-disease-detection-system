"""Unit tests for E5-B1 blur metrics, preprocessing, aggregation, and leakage prevention."""

import unittest

import numpy as np
from PIL import Image, ImageFilter

from ml.experiments.e1.transforms import get_e1_eval_transform
from ml.experiments.e5b1.blur_metrics import (
    calibrate_blur_thresholds_val_only,
    compute_all_quality_metrics_from_image,
    fft_high_freq_energy,
    laplacian_variance_float64,
    preprocess_224_rgb,
    tenengrad_score,
    to_224_gray_float64,
)
from ml.experiments.e5b1.run_e5b1 import (
    calibrate_ood_pipeline_val_only,
    compute_group_breakdowns,
)


def _make_sharp_checkerboard(w: int = 400, h: int = 300, block: int = 8) -> Image.Image:
    yy, xx = np.indices((h, w))
    pat = (((yy // block) + (xx // block)) % 2) * 255
    rgb = np.stack([pat, pat, pat], axis=-1).astype(np.uint8)
    return Image.fromarray(rgb, mode="RGB")


class TestE5B1(unittest.TestCase):
    def test_blur_metrics_unclamped_and_monotonic(self) -> None:
        sharp_img = _make_sharp_checkerboard()
        blur_img = sharp_img.filter(ImageFilter.GaussianBlur(radius=6.0))

        m_sharp = compute_all_quality_metrics_from_image(sharp_img)
        m_blur = compute_all_quality_metrics_from_image(blur_img)

        # Unclamped float64 Laplacian variance on sharp binary edges exceeds uint8 range
        self.assertGreater(m_sharp["laplacian_var"], 255.0)
        self.assertGreater(m_sharp["laplacian_var"], m_blur["laplacian_var"])
        self.assertGreater(m_sharp["tenengrad"], m_blur["tenengrad"])
        self.assertGreater(m_sharp["fft_hf_ratio"], m_blur["fft_hf_ratio"])

        # Direct array helpers
        g_sharp = to_224_gray_float64(sharp_img)
        self.assertEqual(g_sharp.shape, (224, 224))
        self.assertEqual(g_sharp.dtype, np.float64)
        self.assertGreater(laplacian_variance_float64(g_sharp), 255.0)
        self.assertGreater(tenengrad_score(g_sharp), 0.0)
        self.assertGreater(fft_high_freq_energy(g_sharp), 0.0)

    def test_preprocessing_consistency_with_e1_eval(self) -> None:
        img = _make_sharp_checkerboard(w=480, h=320)
        crop_224 = preprocess_224_rgb(img)
        self.assertEqual(crop_224.size, (224, 224))

        # Verify exact match against get_e1_eval_transform() after ImageNet denorm
        e1_tf = get_e1_eval_transform()
        tensor_e1 = e1_tf(img)
        mean = np.array([0.485, 0.456, 0.406])[:, None, None]
        std = np.array([0.229, 0.224, 0.225])[:, None, None]
        reconstructed = np.clip(np.round((tensor_e1.numpy() * std + mean) * 255.0), 0, 255).astype(np.uint8)
        reconstructed = np.transpose(reconstructed, (1, 2, 0))
        np.testing.assert_allclose(np.asarray(crop_224, dtype=np.int16), reconstructed.astype(np.int16), atol=1)

    def test_quality_gate_threshold_calibration(self) -> None:
        val_scores = np.linspace(10.0, 100.0, 101)
        taus = calibrate_blur_thresholds_val_only(val_scores)
        self.assertLessEqual(taus["val_p1"], taus["val_p2"])
        self.assertLessEqual(taus["val_p2"], taus["val_p5"])
        self.assertAlmostEqual(taus["val_p2"], float(np.percentile(val_scores, 2.0)), places=6)

    def test_source_level_metric_aggregation(self) -> None:
        id_scores = np.array([0.1, 0.2, 0.3, 0.4])
        ood_scores = np.array([0.8, 0.9, 0.25, 0.35])
        ood_rows = [
            {"ood_crop": "chilli", "source_dataset": "src_a"},
            {"ood_crop": "chilli", "source_dataset": "src_a"},
            {"ood_crop": "wheat", "source_dataset": "src_b"},
            {"ood_crop": "wheat", "source_dataset": "src_b"},
        ]
        by_src = compute_group_breakdowns(id_scores, ood_scores, ood_rows, "source_dataset", threshold=0.5)
        self.assertEqual(set(by_src.keys()), {"src_a", "src_b"})
        self.assertEqual(by_src["src_a"]["n_ood"], 2)
        self.assertEqual(by_src["src_a"]["auroc"], 1.0)
        self.assertEqual(by_src["src_a"]["ood_detection_rate"], 1.0)
        self.assertEqual(by_src["src_b"]["n_ood"], 2)
        self.assertEqual(by_src["src_b"]["ood_detection_rate"], 0.0)

    def test_no_test_set_threshold_tuning(self) -> None:
        rng = np.random.default_rng(42)
        val_folds = np.repeat(np.arange(5), 20)
        ood_val_folds = np.repeat(np.arange(5), 10)
        val_e = rng.normal(-2.0, 0.5, size=100)
        val_m = rng.normal(100.0, 20.0, size=100)
        ood_e = rng.normal(0.0, 0.5, size=50)
        ood_m = rng.normal(300.0, 30.0, size=50)

        # Calibration function does not accept test/ood_test arrays at all
        p1 = calibrate_ood_pipeline_val_only(val_folds, ood_val_folds, val_e, val_m, ood_e, ood_m, "robust")
        p2 = calibrate_ood_pipeline_val_only(val_folds, ood_val_folds, val_e, val_m, ood_e, ood_m, "robust")
        self.assertEqual(p1, p2)


if __name__ == "__main__":
    unittest.main()

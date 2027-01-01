"""Regression tests for heuristic leaf visibility and real-world image robustness."""

import numpy as np
import pytest
import synthetic
from PIL import Image, ImageDraw, ImageFilter

from app.core.config import Settings, settings
from app.services.image_analysis import leaf_region, quality
from app.services.image_analysis.orchestrator import analyse


def _add_texture(arr: np.ndarray, seed: int = 0, strength: int = 18) -> np.ndarray:
    """Add deterministic high-frequency texture so synthetic leaves look sharp."""
    rng = np.random.default_rng(seed)
    noise = rng.integers(-strength, strength + 1, size=arr.shape, dtype=np.int16)
    return np.clip(arr.astype(np.int16) + noise, 0, 255).astype(np.uint8)


def _canvas(size=(320, 320), color=(190, 190, 190), seed: int = 1, texture: int = 8) -> Image.Image:
    base = np.full((size[1], size[0], 3), color, dtype=np.uint8)
    if texture > 0:
        base = _add_texture(base, seed=seed, strength=texture)
    return Image.fromarray(base, mode="RGB")


def _draw_textured_ellipse(img: Image.Image, box, color, seed: int = 7, strength: int = 24) -> Image.Image:
    arr = np.asarray(img).copy()
    mask_img = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask_img).ellipse(box, fill=255)
    mask = np.asarray(mask_img) > 127
    patch = _add_texture(np.full_like(arr, color), seed=seed, strength=strength)
    arr[mask] = patch[mask]
    return Image.fromarray(arr, mode="RGB")


def _draw_textured_rect(img: Image.Image, box, color, seed: int = 13, strength: int = 14) -> Image.Image:
    arr = np.asarray(img).copy()
    mask_img = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask_img).rectangle(box, fill=255)
    mask = np.asarray(mask_img) > 127
    patch = _add_texture(np.full_like(arr, color), seed=seed, strength=strength)
    arr[mask] = patch[mask]
    return Image.fromarray(arr, mode="RGB")


# --- Feature flag defaults & production behavior preservation -----------------------------------------------------------


def test_feature_flag_defaults_to_off(monkeypatch):
    monkeypatch.delenv("ENABLE_LEAF_VISIBILITY_CHECK", raising=False)
    assert Settings().enable_leaf_visibility_check is False


def test_flag_off_preserves_exact_quality_indicators(_shared_managers, monkeypatch):
    cfg = _shared_managers[2]
    monkeypatch.setattr(settings, "enable_leaf_visibility_check", False)
    seen = {i.name: i for i in quality.assess(synthetic.textured_image(), "cotton", cfg)}
    assert "leaf_visibility" not in seen
    assert "skin_share" not in seen
    assert "leaf_region_blur" not in seen
    assert seen["occlusion"].status == "NOT_MEASURED"
    assert quality.leaf_visibility_reasons(synthetic.non_plant_image(), "cotton", cfg) == []


def test_flag_on_adds_not_approved_heuristic_indicators(_shared_managers, monkeypatch):
    cfg = _shared_managers[2]
    monkeypatch.setattr(settings, "enable_leaf_visibility_check", True)
    img = _draw_textured_ellipse(_canvas(), (60, 50, 260, 270), (50, 145, 55))
    seen = {i.name: i for i in quality.assess(img, "cotton", cfg)}
    for name in ("leaf_visibility", "skin_share", "leaf_region_blur", "occlusion"):
        assert name in seen
        assert seen[name].limit_status == "NOT_APPROVED"


# --- Hand-held leaves & skin visibility ---------------------------------------------------------------------------------


def test_hand_held_leaf_with_moderate_skin_is_accepted():
    # Neutral soil/wall background with a clear green leaf and fingers holding the bottom edge.
    img = _canvas(color=(150, 145, 140), seed=2, texture=12)
    img = _draw_textured_ellipse(img, (55, 35, 265, 255), (48, 142, 52), seed=3, strength=24)
    # Fingers holding the lower side of the leaf (warm skin tone)
    img = _draw_textured_rect(img, (110, 240, 210, 320), (205, 152, 122), seed=4, strength=10)
    res = leaf_region.assess_leaf_visibility(img)
    assert res.sufficient_visibility is True
    assert res.status == "OK"
    assert res.skin_share > 0.03
    assert "HAND_OR_SKIN_VISIBLE" in res.notes
    assert "HEAVY_OCCLUSION" not in res.warnings
    assert "INSUFFICIENT_LEAF_VISIBILITY" not in res.warnings


def test_hand_or_skin_dominating_frame_is_flagged_insufficient():
    img = _canvas(color=(205, 150, 120), seed=5, texture=12)  # skin-toned hand/arm filling frame
    res = leaf_region.assess_leaf_visibility(img)
    assert res.sufficient_visibility is False
    assert res.status == "INSUFFICIENT_VISIBILITY"
    assert res.skin_share >= leaf_region.DEFAULT_HEAVY_SKIN_SHARE
    assert "HEAVY_OCCLUSION" in res.warnings
    assert "INSUFFICIENT_LEAF_VISIBILITY" in res.warnings


# --- Backgrounds --------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("bg_color", [(235, 235, 235), (125, 125, 125), (120, 165, 225), (35, 35, 35)])
def test_non_plant_backgrounds_report_insufficient_leaf_visibility(bg_color):
    img = _canvas(color=bg_color, seed=10, texture=10)
    res = leaf_region.assess_leaf_visibility(img)
    assert res.sufficient_visibility is False
    assert res.status == "INSUFFICIENT_VISIBILITY"
    assert "INSUFFICIENT_LEAF_VISIBILITY" in res.warnings
    assert res.leaf_share < leaf_region.DEFAULT_MIN_LEAF_SHARE


def test_clear_leaf_on_textured_background_has_centered_bbox():
    img = _canvas(color=(160, 155, 150), seed=11, texture=18)
    img = _draw_textured_ellipse(img, (64, 64, 256, 256), (42, 138, 48), seed=12, strength=25)
    res = leaf_region.assess_leaf_visibility(img)
    assert res.sufficient_visibility is True
    assert res.status == "OK"
    assert res.leaf_bbox is not None
    left, top, right, bottom = res.leaf_bbox
    assert 0.15 <= left <= 0.25 and 0.75 <= right <= 0.85
    assert 0.15 <= top <= 0.25 and 0.75 <= bottom <= 0.85
    assert res.leaf_bbox_area > 0.25


# --- Diseased leaves (chlorosis, necrotic spots, rust, powdery mildew) --------------------------------------------------


def test_yellowed_chlorotic_leaf_remains_visible():
    img = _canvas(color=(140, 140, 140), seed=20, texture=10)
    # Yellow-green chlorotic leaf
    img = _draw_textured_ellipse(img, (50, 45, 270, 275), (185, 190, 50), seed=21, strength=22)
    res = leaf_region.assess_leaf_visibility(img)
    assert res.sufficient_visibility is True
    assert res.status == "OK"
    assert res.center_leaf_share > 0.45


def test_diseased_leaf_with_necrotic_brown_spots_and_pale_patches_remains_visible():
    img = _canvas(color=(180, 180, 180), seed=22, texture=8)
    img = _draw_textured_ellipse(img, (40, 40, 280, 280), (50, 140, 48), seed=23, strength=24)
    # Add dark necrotic spots, brown rust lesions, and pale mildew-like patches inside the leaf
    img = _draw_textured_ellipse(img, (95, 90, 155, 150), (65, 42, 28), seed=24, strength=18)
    img = _draw_textured_ellipse(img, (165, 110, 225, 170), (155, 85, 32), seed=25, strength=18)
    img = _draw_textured_ellipse(img, (115, 175, 195, 235), (215, 215, 200), seed=26, strength=16)

    masks = leaf_region.compute_leaf_masks(img)
    assert masks["filled_leaf"].mean() > masks["raw_leaf"].mean()

    res = leaf_region.assess_leaf_visibility(img)
    assert res.sufficient_visibility is True
    assert res.status == "OK"
    # Theoretical area of circle (radius 120) inside 320x320 is pi * 120^2 / 320^2 ~= 0.44
    assert res.leaf_share > 0.35


# --- Occlusion ----------------------------------------------------------------------------------------------------------


def test_partial_edge_occlusion_still_allows_visible_leaf():
    img = _canvas(color=(150, 150, 150), seed=30, texture=10)
    img = _draw_textured_ellipse(img, (40, 40, 280, 280), (45, 140, 50), seed=31, strength=24)
    # Small dark strap/edge crossing top corner
    img = _draw_textured_rect(img, (0, 0, 100, 65), (30, 30, 30), seed=32, strength=6)
    res = leaf_region.assess_leaf_visibility(img)
    assert res.sufficient_visibility is True
    assert "INSUFFICIENT_LEAF_VISIBILITY" not in res.warnings


def test_heavy_central_occlusion_is_flagged():
    img = _canvas(color=(150, 150, 150), seed=33, texture=10)
    img = _draw_textured_ellipse(img, (40, 40, 280, 280), (45, 140, 50), seed=34, strength=24)
    # Large skin-toned palm blocking the middle of the leaf
    img = _draw_textured_rect(img, (55, 55, 265, 265), (200, 148, 118), seed=35, strength=10)
    res = leaf_region.assess_leaf_visibility(img)
    assert res.sufficient_visibility is False
    assert res.status == "INSUFFICIENT_VISIBILITY"
    assert "HEAVY_OCCLUSION" in res.warnings


# --- Blur ---------------------------------------------------------------------------------------------------------------


def test_globally_blurred_leaf_is_flagged_blurry():
    img = _canvas(color=(140, 140, 140), seed=40, texture=12)
    img = _draw_textured_ellipse(img, (50, 50, 270, 270), (50, 145, 55), seed=41, strength=24)
    blurred = img.filter(ImageFilter.GaussianBlur(radius=6))
    res = leaf_region.assess_leaf_visibility(blurred, blur_min=35.0)
    assert "LEAF_BLURRY" in res.warnings
    assert res.status == "LOW_VISIBILITY"
    assert res.leaf_blur_score is not None and res.leaf_blur_score < 35.0


def test_sharp_background_with_blurred_leaf_region_is_detected():
    # High-texture sharp background
    bg = _canvas(color=(150, 150, 150), seed=42, texture=45)
    # Smooth/blurred leaf in the middle (low Laplacian variance inside leaf mask)
    img = _draw_textured_ellipse(bg, (70, 70, 250, 250), (48, 148, 52), seed=43, strength=1)
    res = leaf_region.assess_leaf_visibility(img, blur_min=35.0)
    assert res.leaf_blur_score is not None
    assert res.whole_blur_score > res.leaf_blur_score * 5
    assert "LEAF_BLURRY" in res.warnings


# --- Insufficient leaf visibility (tiny/distant leaf) -------------------------------------------------------------------


def test_tiny_distant_leaf_is_insufficient():
    img = _canvas(color=(170, 170, 170), seed=50, texture=10)
    img = _draw_textured_ellipse(img, (15, 15, 65, 65), (48, 142, 52), seed=51, strength=20)
    res = leaf_region.assess_leaf_visibility(img)
    assert res.sufficient_visibility is False
    assert res.status == "INSUFFICIENT_VISIBILITY"
    assert "INSUFFICIENT_LEAF_VISIBILITY" in res.warnings


# --- Orchestrator integration & safety ----------------------------------------------------------------------------------


def test_orchestrator_holds_back_insufficient_leaf_only_when_flag_on(_shared_managers, monkeypatch):
    v1, _v2, cfg = _shared_managers
    predictor = v1.get_predictor("cotton")
    synthetic.set_logits(predictor.model, synthetic.one_hot_logits(len(predictor.class_names), 0, 9.0))
    from types import SimpleNamespace

    class FakeCrop:
        version = "fake-crop"

        def look(self, _rgb):
            return {"predicted_class": "cotton_leaf", "confidence": 0.95, "margin": 0.9}

    class FakeSecond:
        version = "fake-second"

        def predict(self, _rgb):
            return {"class": predictor.class_names[0], "confidence": 0.95}

    models = SimpleNamespace(crop_signal=FakeCrop(), second={"cotton": FakeSecond()})
    grey_bg = _canvas(color=(135, 135, 135), seed=60, texture=24)  # sharp grey non-leaf photo

    # Flag OFF: existing behavior untouched
    monkeypatch.setattr(settings, "enable_leaf_visibility_check", False)
    resp_off = analyse(predictor, "1.0.0", models, cfg, None, grey_bg, "cotton")
    assert "INSUFFICIENT_LEAF_VISIBILITY" not in resp_off.decision_reasons

    # Flag ON: held back safely
    monkeypatch.setattr(settings, "enable_leaf_visibility_check", True)
    resp_on = analyse(predictor, "1.0.0", models, cfg, None, grey_bg, "cotton")
    assert resp_on.final_status != "ACCEPTED"
    assert resp_on.displayable_class is None
    assert "INSUFFICIENT_LEAF_VISIBILITY" in resp_on.decision_reasons
    assert len(resp_on.trace) == 9


def test_does_not_mutate_input_and_handles_edge_image_modes():
    for mode in ("RGB", "RGBA", "L"):
        base = _draw_textured_ellipse(_canvas(size=(64, 48)), (10, 8, 54, 40), (48, 145, 52))
        img = base.convert(mode)
        before = img.tobytes()
        res = leaf_region.assess_leaf_visibility(img)
        assert img.tobytes() == before
        assert np.isfinite(res.leaf_share) and np.isfinite(res.occlusion_score) and np.isfinite(res.whole_blur_score)
        d = res.to_dict()
        assert set(d) >= {"status", "sufficient_visibility", "leaf_share", "skin_share", "occlusion_score", "warnings"}

    tiny = Image.new("RGB", (4, 4), (50, 140, 50))
    assert np.isfinite(leaf_region.assess_leaf_visibility(tiny).leaf_share)


def test_real_committed_leaf_fixtures_pass_visibility(leaf_bytes):
    import io

    for name in ("cotton", "groundnut"):
        img = Image.open(io.BytesIO(leaf_bytes[name])).convert("RGB")
        res = leaf_region.assess_leaf_visibility(img)
        assert res.sufficient_visibility is True, f"{name}: {res}"
        assert res.leaf_share >= leaf_region.DEFAULT_MIN_LEAF_SHARE


# --- Pre-commit hardening: fail-safe degradation & single-pass execution ------------------------------------------------


def _make_fake_models(predicted_class: str):
    from types import SimpleNamespace

    class FakeCrop:
        version = "fake-crop"

        def look(self, _rgb):
            return {"predicted_class": "cotton_leaf", "confidence": 0.95, "margin": 0.9}

    class FakeSecond:
        version = "fake-second"

        def predict(self, _rgb):
            return {"class": predicted_class, "confidence": 0.95}

    return SimpleNamespace(crop_signal=FakeCrop(), second={"cotton": FakeSecond()})


def test_visibility_exception_degrades_safely_with_privacy_safe_log(_shared_managers, monkeypatch, caplog):
    from PIL import ImageEnhance

    v1, _v2, cfg = _shared_managers
    predictor = v1.get_predictor("cotton")
    synthetic.set_logits(predictor.model, synthetic.one_hot_logits(len(predictor.class_names), 0, 9.0))
    models = _make_fake_models(predictor.class_names[0])

    def boom(_rgb, blur_min=35.0):
        raise RuntimeError("secret /private/farmer_name_phone.jpg")

    monkeypatch.setattr(settings, "enable_leaf_visibility_check", True)
    monkeypatch.setattr(quality, "assess_leaf_visibility", boom)
    caplog.set_level("WARNING", logger="ai_service.analysis")

    # 1. Normal sharp image continues safely without HTTP 500 / exception, with visibility marked NOT_MEASURED
    sharp_img = _draw_textured_ellipse(_canvas(color=(150, 150, 150), seed=70, texture=14), (50, 50, 270, 270), (48, 145, 52))
    resp = analyse(predictor, "1.0.0", models, cfg, None, sharp_img, "cotton")
    seen = {i.name: i for i in resp.image_analysis.quality_indicators}
    assert seen["blur"].limit_status == "IN_USE"
    assert seen["exposure"].limit_status == "IN_USE"
    assert seen["leaf_visibility"].status == "NOT_MEASURED"
    assert seen["occlusion"].status == "NOT_MEASURED"
    assert "INSUFFICIENT_LEAF_VISIBILITY" not in resp.decision_reasons
    assert len(resp.trace) == 9

    # Privacy-safe logging: error type logged, sensitive message/path never logged
    assert "leaf_visibility_check_failed" in caplog.text
    assert "error_type=RuntimeError" in caplog.text
    assert "secret" not in caplog.text
    assert "farmer_name_phone" not in caplog.text
    assert "/private/" not in caplog.text

    # 2. Required base quality checks are NOT weakened when the optional visibility check fails
    dark_img = ImageEnhance.Brightness(sharp_img).enhance(0.15)
    dark_resp = analyse(predictor, "1.0.0", models, cfg, None, dark_img, "cotton")
    assert dark_resp.image_analysis.quality_status == "RECAPTURE_REQUIRED"
    assert "TOO_DARK" in dark_resp.decision_reasons
    assert dark_resp.final_status != "ACCEPTED"


def test_visibility_analyzer_runs_once_per_request_when_enabled(_shared_managers, monkeypatch):
    v1, _v2, cfg = _shared_managers
    predictor = v1.get_predictor("cotton")
    synthetic.set_logits(predictor.model, synthetic.one_hot_logits(len(predictor.class_names), 0, 9.0))
    models = _make_fake_models(predictor.class_names[0])

    real_fn = leaf_region.assess_leaf_visibility
    calls = []

    def counting(rgb, *args, **kwargs):
        calls.append(1)
        return real_fn(rgb, *args, **kwargs)

    monkeypatch.setattr(settings, "enable_leaf_visibility_check", True)
    monkeypatch.setattr(quality, "assess_leaf_visibility", counting)

    img = _draw_textured_ellipse(_canvas(color=(150, 150, 150), seed=71, texture=14), (50, 50, 270, 270), (48, 145, 52))
    resp = analyse(predictor, "1.0.0", models, cfg, None, img, "cotton")
    assert len(calls) == 1
    assert any(i.name == "leaf_visibility" and i.status == "OK" for i in resp.image_analysis.quality_indicators)


def test_visibility_analyzer_never_called_when_flag_off(_shared_managers, monkeypatch):
    v1, _v2, cfg = _shared_managers
    predictor = v1.get_predictor("cotton")
    synthetic.set_logits(predictor.model, synthetic.one_hot_logits(len(predictor.class_names), 0, 9.0))
    models = _make_fake_models(predictor.class_names[0])

    def should_not_run(*_args, **_kwargs):
        raise AssertionError("assess_leaf_visibility must not be called when ENABLE_LEAF_VISIBILITY_CHECK is false")

    monkeypatch.setattr(settings, "enable_leaf_visibility_check", False)
    monkeypatch.setattr(quality, "assess_leaf_visibility", should_not_run)

    img = synthetic.textured_image()
    assert quality.leaf_visibility_reasons(img, "cotton", cfg) == []
    seen = {i.name: i for i in quality.assess(img, "cotton", cfg)}
    assert "leaf_visibility" not in seen
    assert seen["occlusion"].status == "NOT_MEASURED"
    resp = analyse(predictor, "1.0.0", models, cfg, None, img, "cotton")
    assert "INSUFFICIENT_LEAF_VISIBILITY" not in resp.decision_reasons

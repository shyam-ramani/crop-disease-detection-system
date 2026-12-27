"""Poor photos are reported clearly, and no answer claims that the crop in the photo was checked.

Generated images test the software only. They say nothing about how well real poor photos are detected.
"""

import numpy as np
import pytest
import synthetic
from PIL import ImageFilter
from pydantic import ValidationError
from test_api_contract import V1_FIELDS
from test_backend_contract import _live, pytestmark as needs_backend
from test_confidence import _logits_for_confidence, _model_and_config

from app.core.config import Settings
from app.core.label_safety import UNCERTAIN_SYMPTOMS
from app.main import app
from app.schemas.prediction import PredictionResponse

SHARP = synthetic.textured_image()
BLURRED = SHARP.filter(ImageFilter.GaussianBlur(8))
DARK, BRIGHT = synthetic.solid_image((5, 5, 5)), synthetic.solid_image((250, 250, 250))
CROPS = pytest.mark.parametrize("crop", ["cotton", "groundnut"])


def _set(crop, class_name=None, confidence=0.95, version="v1"):
    model, names, temperature = _model_and_config(version, crop)
    index = names.index(class_name) if class_name else 0
    synthetic.set_logits(model, _logits_for_confidence(len(names), index, confidence, temperature))
    return names[index]


def _post(client, image, crop="cotton", prefix=""):
    data = image if isinstance(image, bytes) else synthetic.png(image)
    return client.post(f"{prefix}/predict/{crop}", files={"file": ("x.png", data, "image/png")})


@CROPS
@pytest.mark.parametrize("image, reasons, text", [
    (BLURRED, ["BLURRY"], "The photo is not sharp enough."),
    (DARK, ["BLURRY", "TOO_DARK"], "The photo is not sharp enough and too dark."),
    (BRIGHT, ["BLURRY", "OVEREXPOSED"], "The photo is not sharp enough and too bright."),
], ids=["blurred", "dark", "bright"])
def test_a_confident_label_on_a_poor_photo_is_held_back_with_a_message(v1_client, crop, image, reasons, text):
    name = _set(crop)
    body = _post(v1_client, image, crop).json()
    assert (body["prediction_status"], body["decision_reasons"], body["quality_warnings"]) == ("REVIEW_REQUIRED", reasons, reasons)
    assert body["advisory_message"].startswith(text) and "Take another sharp photo" in body["advisory_message"]
    assert "Do not spray" in body["advisory_message"]
    assert body["do_not_rely_on_prediction"] is body["low_confidence"] is body["requires_expert_review"] is True
    assert body["displayable_class"] is None and body["crop_identity_checked"] is False
    # Reviewers still see what the model said, with its real confidence.
    assert body["predicted_class"] == name and body["confidence"] == pytest.approx(0.95, abs=1e-3)


@CROPS
def test_a_poor_photo_never_becomes_a_healthy_result(v1_client, crop):
    _set(crop, "healthy", 0.99)
    body = _post(v1_client, BLURRED, crop).json()
    assert body["displayable_class"] is None and body["do_not_rely_on_prediction"] is True
    assert "healthy" not in body["advisory_message"].lower()


def test_poor_and_uncertain_keeps_its_status_but_explains_the_photo(v1_client):
    _set("cotton", confidence=0.40)
    body = _post(v1_client, BLURRED).json()
    assert body["prediction_status"] == "LOW_CONFIDENCE" and "BLURRY" in body["decision_reasons"]
    assert body["advisory_message"].startswith("The photo is not sharp enough.")
    assert body["do_not_rely_on_prediction"] is True


def test_poor_photo_does_not_hide_the_rosette_warning(v1_client):
    _set("groundnut", "rosette_virus")
    body = _post(v1_client, BLURRED, "groundnut").json()
    assert body["advisory_message"] == f"{UNCERTAIN_SYMPTOMS} The photo is not sharp enough."
    assert body["diagnosis_status"] == "EXPERT_VERIFICATION_REQUIRED"
    _set("groundnut", "rosette_virus")  # the shared text was not changed for the next photo
    assert _post(v1_client, SHARP, "groundnut").json()["advisory_message"] == UNCERTAIN_SYMPTOMS


@CROPS
def test_a_good_photo_is_answered_as_before(v1_client, crop):
    name = _set(crop)
    body = _post(v1_client, SHARP, crop).json()
    assert (body["prediction_status"], body["displayable_class"], body["advisory_message"]) == ("ACCEPTED", name, None)
    assert body["low_confidence"] is body["do_not_rely_on_prediction"] is body["requires_expert_review"] is False
    assert body["crop_identity_checked"] is False


def test_known_limit_only_the_centre_is_checked(v1_client):
    """The model sees the whole photo, the quality check only the middle square. Records the limit, not a wish."""
    wide = SHARP.resize((800, 400))
    blurred = wide.filter(ImageFilter.GaussianBlur(12))
    centre = (200, 0, 600, 400)
    sharp_centre, sharp_edges = blurred.copy(), wide.copy()
    sharp_centre.paste(wide.crop(centre), centre)
    sharp_edges.paste(blurred.crop(centre), centre)
    assert _post(v1_client, sharp_centre).json()["quality_warnings"] == []
    assert _post(v1_client, sharp_edges).json()["quality_warnings"] == ["BLURRY"]


@CROPS
@pytest.mark.parametrize("prefix", ["", "/v2"], ids=["v1", "v2"])
@pytest.mark.parametrize("confidence, status", [(0.95, "ACCEPTED"), (0.40, "LOW_CONFIDENCE")])
def test_no_prediction_claims_a_crop_check(v2_client, monkeypatch, crop, prefix, confidence, status):
    rm = app.state.reliability_manager
    names = rm.gate_cfg["class_names"]
    monkeypatch.setattr(rm, "_gate_probs", lambda *_a: _one_hot(len(names), names.index(f"{crop}_leaf")))
    _set(crop, confidence=confidence, version="v2" if prefix else "v1")
    body = _post(v2_client, SHARP, crop, prefix).json()
    assert body["prediction_status"] == status
    assert body["crop_identity_checked"] is False
    assert body["do_not_rely_on_prediction"] is (status != "ACCEPTED")


def _one_hot(size, index):
    return np.eye(size)[index]


def test_v2_rejections_and_failures_are_not_a_crop_check_either(v2_client, monkeypatch):
    quality = _post(v2_client, BLURRED, prefix="/v2").json()
    wrong_crop = _post(v2_client, SHARP, "groundnut", "/v2").json()  # the crop check fixture answers "cotton leaf"

    def _boom(*_args):
        raise RuntimeError("x")

    monkeypatch.setattr(app.state.reliability_manager, "_gate_probs", _boom)
    failed = _post(v2_client, SHARP, prefix="/v2").json()
    assert [b["gate_status"] for b in (quality, wrong_crop, failed)] == [
        "REJECTED_QUALITY", "REJECTED_UNSUPPORTED_CROP", "INTERNAL_ERROR"]
    for body in (quality, wrong_crop, failed):
        assert body["crop_identity_checked"] is False and body["do_not_rely_on_prediction"] is True
        assert body["displayable_class"] is None and body["disease_prediction"] is None


def test_errors_keep_their_own_format_and_name_nothing(v1_client):
    """Refused files and failures are no predictions, so they carry neither a label nor the new fields."""
    for response in (_post(v1_client, b"not an image"), _post(v1_client, synthetic.encode(SHARP, "GIF"))):
        assert response.status_code in (400, 415)
        assert set(response.json()) == {"success", "error", "error_code"}


def test_the_schema_does_not_allow_a_positive_crop_check(v1_client):
    body = _post(v1_client, SHARP).json()
    assert PredictionResponse(**body).crop_identity_checked is False
    with pytest.raises(ValidationError):
        PredictionResponse(**{**body, "crop_identity_checked": True})
    published = app.openapi()["components"]["schemas"]
    for name in ("PredictionResponse", "ReliabilityV2Response"):
        assert published[name]["properties"]["crop_identity_checked"]["const"] is False
        assert "do_not_rely_on_prediction" in published[name]["properties"]


# Every field of the V1 answer before this change, with its JSON type.
EARLIER_V1_TYPES = {
    "prediction_status": str, "decision_reasons": list, "confidence_margin": float, "displayable_class": (str, type(None)),
    "prediction_id": str, "success": bool, "crop": str, "predicted_class": str, "confidence": float, "low_confidence": bool,
    "confidence_note": str, "top_3": list, "model_name": str, "inference_time_ms": float, "raw_confidence": float,
    "model_version": str, "quality_warnings": list, "requires_expert_review": bool, "diagnosis_status": (str, type(None)),
    "advisory_message": (str, type(None)),
}


@CROPS
@pytest.mark.parametrize("image", [SHARP, BLURRED], ids=["sharp", "blurred"])
def test_only_two_fields_were_added(v1_client, crop, image):
    body = _post(v1_client, image, crop).json()
    assert V1_FIELDS <= set(EARLIER_V1_TYPES)
    assert set(body) == set(EARLIER_V1_TYPES) | {"crop_identity_checked", "do_not_rely_on_prediction"}
    for field, kind in EARLIER_V1_TYPES.items():
        assert isinstance(body[field], kind), field


def test_defaults_limits_and_classes_are_unchanged(monkeypatch):
    monkeypatch.delenv("ENABLE_V2_RELIABILITY_PIPELINE", raising=False)
    assert Settings().enable_v2_reliability_pipeline is False
    models = synthetic.read_json(Settings().model_registry_path)["models"]
    assert {c: (m["low_confidence_threshold"], m["temperature"], m["model_version"]) for c, m in models.items()} == {
        "cotton": (0.7, 1.0989, "1.0.0"), "groundnut": (0.7, 1.4766, "1.0.0")}
    assert models["cotton"]["class_names"] == [
        "alternaria_leaf_spot", "bacterial_blight", "curl_virus", "fusarium_wilt", "healthy", "herbicide_growth_damage",
        "leaf_hopper_jassids", "leaf_reddening", "leaf_variegation", "verticillium_wilt"]
    assert models["groundnut"]["class_names"] == [
        "alternaria_leaf_spot", "early_leaf_spot", "healthy", "late_leaf_spot", "leaf_spot_combined",
        "nutrition_deficiency", "rosette_virus", "rust"]


@needs_backend
def test_the_real_backend_client_withholds_severity_for_a_poor_photo(v1_client, tmp_path):
    """The backend reads only low_confidence. Before, a confident label on a poor photo passed as a normal result."""
    _set("cotton")
    paths = {}
    for name, image in (("sharp", SHARP), ("poor", BLURRED)):
        paths[name] = str(tmp_path / f"{name}.png")
        image.save(paths[name])
    sharp, poor = _live([{"image": paths["sharp"]}, {"image": paths["poor"]}], None)
    assert sharp["ok"] is poor["ok"] is True and poor["confidence"] == sharp["confidence"]
    assert (sharp["severityBasis"], poor["severityBasis"]) == ("INSUFFICIENT_FIELD_EVIDENCE", "AI_LOW_CONFIDENCE")

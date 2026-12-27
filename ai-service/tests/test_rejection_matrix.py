"""What each pipeline does with photos it should not name a disease for, using the trained models.

Only generated images and the three committed photos are used. Real photos of soil, people, animals and
equipment are not in this checkout, so those cases stay BLOCKED: a drawing is not evidence for a photo.
"""

import io

import numpy as np
import pytest
import synthetic
from PIL import Image, ImageDraw

_RNG = np.random.default_rng(7)


def _array(data):
    return Image.fromarray(np.clip(data, 0, 255).astype(np.uint8))


def _drawing(background, shapes):
    image = Image.new("RGB", (320, 320), background)
    draw = ImageDraw.Draw(image)
    for kind, box, colour in shapes:
        getattr(draw, kind)(box, fill=colour)
    return _array(np.asarray(image, dtype=np.int64) + _RNG.integers(-12, 12, (320, 320, 3)))


GENERATED = {
    "colour_noise": _array(_RNG.integers(0, 256, (256, 256, 3))),
    "brown_noise": _array(np.full((256, 256, 3), (120, 85, 55)) + _RNG.integers(-45, 45, (256, 256, 1))),
    "checkerboard": _array(np.repeat((np.indices((256, 256)).sum(axis=0) // 16 % 2 * 200 + 25)[..., None], 3, axis=2)),
    "grey_ramp": synthetic.non_plant_image(),
    "house": _drawing((150, 190, 230), [("rectangle", (80, 140, 240, 300), (180, 90, 70)),
                                        ("polygon", ((60, 140), (160, 60), (260, 140)), (90, 40, 40)),
                                        ("rectangle", (140, 220, 180, 300), (60, 40, 30))]),
    "vehicle": _drawing((190, 190, 190), [("rectangle", (50, 130, 270, 220), (200, 40, 40)),
                                          ("ellipse", (70, 200, 130, 260), (20, 20, 20)),
                                          ("ellipse", (190, 200, 250, 260), (20, 20, 20))]),
}


def _post(client, crop, image, version="v2"):
    prefix = "/v2" if version == "v2" else ""
    data = image if isinstance(image, bytes) else synthetic.png(image)
    return client.post(f"{prefix}/predict/{crop}", files={"file": ("x.png", data, "image/png")})


@pytest.mark.trained_weights
def test_v2_names_no_disease_for_generated_non_leaves(trained_client):
    for name, image in GENERATED.items():
        for crop in ("cotton", "groundnut"):
            body = _post(trained_client, crop, image).json()
            assert body["gate_status"].startswith("REJECTED_"), (name, crop, body["gate_status"])
            assert body["disease_prediction"] is None and body["displayable_class"] is None
            assert body["prediction_status"] == "UNKNOWN" and body["low_confidence"] is None


@pytest.mark.trained_weights
def test_v2_names_no_disease_for_another_crop_or_the_wrong_endpoint(trained_client, leaf_bytes):
    for photo, crop in (("other_crop", "cotton"), ("other_crop", "groundnut"), ("cotton", "groundnut"), ("groundnut", "cotton")):
        body = _post(trained_client, crop, leaf_bytes[photo]).json()
        assert body["gate_status"].startswith("REJECTED_") and body["displayable_class"] is None, (photo, crop)


@pytest.mark.trained_weights
def test_a_leaf_that_passes_the_crop_check_can_still_be_rejected_as_unfamiliar(trained_client, leaf_bytes):
    """Red and blue swapped: still clearly a cotton leaf to the crop check, but unlike the training photos."""
    with Image.open(io.BytesIO(leaf_bytes["cotton"])) as leaf:
        swapped = Image.fromarray(np.asarray(leaf.convert("RGB"))[..., ::-1])
    body = _post(trained_client, "cotton", swapped).json()
    assert (body["gate_status"], body["detected_crop"]) == ("REJECTED_OOD", "cotton_leaf")
    assert body["gate_margin"] >= 0.30 and body["disease_prediction"] is None
    assert body["ood_metrics"]["combined_score"] > body["ood_metrics"]["threshold"]
    # V1 has no such check and reports a disease for the same photo.
    assert _post(trained_client, "cotton", swapped, "v1").json()["prediction_status"] == "ACCEPTED"


@pytest.mark.trained_weights
@pytest.mark.parametrize("size", [(33, 33), (32, 640), (640, 32)])
def test_unusual_sizes_never_give_an_unwarned_label(trained_client, leaf_bytes, size):
    with Image.open(io.BytesIO(leaf_bytes["cotton"])) as leaf:
        image = leaf.convert("RGB").resize(size)
    assert _post(trained_client, "cotton", image).json()["gate_status"].startswith("REJECTED_")
    v1 = _post(trained_client, "cotton", image, "v1").json()
    assert v1["displayable_class"] is None and v1["requires_expert_review"] is True


@pytest.mark.trained_weights
def test_known_limit_v1_can_be_sure_about_something_that_is_not_a_leaf(trained_client):
    """V1 has no crop check. This records the limit, so nobody mistakes high confidence for one."""
    body = _post(trained_client, "cotton", GENERATED["colour_noise"], "v1").json()
    assert body["prediction_status"] == "ACCEPTED" and body["confidence"] > 0.9

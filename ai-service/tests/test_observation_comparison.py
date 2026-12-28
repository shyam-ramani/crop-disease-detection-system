"""Comparing two photos of one plant. All changes here are made by software. No plant was photographed on two days."""

import json

import numpy as np
import pytest
import synthetic
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from app.core.config import settings
from app.schemas.observation import ObservationComparisonResponse
from app.services.image_analysis import progression

URL = "/v1/observation-comparisons"


@pytest.fixture
def client(v1_client, monkeypatch):
    monkeypatch.setattr(settings, "enable_advanced_analysis", True)
    return v1_client


def leaf(seed=0, brown=0, size=(400, 300)):
    """A green leaf-like picture with veins that differ for each seed, and a number of brown patches."""
    rng = np.random.default_rng(seed)
    im = Image.new("RGB", size, (150, 140, 135))
    d = ImageDraw.Draw(im)
    w, h = size
    d.ellipse((w * 0.05, h * 0.05, w * 0.95, h * 0.95), fill=(60, 140, 45))
    for _ in range(45):
        x, y = rng.uniform(0.15, 0.85, 2)
        dx, dy, tone = *rng.uniform(-0.2, 0.2, 2), int(rng.integers(-35, 50))
        d.line((x * w, y * h, (x + dx) * w, (y + dy) * h), fill=(60 + tone, 140 + tone, 45 + tone // 2), width=int(rng.integers(3, 14)))
    for x, y in rng.uniform(0.25, 0.75, (brown, 2)):
        d.ellipse((x * w - 14, y * h - 14, x * w + 14, y * h + 14), fill=(120, 75, 40))
    return Image.fromarray(np.clip(np.asarray(im, int) + rng.integers(-14, 14, (h, w, 3)), 0, 255).astype(np.uint8))


def seen(day=1, **change):
    return {"observation_id": f"obs-{day}", "plant_id": "plant-1", "farm_id": "farm-1", "crop": "cotton",
            "observed_at": f"2026-10-{day:02d}T06:00:00Z", "model_version": "v1@1.0.0", **change}


def send(client, now, before=None, now_seen=None, before_seen=None):
    files = {"current": ("a.png", synthetic.png(now), "image/png")}
    data = {"current_observation": json.dumps(now_seen or seen(8))}
    if before is not None:
        files["previous"] = ("b.png", synthetic.png(before), "image/png")
        data["previous_observation"] = json.dumps(before_seen or seen(1))
    return client.post(URL, files=files, data=data)


def ask(*args, **kwargs):
    response = send(*args, **kwargs)
    assert response.status_code == 200, response.text
    return response.json()


def assert_unreliable(body, reason):
    assert body["comparison_status"] == "COMPARISON_UNRELIABLE" and body["change_status"] is None and reason in body["reasons"], body


def test_the_first_observation_has_nothing_to_compare_with(client):
    body = ask(client, leaf())
    assert body["comparison_status"] == "NO_PREVIOUS_OBSERVATION" and body["change_status"] is None and body["previous_observation_id"] is None


def test_the_same_photo_shows_no_change(client):
    body = ask(client, leaf(), leaf())
    assert (body["comparison_status"], body["change_status"]) == ("COMPARISON_RELIABLE", "NO_SIGNIFICANT_VISIBLE_CHANGE")
    assert body["similarity"] > 0.99 and body["confirmed_by_expert"] is body["approved_for_farmer_display"] is False


@pytest.mark.parametrize("change", [
    lambda im: im.rotate(12, Image.Resampling.BILINEAR, fillcolor=(150, 140, 135)), lambda im: im.rotate(-25, Image.Resampling.BILINEAR, fillcolor=(150, 140, 135)),
    lambda im: im.rotate(90, expand=True), lambda im: im.resize((800, 600)), lambda im: im.crop((40, 30, 360, 270)),
    lambda im: ImageEnhance.Brightness(im).enhance(0.75), lambda im: ImageEnhance.Brightness(im).enhance(1.2),
], ids=["angle", "angle other way", "quarter turn", "other camera size", "closer", "darker", "brighter"])
def test_another_view_or_light_is_not_called_a_change(client, change):
    body = ask(client, change(leaf()), leaf())
    assert body["change_status"] in ("NO_SIGNIFICANT_VISIBLE_CHANGE", None), body
    assert body["comparison_status"] == "COMPARISON_RELIABLE", body


def test_more_and_fewer_brown_patches_are_a_possible_change(client):
    worse, better = ask(client, leaf(brown=8), leaf()), ask(client, leaf(), leaf(brown=8))
    assert worse["change_status"] == "POSSIBLE_PROGRESSION" and better["change_status"] == "POSSIBLE_IMPROVEMENT"
    assert worse["discoloured_share_now"] > worse["discoloured_share_before"]
    assert "NO_CONCLUSION_ABOUT_RECOVERY_OR_TREATMENT" in worse["limitations"] and worse["limit_status"] == "NOT_APPROVED"


@pytest.mark.parametrize("other", [leaf(seed=5), synthetic.non_plant_image(), synthetic.textured_image()], ids=["leaf", "grey", "texture"])
def test_a_picture_that_does_not_match_is_not_compared_even_with_the_same_plant_id(client, other):
    assert_unreliable(ask(client, leaf(), other), "PHOTOS_DO_NOT_MATCH")


@pytest.mark.parametrize("change, reason", [
    ({"plant_id": "plant-2"}, "DIFFERENT_PLANT"), ({"farm_id": "farm-2"}, "DIFFERENT_PLANT"), ({"crop": "groundnut"}, "DIFFERENT_CROP"),
    ({"observed_at": "2026-10-09T06:00:00Z"}, "WRONG_ORDER_OF_TIME"), ({"image_quality": "RECAPTURE_REQUIRED"}, "POOR_PREVIOUS_PHOTO")])
def test_records_that_do_not_fit_are_not_compared(client, change, reason):
    assert_unreliable(ask(client, leaf(), leaf(), before_seen={**seen(1), **change}), reason)


def test_poor_photos_are_not_compared(client):
    blurred = leaf().filter(ImageFilter.GaussianBlur(9))
    assert_unreliable(ask(client, blurred, leaf()), "POOR_CURRENT_PHOTO")
    assert_unreliable(ask(client, leaf(), blurred), "POOR_PREVIOUS_PHOTO")


def test_another_model_version_is_only_noted(client):
    body = ask(client, leaf(), leaf(), before_seen=seen(1, model_version="v0"))
    assert body["comparison_status"] == "COMPARISON_RELIABLE" and body["reasons"] == ["MODEL_VERSION_CHANGED"]


def test_a_picture_without_leaf_colours_is_not_compared(client):
    grey = synthetic.non_plant_image()
    assert_unreliable(ask(client, grey, grey), "TOO_LITTLE_LEAF_VISIBLE")


@pytest.mark.parametrize("record", ["", "[]", "{}", json.dumps(seen(8, latitude=23.02)), json.dumps(seen(8, observed_at="2026-10-08")),
                                    json.dumps(seen(8, plant_id="Ramesh +91 98765"))])
def test_a_bad_record_is_refused_and_not_repeated(client, record):
    response = client.post(URL, files={"current": ("a.png", synthetic.png(leaf()), "image/png")}, data={"current_observation": record or " "})
    assert (response.status_code, response.json()["error_code"]) == (422, "INVALID_REQUEST")
    assert "Ramesh" not in response.text and "23.02" not in response.text and "latitude" not in response.text


def test_half_of_an_earlier_observation_is_refused(client):
    files = {"current": ("a.png", synthetic.png(leaf()), "image/png")}
    data = {"current_observation": json.dumps(seen(8)), "previous_observation": json.dumps(seen(1))}
    assert client.post(URL, files=files, data=data).status_code == 422


def test_a_broken_earlier_photo_is_an_error_and_not_no_change(client):
    files = {"current": ("a.png", synthetic.png(leaf()), "image/png"), "previous": ("b.png", b"broken", "image/png")}
    data = {"current_observation": json.dumps(seen(8)), "previous_observation": json.dumps(seen(1))}
    assert client.post(URL, files=files, data=data).json()["error_code"] == "INVALID_IMAGE"


def test_photos_are_not_changed_and_extreme_shapes_do_not_crash():
    a, b = leaf(), leaf(size=(640, 40))
    before = a.tobytes(), b.tobytes()
    progression.line_up(a, b)
    progression.line_up(synthetic.solid_image((0, 0, 0)), synthetic.solid_image((0, 0, 0)))
    assert (a.tobytes(), b.tobytes()) == before


def test_the_answer_has_no_word_for_a_confirmed_recovery():
    text = json.dumps(ObservationComparisonResponse.model_json_schema())
    assert "POSSIBLE_IMPROVEMENT" in text and "RECOVERED" not in text and "CONFIRMED_" not in text

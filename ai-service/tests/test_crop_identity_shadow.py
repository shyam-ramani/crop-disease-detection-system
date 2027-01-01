"""Crop identity shadow: it may look at a photo, but it can never change, stop or noticeably delay V1's answer."""

import io
import logging
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
import synthetic
from fastapi.testclient import TestClient
from PIL import Image, ImageFilter
from pydantic import ValidationError

from app.core.config import Settings, settings
from app.core.metrics import metrics
from app.main import app
from app.schemas.crop_identity import CropIdentityRecord
from app.services import crop_identity_shadow as shadow_module
from app.services.crop_identity_shadow import CropIdentityCheck, CropIdentityShadow, V1Result, evaluate, small_copy

LEAF = synthetic.png(synthetic.textured_image())
BLURRED = synthetic.png(synthetic.textured_image().filter(ImageFilter.GaussianBlur(4)))
V1 = V1Result("0" * 32, "ACCEPTED", "healthy", 0.9)
# Outputs of the check's last layer, in the order cotton, groundnut, other crop, non-plant.
LOGITS = {"COTTON": [10, 0, 0, 0], "GROUNDNUT": [0, 10, 0, 0], "OTHER_CROP": [0, 0, 10, 0], "NON_LEAF": [0, 0, 0, 10], "UNCERTAIN": [5, 5, 0, 0]}
MATCH = {
    ("cotton", "COTTON"): "MATCH", ("groundnut", "GROUNDNUT"): "MATCH", ("cotton", "GROUNDNUT"): "MISMATCH",
    ("groundnut", "COTTON"): "MISMATCH", ("cotton", "OTHER_CROP"): "UNSUPPORTED_CROP", ("groundnut", "OTHER_CROP"): "UNSUPPORTED_CROP",
}


class FakeCheck:
    model_version, preprocessing_version = "fake", "fake"

    def __init__(self, look=None):
        self.answer = look or (lambda _photo, _crop: found())

    def look(self, photo, selected_crop):
        return self.answer(photo, selected_crop)


def found(status="COTTON", **change):
    return {"shadow_status": status, "shadow_model_answer": status, "shadow_confidence": 0.9, "shadow_margin": 0.8, **change}


def raises(error):
    def _raise(*_args, **_kwargs):
        raise error
    return _raise


@pytest.fixture
def check(shadow_check):
    synthetic.set_logits(shadow_check._model._manager.gate_model, LOGITS["COTTON"])
    return shadow_check


@pytest.fixture
def switch(v1_client):
    """switch(check) turns the shadow on, switch(None) turns it off."""
    def _switch(check):
        if getattr(app.state, "crop_identity_shadow", None) is not None:
            app.state.crop_identity_shadow.close()
        app.state.crop_identity_shadow = CropIdentityShadow(check) if check else None
        return app.state.crop_identity_shadow
    return _switch


def post(client, crop="cotton", data=LEAF, name="leaf.png"):
    return client.post(f"/predict/{crop}", files={"file": (name, data, "image/png")})


def answer(response):
    """V1's complete answer without the random id and the measured time."""
    body = response.json()
    if response.status_code == 200:
        assert len(body.pop("prediction_id")) == 32 and body.pop("inference_time_ms") >= 0
    headers = {k: v for k, v in response.headers.items() if k not in ("x-request-id", "content-length")}
    return response.status_code, body, headers


def wait_for(condition, seconds=10):
    end = time.monotonic() + seconds
    while not condition():
        assert time.monotonic() < end, "the shadow did not finish"
        time.sleep(0.005)


def threads():
    return [t for t in threading.enumerate() if t.name == "crop-identity-shadow" and t.is_alive()]


# 1. Switched off

@pytest.mark.parametrize("value, on", [(None, False), ("", False), ("false", False), ("1", False), ("yes", False), ("true", True), (" TRUE ", True)])
def test_only_the_word_true_switches_it_on(monkeypatch, value, on):
    monkeypatch.delenv("ENABLE_CROP_IDENTITY_SHADOW", raising=False)
    if value is not None:
        monkeypatch.setenv("ENABLE_CROP_IDENTITY_SHADOW", value)
    assert Settings().enable_crop_identity_shadow is on


def test_switched_off_nothing_is_loaded_copied_or_counted(synthetic_settings, monkeypatch):
    monkeypatch.setattr(settings, "enable_crop_identity_shadow", False)
    for name in ("CropIdentityCheck", "CropIdentityShadow", "small_copy"):
        monkeypatch.setattr(shadow_module, name, raises(AssertionError("must not run")))
    before = len(threads())
    with TestClient(app) as client:
        assert not hasattr(app.state, "crop_identity_shadow") and len(threads()) == before
        assert post(client).json()["prediction_status"] == "ACCEPTED"
        assert "shadow" not in client.get("/metrics").text


# 2. Switched on

def test_switched_on_one_record_holds_both_results(synthetic_settings, monkeypatch, caplog):
    monkeypatch.setattr(settings, "enable_crop_identity_shadow", True)
    before = len(threads())
    with caplog.at_level(logging.INFO), TestClient(app) as client:
        shadow = app.state.crop_identity_shadow
        body = post(client).json()
        wait_for(shadow.records)
        [record] = shadow.records()
        text = client.get("/metrics").text
    assert record.v1_prediction_reference == body["prediction_id"]
    assert (record.v1_prediction_status, record.v1_predicted_class, record.v1_confidence) == (
        body["prediction_status"], body["predicted_class"], body["confidence"])
    assert (record.selected_crop, record.shadow_status, record.shadow_predicted_crop, record.crop_match) == ("cotton", "COTTON", "cotton", "MATCH")
    assert record.shadow_confidence > 0.9 and record.shadow_model_version == "e5b2_weighted_calibrated_v2"
    assert record.preprocessing_version.startswith("resize256_crop224_") and record.evaluation_timestamp.utcoffset().total_seconds() == 0
    assert record.authoritative is False and record.error is None
    assert 'ai_crop_identity_shadow_total{crop_match="MATCH",selected_crop="cotton",shadow_status="COTTON"} 1' in text
    assert "crop_identity_shadow_on research_only=true authoritative=false" in caplog.text
    assert app.state.crop_identity_shadow is None and shadow.records() == [] and len(threads()) == before


# 3. to 5., 7. and 8. V1's answer is the same whatever the shadow says

@pytest.mark.parametrize("crop", ["cotton", "groundnut"])
@pytest.mark.parametrize("says", list(LOGITS))
def test_v1_answers_the_same_whatever_the_shadow_says(v1_client, switch, check, crop, says):
    switch(None)
    without = answer(post(v1_client, crop))
    synthetic.set_logits(check._model._manager.gate_model, LOGITS[says])
    shadow = switch(check)
    assert answer(post(v1_client, crop)) == without
    wait_for(shadow.records)
    [record] = shadow.records()
    assert record.shadow_status == record.shadow_model_answer == says
    assert record.crop_match == MATCH.get((crop, says), "NOT_DETERMINED")
    assert record.shadow_predicted_crop == {"COTTON": "cotton", "GROUNDNUT": "groundnut"}.get(says)
    assert without[1]["prediction_status"] == "ACCEPTED" and without[1]["crop_identity_checked"] is False


def test_v1_answers_the_same_for_a_poor_photo_and_the_shadow_makes_no_statement_about_the_crop(v1_client, switch, check):
    switch(None)
    without = answer(post(v1_client, data=BLURRED))
    shadow = switch(check)
    assert answer(post(v1_client, data=BLURRED)) == without
    wait_for(shadow.records)
    [record] = shadow.records()
    assert (record.shadow_status, record.crop_match, record.shadow_predicted_crop) == ("POOR_IMAGE", "NOT_DETERMINED", None)
    assert record.quality_warnings == ("BLURRY",) and record.shadow_model_answer == "COTTON"


def test_a_low_v1_result_stays_low_when_the_shadow_agrees(v1_client, switch, check):
    predictor = app.state.model_manager.get_predictor("cotton")
    synthetic.set_logits(predictor.model, [0.0] * len(predictor.class_names))
    shadow = switch(check)
    body = post(v1_client).json()
    wait_for(shadow.records)
    assert shadow.records()[0].crop_match == "MATCH"
    assert body["prediction_status"] != "ACCEPTED" and body["displayable_class"] is None and body["do_not_rely_on_prediction"] is True


# 6. The shadow fails

@pytest.mark.parametrize("look, error", [
    (raises(RuntimeError("private text")), "RuntimeError"), (raises(MemoryError()), "MemoryError"), (lambda *_: None, "TypeError")])
def test_v1_answers_the_same_when_the_check_fails(v1_client, switch, look, error, caplog):
    switch(None)
    without = answer(post(v1_client))
    shadow = switch(FakeCheck(look))
    assert answer(post(v1_client)) == without
    wait_for(shadow.records)
    [record] = shadow.records()
    assert (record.shadow_status, record.error, record.crop_match) == ("ERROR", error, "NOT_DETERMINED")
    assert record.shadow_confidence is None and "private text" not in record.model_dump_json()
    assert "crop_identity_shadow_failed step=check" in caplog.text and "v1_affected=false" in caplog.text
    assert threads(), "one failure must not end the shadow"


@pytest.mark.parametrize("where", ["copy", "submit", "metrics", "record", "whole object"])
def test_v1_answers_the_same_when_any_other_part_fails(v1_client, switch, monkeypatch, where):
    switch(None)
    without = answer(post(v1_client))
    shadow = switch(FakeCheck())
    if where == "copy":
        monkeypatch.setattr(shadow_module, "small_copy", raises(OSError("broken")))
    elif where == "submit":
        monkeypatch.setattr(shadow, "submit", raises(RuntimeError("broken")))
    elif where == "metrics":
        monkeypatch.setattr(shadow_module, "metrics", None)
    elif where == "record":
        monkeypatch.setattr(shadow_module, "CropIdentityRecord", raises(ValueError("broken")))
    else:
        app.state.crop_identity_shadow = object()
    assert answer(post(v1_client)) == without == answer(post(v1_client))
    if where == "copy":
        wait_for(lambda: len(shadow.records()) == 2)
        assert {r.error for r in shadow.records()} == {"NO_COPY_OF_THE_PHOTO"}
    app.state.crop_identity_shadow = shadow


def test_a_slow_copy_cannot_hold_v1_up(v1_client, switch, monkeypatch):
    release = threading.Event()
    monkeypatch.setattr(shadow_module, "small_copy", lambda _image: release.wait(20))
    monkeypatch.setattr(shadow_module, "COPY_SECONDS", 0.05)
    shadow = switch(FakeCheck())
    try:
        start = time.monotonic()
        assert post(v1_client).status_code == 200 and time.monotonic() - start < 5
        wait_for(shadow.records)
        assert shadow.records()[0].error == "NO_COPY_OF_THE_PHOTO"
    finally:
        release.set()


def test_v1_does_not_wait_for_a_hanging_check_and_the_memory_stays_bounded(v1_client, switch):
    switch(None)
    without = answer(post(v1_client))
    release, started = threading.Event(), threading.Event()
    shadow = switch(FakeCheck(lambda *_: started.set() or release.wait(20) or found()))
    try:
        start = time.monotonic()
        assert answer(post(v1_client)) == without and shadow.records() == []
        assert time.monotonic() - start < 8, "V1 waited for the shadow"
        assert started.wait(5)
        extra = 3
        for _ in range(shadow_module.WAITING_PHOTOS + extra):
            assert answer(post(v1_client)) == without
        assert shadow.records() == [] and shadow._waiting.qsize() == shadow_module.WAITING_PHOTOS
        assert metrics.value("ai_crop_identity_shadow_dropped_total") == extra
        start = time.monotonic()
        shadow.close(wait_s=0.05)
        assert time.monotonic() - start < 2 and shadow._waiting.qsize() <= 1
    finally:
        release.set()
    wait_for(lambda: not shadow._thread.is_alive())
    assert shadow.records() == [], "a late result must not be kept after the stop"


@pytest.mark.parametrize("damage", ["missing", "changed", "other preprocessing", "no quality limits"])
def test_v1_runs_when_the_shadow_cannot_be_loaded(synthetic_settings, monkeypatch, v2_bundle, damage, caplog):
    folder = f"{v2_bundle}/configs"
    gate = synthetic.read_json(f"{folder}/crop_gate_e5b2_calibrated_v2_config.json")
    weights = f"{v2_bundle}/" + gate["checkpoint_relpath"].replace("\\", "/")
    if damage == "missing":
        os.remove(weights)
    elif damage == "changed":
        with open(weights, "ab") as f:
            f.write(b"x")
    elif damage == "other preprocessing":
        gate["preprocessing"]["resize_short_side"] = 300
        synthetic.write_json(f"{folder}/crop_gate_e5b2_calibrated_v2_config.json", gate)
    else:
        synthetic.write_json(f"{folder}/quality_gate_e5b1_config.json", {})
    monkeypatch.setattr(settings, "enable_crop_identity_shadow", True)
    if damage == "no quality limits":  # V1's own warnings use the same file, so only the shadow gets the damaged one
        monkeypatch.setattr(shadow_module, "load_quality_config", raises(OSError("missing")))
    before = len(threads())
    with TestClient(app) as client:
        assert app.state.crop_identity_shadow is None and len(threads()) == before
        assert post(client).status_code == 200 and client.get("/ready").json()["ready"] is True
    assert "crop_identity_shadow_failed step=start" in caplog.text


# 7. Crops that nobody supports

def test_an_unsupported_choice_is_not_judged(check, v1_client, switch):
    ran = []
    record = evaluate(FakeCheck(lambda *_: ran.append(1)), synthetic.textured_image(), "tomato", V1)
    assert (record.selected_crop, record.shadow_status, record.crop_match, record.shadow_confidence) == ("tomato", "NOT_SUPPORTED", "NOT_DETERMINED", None)
    assert ran == []
    shadow = switch(check)
    response = post(v1_client, "tomato")
    assert response.status_code == 404 and response.json()["error_code"] == "UNSUPPORTED_CROP"
    time.sleep(0.05)
    assert shadow.records() == []


def test_the_shadow_has_no_name_for_other_crops():
    record = evaluate(FakeCheck(lambda *_: found("OTHER_CROP")), synthetic.textured_image(), "cotton")
    assert (record.shadow_predicted_crop, record.crop_match) == (None, "UNSUPPORTED_CROP")
    assert evaluate(FakeCheck(lambda *_: found("TOMATO")), synthetic.textured_image(), "cotton").shadow_status == "ERROR"
    assert "tomato" not in str(CropIdentityRecord.model_json_schema()).lower()


# 9. Requests without a usable photo

@pytest.mark.parametrize("data, status", [(b"not a photo", 400), (b"", 400), (LEAF[:200], 400), (b"GIF89a" + b"0" * 50, 400)])
def test_an_invalid_photo_gets_the_same_error_and_never_reaches_the_shadow(v1_client, switch, check, data, status):
    switch(None)
    without = answer(post(v1_client, data=data))
    shadow = switch(check)
    assert answer(post(v1_client, data=data)) == without and without[0] == status
    assert v1_client.post("/predict/cotton").status_code == 422
    time.sleep(0.05)
    assert shadow.records() == []


@pytest.mark.parametrize("photo", [None, "no photo", "closed"])
def test_the_shadow_itself_reports_an_unusable_photo_as_an_error(check, photo):
    if photo == "closed":
        photo = synthetic.textured_image()
        photo.close()
    record = evaluate(check, photo, "cotton", V1)
    assert record.shadow_status == "ERROR" and record.error and record.crop_match == "NOT_DETERMINED"


def test_when_v1_fails_its_error_is_the_same_and_the_shadow_stays_silent(v1_client, switch, check, monkeypatch):
    monkeypatch.setattr(app.state.model_manager.get_predictor("cotton"), "predict", raises(RuntimeError("x")))
    switch(None)
    without = answer(post(v1_client))
    shadow = switch(check)
    assert answer(post(v1_client)) == without and without[0] == 500 and without[1]["error_code"] == "INFERENCE_FAILED"
    time.sleep(0.05)
    assert shadow.records() == []


# 10. No crop chosen

@pytest.mark.parametrize("nothing", [None, ""])
def test_without_a_chosen_crop_there_is_an_identity_but_no_comparison(check, nothing, v1_client):
    record = evaluate(check, synthetic.textured_image(), nothing)
    assert (record.selected_crop, record.shadow_status, record.shadow_predicted_crop, record.crop_match) == (None, "COTTON", "cotton", "NOT_DETERMINED")
    assert record.v1_prediction_reference is None
    assert v1_client.post("/predict/", files={"file": ("a.png", LEAF)}).status_code in (404, 405)


# 11. The check gives a wrong kind of answer

@pytest.mark.parametrize("wrong", [
    {"shadow_status": "MAYBE"}, {"shadow_confidence": 1.7}, {"shadow_confidence": float("nan")}, {"shadow_confidence": "0.9"},
    {"shadow_margin": -0.1}, {"prediction_status": "ACCEPTED"}, {"authoritative": True}, {"crop_match": "MATCH"}])
def test_a_wrong_answer_of_the_check_is_an_error(v1_client, switch, wrong):
    switch(None)
    without = answer(post(v1_client))
    shadow = switch(FakeCheck(lambda *_: found(**wrong)))
    assert answer(post(v1_client)) == without
    wait_for(shadow.records)
    assert (shadow.records()[0].shadow_status, shadow.records()[0].authoritative) == ("ERROR", False)


@pytest.mark.parametrize("logits", [[float("nan")] * 4, [float("inf"), 0, 0, 0]])
def test_broken_numbers_of_the_real_check_are_an_error(check, logits):
    synthetic.set_logits(check._model._manager.gate_model, logits)
    assert evaluate(check, synthetic.textured_image(), "cotton").shadow_status == "ERROR"


# The proof that V1's result cannot be touched

def test_a_hostile_check_gets_only_copies(v1_client, switch, monkeypatch):
    predictor, seen = app.state.model_manager.get_predictor("cotton"), {}
    real = predictor.predict
    switch(None)
    without = answer(post(v1_client))

    def predict(image, **kwargs):
        seen["photo"], seen["before"] = image, image.tobytes()
        result = real(image, **kwargs)
        seen["after"] = image.tobytes()
        return result

    def look(photo, _crop):
        photo.paste((255, 0, 0), (0, 0, *photo.size))
        seen["copy"] = photo
        return found(predicted_class="hacked", confidence=0.0, prediction_status="ACCEPTED")

    monkeypatch.setattr(predictor, "predict", predict)
    shadow = switch(FakeCheck(look))
    submitted, submit = [], shadow.submit
    monkeypatch.setattr(shadow, "submit", lambda *args: submitted.append(args) or submit(*args))
    assert answer(post(v1_client)) == without
    wait_for(shadow.records)
    assert seen["before"] == seen["after"] and seen["copy"] is not seen["photo"]
    [(photo, crop, v1)] = submitted
    assert photo is seen["copy"] and crop == "cotton"
    assert {type(value) for value in v1} == {str, float}
    with pytest.raises(AttributeError):
        v1.prediction_status = "ACCEPTED"
    with pytest.raises(ValidationError):
        shadow.records()[0].shadow_status = "COTTON"


def test_the_answer_leaves_before_the_shadow_has_looked(v1_client, switch):
    may_look = threading.Event()
    shadow = switch(FakeCheck(lambda *_: may_look.wait(12) and found("GROUNDNUT")))
    start = time.monotonic()
    body = post(v1_client).json()
    assert time.monotonic() - start < 8, "V1 waited for the shadow"
    assert body["prediction_status"] == "ACCEPTED" and shadow.records() == []
    may_look.set()
    wait_for(shadow.records)
    assert shadow.records()[0].crop_match == "MISMATCH"


def test_parallel_requests_keep_their_answers_and_their_records(v1_client, switch, check):
    switch(None)
    without = {crop: answer(post(v1_client, crop)) for crop in ("cotton", "groundnut")}
    shadow = switch(check)
    crops = ["cotton", "groundnut"] * 4
    with ThreadPoolExecutor(4) as pool:
        responses = list(pool.map(lambda crop: post(v1_client, crop), crops))
    assert [answer(r) for r in responses] == [without[crop] for crop in crops]
    wait_for(lambda: len(shadow.records()) + metrics.value("ai_crop_identity_shadow_dropped_total") == len(crops))
    sent = {r.json()["prediction_id"]: crop for r, crop in zip(responses, crops)}
    assert shadow.records() and all(sent[r.v1_prediction_reference] == r.selected_crop for r in shadow.records())


def test_the_public_interface_does_not_change(v1_client, switch, check):
    def interface():
        app.openapi_schema = None
        return app.openapi(), *(v1_client.get(path).json() for path in ("/health", "/ready", "/models"))

    switch(None)
    without = interface()
    switch(check)
    assert interface() == without and "shadow" not in str(without).lower()


@pytest.mark.parametrize("size", [(640, 480), (300, 900), (256, 256), (256, 400), (100, 90), (2000, 150)])
def test_the_small_copy_gives_the_check_exactly_the_same_input(check, size):
    image = synthetic.textured_image(size)
    pixels, manager = image.tobytes(), check._model._manager
    small = small_copy(image)
    assert small is not image and min(small.size) == 256 and image.tobytes() == pixels
    assert manager.gate_tf(small).equal(manager.gate_tf(image))
    for crop in ("cotton", "groundnut"):
        assert shadow_module.quality_warnings(small, crop, check._quality) == shadow_module.quality_warnings(image, crop, check._quality)
    image.close()
    assert small.getpixel((0, 0))


def test_the_check_always_runs_on_the_processor(v2_bundle, monkeypatch):
    asked, real = [], shadow_module.CropSignal
    monkeypatch.setattr(settings, "device", "cuda")
    monkeypatch.setattr(shadow_module, "CropSignal", lambda *args: asked.append(args[2]) or real(*args))
    made = CropIdentityCheck(v2_bundle, settings.reliability_gate_config_relpath)
    assert asked == ["cpu"] and made._model._manager.device == "cpu" and not made._model._manager.disease_models


# Privacy

def test_nothing_private_is_kept_or_logged(v1_client, switch, check, caplog, monkeypatch):
    photo, exif, buffer = synthetic.textured_image((600, 400)), Image.Exif(), io.BytesIO()
    exif[0x013B] = "Ramesh Patel"  # Artist
    exif.get_ifd(0x8825)[1] = "N"  # GPS
    photo.save(buffer, format="JPEG", quality=95, exif=exif)
    shadow = switch(check)
    submitted, submit = [], shadow.submit
    monkeypatch.setattr(shadow, "submit", lambda *args: submitted.append(args) or submit(*args))
    with caplog.at_level(logging.DEBUG, logger="ai_service.crop_identity_shadow"):
        body = post(v1_client, data=buffer.getvalue(), name="Ramesh_Patel_farm.jpg").json()
        wait_for(shadow.records)
        [record] = shadow.records()
        shadow.close()  # waits for the thread, so every line it could write is there
    copy = submitted[0][0]
    assert copy.info == {} and not dict(copy.getexif()) and copy.size == (384, 256)
    assert set(record.model_dump()) == {
        "authoritative", "selected_crop", "shadow_status", "shadow_model_answer", "shadow_confidence", "shadow_margin", "quality_warnings",
        "v1_prediction_reference", "v1_prediction_status", "v1_predicted_class", "v1_confidence", "shadow_model_version",
        "preprocessing_version", "duration_ms", "evaluation_timestamp", "error", "shadow_predicted_crop", "crop_match"}
    lines = [r.getMessage() for r in caplog.records if r.name == "ai_service.crop_identity_shadow"]
    assert lines == [], "a successful check writes nothing about a single photo into the log"
    for text in (record.model_dump_json(), v1_client.get("/metrics").text):
        assert "Ramesh" not in text and "farm" not in text
    assert body["prediction_id"] not in v1_client.get("/metrics").text


def test_only_the_newest_records_are_kept(monkeypatch):
    monkeypatch.setattr(shadow_module, "KEPT_RECORDS", 3)
    shadow = CropIdentityShadow(FakeCheck())
    try:
        for n in range(6):
            shadow.submit(None, "cotton", V1._replace(prediction_id=str(n)))
            wait_for(lambda: shadow.records() and shadow.records()[-1].v1_prediction_reference == str(n))
        assert [r.v1_prediction_reference for r in shadow.records()] == ["3", "4", "5"]
    finally:
        shadow.close()
    shadow.submit(None, "cotton", V1)
    assert shadow.records() == [] and shadow._waiting.qsize() == 0


# The real weights

@pytest.mark.trained_weights
def test_real_weights_on_photos_from_familiar_sources(monkeypatch, leaf_bytes):
    """Three photos from collections the check was trained on. This says nothing about photos from other places."""
    monkeypatch.setattr(settings, "device", "cpu")
    expected = {"cotton": "COTTON", "groundnut": "GROUNDNUT", "other_crop": "OTHER_CROP"}
    answers = {}
    for on in (False, True):
        monkeypatch.setattr(settings, "enable_crop_identity_shadow", on)
        with TestClient(app) as client:
            answers[on] = [answer(post(client, crop, leaf_bytes[name], "a.jpg")) for name in expected for crop in ("cotton", "groundnut")]
            if on:
                shadow = app.state.crop_identity_shadow
                wait_for(lambda: len(shadow.records()) == 6)
                records = shadow.records()
    assert answers[True] == answers[False]
    assert [r.shadow_status for r in records] == [status for status in expected.values() for _ in range(2)]
    assert [r.crop_match for r in records] == ["MATCH", "MISMATCH", "MISMATCH", "MATCH", "UNSUPPORTED_CROP", "UNSUPPORTED_CROP"]

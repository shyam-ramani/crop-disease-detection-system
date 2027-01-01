"""The advanced analysis: does it hold back in every doubtful case, and does it leave everything else alone?

Untrained models with chosen answers show that the logic is safe. They do not show that a dog or a building is recognised.
"""

import base64
import io
import json
import shutil
import time
from datetime import datetime, timezone
from types import SimpleNamespace

import numpy as np
import pytest
import synthetic
import synthetic_telemetry
import torch
from contract import export_analysis_contract
from fastapi.testclient import TestClient
from PIL import Image, ImageEnhance, ImageFilter
from pydantic import ValidationError

from app.api import analysis_routes
from app.core.config import Settings, settings
from app.main import app
from app.schemas.image_analysis import ImageAnalysisResponse, Region, ResearchCase
from app.services.image_analysis import enhancement, localization, orchestrator, quality, verification
from app.services.image_analysis.models import AnalysisModels
from app.services.knowledge import KnowledgeBase

URL = "/v1/image-analyses"
COTTON = synthetic.read_json(Settings().model_registry_path)["models"]["cotton"]["class_names"]
LABEL = COTTON[0]


class FakeCrop:
    version = "fake-crop"

    def __init__(self, found="cotton_leaf"):
        self.found = found

    def look(self, _rgb):
        return {"predicted_class": self.found, "confidence": 0.9, "margin": 0.8}


class FakeSecond:
    version = "fake-second"

    def __init__(self, name=LABEL, confidence=0.95):
        self.answer = {"class": name, "confidence": confidence}

    def predict(self, _rgb):
        return dict(self.answer)


def extra(crop="cotton_leaf", second=None):
    return SimpleNamespace(crop_signal=FakeCrop(crop), second={"cotton": second or FakeSecond(), "groundnut": FakeSecond("alternaria_leaf_spot")})


@pytest.fixture
def client(v1_client, monkeypatch):
    monkeypatch.setattr(settings, "enable_advanced_analysis", True)
    for predictor in app.state.model_manager.predictors.values():  # sure and familiar unless a test changes it
        synthetic.set_logits(predictor.model, synthetic.one_hot_logits(len(predictor.class_names), 0, 9.0))
    app.state.analysis_models = extra()
    return v1_client


def ask(client, image=None, crop="cotton", name="leaf.png", **data):
    raw = image if isinstance(image, bytes) else synthetic.png(image or synthetic.textured_image())
    return client.post(URL, files={"file": (name, raw, "image/png")}, data={"crop": crop, **data})


def good(response):
    assert response.status_code == 200, response.text
    return response.json()


def assert_held_back(body, *reasons):
    assert body["final_status"] == body["prediction_status"] != "ACCEPTED"
    assert body["displayable_class"] is None and body["requires_expert_review"] and body["do_not_rely_on_prediction"]
    assert set(reasons) <= set(body["decision_reasons"]), body["decision_reasons"]
    assert "Do not spray" in body["advisory_message"]


# --- off by default, and nothing else changes ----------------------------------------------------------------------------------------

def test_it_is_off_by_default_and_then_looks_like_an_unknown_address(v1_client, monkeypatch):
    monkeypatch.delenv("ENABLE_ADVANCED_ANALYSIS", raising=False)
    assert Settings().enable_advanced_analysis is False
    monkeypatch.setattr(settings, "enable_advanced_analysis", False)
    unknown = v1_client.post("/v1/does-not-exist")
    for response in (ask(v1_client), v1_client.post(URL), v1_client.post("/v1/observation-comparisons")):
        assert (response.status_code, response.json()) == (unknown.status_code, unknown.json()) or response.json()["error_code"] == "NOT_FOUND"
        assert response.status_code == 404


def test_it_is_not_in_the_agreed_contract():
    assert not [p for p in app.openapi()["paths"] if "image-analyses" in p or "observation" in p]


def test_v1_gives_the_same_answer_before_and_after(client):
    photo = {"file": ("leaf.png", synthetic.png(synthetic.textured_image()), "image/png")}
    keep = lambda r: {k: v for k, v in r.json().items() if k not in ("prediction_id", "inference_time_ms")}  # noqa: E731
    weights = {k: v.clone() for k, v in app.state.model_manager.get_predictor("cotton").model.state_dict().items()}
    before = keep(client.post("/predict/cotton", files=photo))
    good(ask(client, include_pictures="true"))
    assert keep(client.post("/predict/cotton", files=photo)) == before
    model = app.state.model_manager.get_predictor("cotton").model
    assert all(torch.equal(v, weights[k]) for k, v in model.state_dict().items()) and all(p.grad is None for p in model.parameters())


# --- the answer ----------------------------------------------------------------------------------------------------------------------

def test_an_accepted_result_still_confirms_nothing(client):
    body = good(ask(client))
    assert body["final_status"] == "ACCEPTED" and body["displayable_class"] == LABEL and body["decision_reasons"] == []
    assert body["diagnosis_confirmed"] is body["approved_for_farmer_display"] is body["crop_identity_checked"] is False
    assert body["crop_identification"]["confirmed"] is body["second_opinion"]["can_confirm"] is False
    assert "RESEARCH_ONLY_NOT_VALIDATED_IN_THE_FIELD" in body["limitations"] and body["research_case"] is None and body["pictures"] is None
    assert [t["step"] for t in body["trace"]] == [
        "image_quality", "disease_classification", "crop_identification", "image_enhancement", "unknown_detection",
        "disease_localization", "environmental_context", "second_opinion", "verification"]


def test_no_words_about_treatment(client):
    text = json.dumps([good(ask(client)), good(ask(client, synthetic.solid_image((10, 10, 10))))]).lower()
    assert not [w for w in ("pesticide", "fungicide", "insecticide", "dose", "apply ", " ml ", "treat") if w in text]


@pytest.mark.parametrize("found, reason, image_type, category", [
    ("non_plant", "NOT_RECOGNISED_AS_PLANT", "NON_PLANT_OBJECT", "NON_PLANT_IMAGE"),  # how a dog, person, vehicle or building should end
    ("other_crop_leaf", "NOT_RECOGNISED_AS_CHOSEN_CROP", "OTHER_CROP", "UNSUPPORTED_CROP"),
    ("groundnut_leaf", "NOT_RECOGNISED_AS_CHOSEN_CROP", "UNKNOWN", "OTHER_CROP"),
])
def test_a_photo_that_is_not_the_chosen_crop_gets_no_disease(client, found, reason, image_type, category):
    app.state.analysis_models = extra(found)
    body = good(ask(client))
    assert_held_back(body, reason)
    assert body["final_status"] == "UNKNOWN" and body["image_analysis"]["image_type"] == image_type
    assert body["disease_analysis"]["unknown"]["category"] == body["research_case"]["category"] == category
    assert "not cotton" not in body["advisory_message"].lower()  # the check is often wrong, so never claim this


def test_an_undecided_crop_check_holds_back(client):
    app.state.analysis_models = extra("uncertain")
    body = good(ask(client))
    assert_held_back(body, "CROP_UNCERTAIN")
    assert body["final_status"] == "REVIEW_REQUIRED" and body["disease_analysis"]["unknown"]["category"] == "UNCERTAIN_RESULT"


def test_an_unfamiliar_photo_of_the_crop_is_unknown_even_if_v1_is_sure(client):
    predictor = app.state.model_manager.get_predictor("cotton")
    synthetic.set_logits(predictor.model, [value - 6 for value in synthetic.one_hot_logits(len(COTTON), 0, 9.0)])  # same confidence
    body = good(ask(client))
    assert client.post("/predict/cotton", files={"file": ("a.png", synthetic.png(synthetic.textured_image()), "image/png")}).json()[
        "prediction_status"] == "ACCEPTED"
    assert_held_back(body, "UNFAMILIAR_PHOTO")
    assert body["disease_analysis"]["unknown"]["category"] == "UNKNOWN_DISEASE" and body["research_case"]["is_a_new_disease"] is False


@pytest.mark.parametrize("second, reason, status", [
    (FakeSecond(COTTON[1]), "SECOND_MODEL_DISAGREES", "DISAGREES"), (FakeSecond(LABEL, 0.69), "SECOND_MODEL_UNSURE", "SECOND_MODEL_UNSURE")])
def test_a_second_model_can_hold_back(client, second, reason, status):
    app.state.analysis_models = extra(second=second)
    body = good(ask(client))
    assert_held_back(body, reason)
    assert body["second_opinion"]["status"] == status and body["final_status"] == "REVIEW_REQUIRED"


def test_no_step_can_rescue_an_uncertain_result(client):
    synthetic.set_logits(app.state.model_manager.get_predictor("cotton").model, [8.0, 7.9] + [0.0] * (len(COTTON) - 2))
    body = good(ask(client))  # crop, familiarity and second model all agree with V1
    assert_held_back(body, "LOW_CONFIDENCE", "TWO_CLASSES_CLOSE")
    several = body["disease_analysis"]["multi_disease"]
    assert several["more_than_one_possible"] and several["confirmed_diseases"] == [] and several["status"] == "NOT_SUPPORTED_BY_MODEL"
    assert {c["evidence"] for c in body["disease_analysis"]["candidates"]} == {"SHARE_OF_ONE_CHOICE"}


def test_rules_never_make_a_result_stronger():
    for v1 in ("LOW_CONFIDENCE", "AMBIGUOUS", "REVIEW_REQUIRED", "UNKNOWN"):
        for steps in ([], ["SECOND_MODEL_DISAGREES"], ["UNFAMILIAR_PHOTO"], ["CHECK_MISSING"]):
            final = verification.verify(v1, ["LOW_CONFIDENCE"], "text", None, steps)
            assert final["final_status"] != "ACCEPTED" and final["displayable_class"] is None and final["requires_expert_review"]
    for reason in ("CHECK_MISSING", "ENHANCED_COPY_DIFFERS", "NOT_RECOGNISED_AS_PLANT"):
        assert verification.verify("ACCEPTED", [], None, "rust", [reason])["final_status"] != "ACCEPTED"


def test_the_disputed_rosette_label_stays_held_back(client):
    predictor = app.state.model_manager.get_predictor("groundnut")
    index = predictor.class_names.index("rosette_virus")
    synthetic.set_logits(predictor.model, synthetic.one_hot_logits(len(predictor.class_names), index, 9.0))
    app.state.analysis_models = extra("groundnut_leaf")
    app.state.analysis_models.second["groundnut"] = FakeSecond("rosette_virus")
    body = good(ask(client, crop="groundnut"))
    assert_held_back(body, "UNVERIFIED_LABEL")
    assert "not a confirmed diagnosis" in body["advisory_message"]


def test_a_healthy_leaf_gets_no_heat_map_and_its_own_category(client):
    index = COTTON.index("healthy")
    synthetic.set_logits(app.state.model_manager.get_predictor("cotton").model, synthetic.one_hot_logits(len(COTTON), index, 9.0))
    app.state.analysis_models = extra(second=FakeSecond("healthy"))
    body = good(ask(client, include_pictures="true"))
    assert body["disease_analysis"]["localization"] == [] and body["pictures"]["heat_map"] is None
    assert body["disease_analysis"]["unknown"]["category"] == "HEALTHY_PLANT"


# --- photo quality and the corrected copy --------------------------------------------------------------------------------------------

@pytest.mark.parametrize("change, reason", [
    (lambda im: im.filter(ImageFilter.GaussianBlur(8)), "BLURRY"),
    (lambda im: ImageEnhance.Brightness(im).enhance(0.15), "TOO_DARK"),
    (lambda im: im.point(lambda v: 235 + v // 13), "OVEREXPOSED")])
def test_a_poor_photo_must_be_taken_again(client, change, reason):
    body = good(ask(client, change(synthetic.textured_image())))
    assert_held_back(body, reason)
    assert body["image_analysis"]["quality_status"] == "RECAPTURE_REQUIRED"
    assert body["disease_analysis"]["unknown"]["category"] == "POOR_QUALITY_IMAGE"


def test_the_corrected_copy_cannot_rescue_a_dark_photo_and_the_original_stays(client):
    dark = ImageEnhance.Brightness(synthetic.textured_image()).enhance(0.2)
    before = dark.tobytes()
    copy, steps = enhancement.enhance(dark, noisy=False)
    assert dark.tobytes() == before and steps == ["LIGHT_AND_CONTRAST_CORRECTED"]
    assert np.asarray(copy.convert("L")).mean() > 2 * np.asarray(dark.convert("L")).mean()
    body = good(ask(client, dark, include_pictures="true"))
    assert_held_back(body, "TOO_DARK")
    assert body["image_analysis"]["enhancement_applied"] and body["image_analysis"]["enhanced_result"] == "SAME_RESULT" and body["pictures"]["enhanced"]


def test_a_different_answer_for_the_copy_holds_back(client, monkeypatch):
    predictor = app.state.model_manager.get_predictor("cotton")
    real, answers = predictor.predict, []

    def predict(image, **kwargs):
        answers.append(real(image, **kwargs))
        return answers[-1] if len(answers) == 1 else {**answers[-1], "predicted_class": COTTON[1]}

    monkeypatch.setattr(predictor, "predict", predict)
    flat = Image.blend(synthetic.textured_image(), synthetic.solid_image((90, 120, 90)), 0.5)
    body = good(ask(client, flat))
    assert body["image_analysis"]["quality_status"] == "ACCEPTABLE" and body["image_analysis"]["enhanced_result"] == "DIFFERENT_RESULT"
    assert_held_back(body, "ENHANCED_COPY_DIFFERS")


def test_enhancing_changes_light_but_not_colour():
    flat = Image.blend(synthetic.textured_image(), synthetic.solid_image((90, 120, 90)), 0.5)
    copy, _ = enhancement.enhance(flat, noisy=False)
    for before, after in zip(flat.convert("YCbCr").split()[1:], copy.convert("YCbCr").split()[1:]):
        assert abs(np.asarray(before, float).mean() - np.asarray(after, float).mean()) < 3


def test_quality_values_are_separate_and_say_what_is_not_measured(_shared_managers):
    cfg = _shared_managers[2]
    seen = {i.name: i for i in quality.assess(synthetic.textured_image(), "cotton", cfg)}
    assert {"blur", "exposure", "contrast", "noise", "resolution", "leaf_coloured_share"} <= set(seen)
    assert {n for n, i in seen.items() if i.limit_status == "IN_USE"} == {"blur", "exposure"}
    assert {n for n, i in seen.items() if i.status == "NOT_MEASURED"} == {"occlusion", "distance", "leaf_orientation"}
    grey = {i.name: i for i in quality.assess(synthetic.non_plant_image(), "cotton", cfg)}
    assert grey["leaf_coloured_share"].status == "NOTE" and not quality.needs_recapture(list(seen.values()))
    tiny = {i.name: i for i in quality.assess(synthetic.textured_image((40, 40)), "cotton", cfg)}
    assert tiny["resolution"].status == "NOTE"


# --- heat map ------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("size", [(256, 256), (400, 120), (90, 500)])
def test_the_heat_map_fits_the_photo_and_is_repeatable(client, size):
    photo = synthetic.textured_image(size)
    before, predictor = photo.tobytes(), app.state.model_manager.get_predictor("cotton")
    with torch.no_grad():
        predictor.model.classifier[-1].weight[0, :50] = 1.0
    maps = [localization.Look(predictor, photo).heat_map(LABEL) for _ in range(2)]
    assert np.array_equal(*maps) and maps[0].shape == (7, 7) and 0 <= maps[0].min() and maps[0].max() == 1
    assert photo.tobytes() == before
    picture = Image.open(io.BytesIO(base64.b64decode(localization.picture(localization.overlay(photo, maps[0])))))
    assert max(picture.size) <= localization.PICTURE_SIDE and abs(picture.width / picture.height - size[0] / size[1]) < 0.05
    assert not picture.getexif() and picture.format == "JPEG"


def test_regions_are_connected_fields():
    heat = np.zeros((7, 7))
    heat[1, 1:3], heat[5, 5], heat[3, 3] = 0.8, 1.0, 0.4
    found = localization.regions(heat)
    assert [(r.left, r.top, r.right, r.bottom) for r in found] == [(0.7143, 0.7143, 0.8571, 0.8571), (0.1429, 0.1429, 0.4286, 0.2857)]
    assert localization.regions(np.zeros((7, 7))) == [] and localization.overlap(np.zeros((7, 7)), heat) == 0
    with pytest.raises(ValidationError):
        Region(left=0.5, top=0, right=0.5, bottom=1)


def test_a_heat_map_without_evidence_is_not_invented(client):
    body = good(ask(client, include_pictures="true"))  # the untrained model has zero weights, so nothing speaks for the class
    assert body["disease_analysis"]["localization"] == [] and body["pictures"]["heat_map"] is None


# --- missing or broken steps ---------------------------------------------------------------------------------------------------------

def test_a_missing_model_holds_back_instead_of_guessing(client):
    app.state.analysis_models = SimpleNamespace(crop_signal=None, second={})
    body = good(ask(client))
    assert_held_back(body, "CHECK_MISSING")
    assert body["crop_identification"]["status"] == "NOT_CHECKED" and body["second_opinion"]["status"] == "NOT_AVAILABLE"
    assert {t["step"] for t in body["trace"] if t["status"] == "NOT_AVAILABLE"} == {"crop_identification", "second_opinion"}


@pytest.mark.parametrize("part", ["crop", "second", "heat", "quality_copy"])
def test_a_crashing_step_holds_back_and_leaks_nothing(client, monkeypatch, part):
    def crash(*_a, **_k):
        raise RuntimeError("secret path C:/private")

    image = synthetic.textured_image()
    if part == "crop":
        app.state.analysis_models.crop_signal.look = crash
    elif part == "second":
        app.state.analysis_models.second["cotton"].predict = crash
    elif part == "heat":
        monkeypatch.setattr(localization, "Look", crash)
    else:
        monkeypatch.setattr(enhancement, "enhance", crash)
        image = ImageEnhance.Brightness(image).enhance(0.2)
    response = ask(client, image)
    assert_held_back(good(response), "CHECK_MISSING")
    assert "secret" not in response.text and "FAILED" in {t["status"] for t in response.json()["trace"]}


def test_v1_missing_or_broken_is_an_error_and_never_a_result(client, monkeypatch):
    predictor = app.state.model_manager.get_predictor("cotton")
    monkeypatch.setattr(predictor, "predict", lambda *_a, **_k: 1 / 0)
    assert (ask(client).status_code, ask(client).json()["error_code"]) == (500, "INFERENCE_FAILED")
    app.state.analysis_models = None
    assert ask(client).json()["error_code"] == "MODEL_UNAVAILABLE"
    app.state.analysis_models, app.state.quality_config = extra(), None
    assert ask(client).json()["error_code"] == "MODEL_UNAVAILABLE"


def test_a_slow_step_ends_in_a_timeout_and_the_work_stops(client, monkeypatch):
    ran = []
    monkeypatch.setattr(settings, "inference_timeout_seconds", 0.3)
    app.state.analysis_models.crop_signal.look = lambda _rgb: time.sleep(0.6) or {"predicted_class": "cotton_leaf", "confidence": 1.0}
    app.state.analysis_models.second["cotton"].predict = lambda _rgb: ran.append(1)
    response = ask(client)
    assert (response.status_code, response.json()["error_code"]) == (504, "INFERENCE_TIMEOUT")
    with analysis_routes._lock:  # wait until the abandoned work has ended
        assert not ran


# --- input ---------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("raw, status, code", [
    (b"", 400, "EMPTY_FILE"), (b"not a photo", 400, "INVALID_IMAGE"), (synthetic.png(synthetic.textured_image())[:200], 400, "INVALID_IMAGE"),
    (synthetic.encode(synthetic.textured_image(), "GIF"), 415, "UNSUPPORTED_FORMAT")])
def test_bad_files_are_refused(client, raw, status, code):
    response = client.post(URL, files={"file": ("leaf.png", raw, "image/png")}, data={"crop": "cotton"})
    assert (response.status_code, response.json()["error_code"]) == (status, code)


def test_too_large_wrong_crop_and_missing_fields(client, monkeypatch):
    assert ask(client, crop="tomato").json()["error_code"] == "UNSUPPORTED_CROP"
    assert client.post(URL, data={"crop": "cotton"}).status_code == 422
    monkeypatch.setattr(settings, "max_upload_bytes", 1000)
    assert (ask(client).status_code, ask(client).json()["error_code"]) == (413, "FILE_TOO_LARGE")


def _weather(kind="valid", **change):
    return json.dumps(synthetic_telemetry.message(kind, datetime.now(timezone.utc), location={"state": "Gujarat"}, **change), default=str)


def test_the_environment_is_shown_but_never_changes_the_result(client):
    app.state.knowledge_base = KnowledgeBase(settings.knowledge_base_dir)
    without = good(ask(client))
    assert without["environmental_context"]["status"] == "NOT_PROVIDED"
    for kind in ("valid", "stale"):
        body = good(ask(client, environmental_message=_weather(kind)))
        context = body["environmental_context"]
        assert context["status"] == "AVAILABLE" and context["source"] == "SIMULATED" and context["used_for_diagnosis"] is False
        assert context["weather_provider"] == context["rainfall"] == "NOT_AVAILABLE"
        assert (body["final_status"], body["decision_reasons"]) == (without["final_status"], without["decision_reasons"])
        states = {r["status"] for r in context["assessment"]["sensor_quality"]}
        assert ("STALE" in states) == (kind == "stale")


@pytest.mark.parametrize("text", ["no json", "[]", "{}", '{"latitude": 23.0}', "[" * 200_000])
def test_an_unreadable_environment_does_not_stop_the_analysis(client, text):
    body = good(ask(client, environmental_message=text))
    assert body["environmental_context"]["status"] == "INVALID" and body["final_status"] == "ACCEPTED"


def test_environment_of_another_crop_or_with_a_place_is_refused(client):
    for text in (_weather(crop="groundnut"), json.dumps({**json.loads(_weather()), "latitude": 23.0})):
        response = ask(client, environmental_message=text)
        assert good(response)["environmental_context"] == {
            "status": "INVALID", "source": None, "assessment": None, "weather_provider": "NOT_AVAILABLE", "rainfall": "NOT_AVAILABLE",
            "used_for_diagnosis": False}


# --- records and logs ----------------------------------------------------------------------------------------------------------------

def test_a_research_case_is_never_training_data_and_holds_nothing_private(client, caplog):
    app.state.analysis_models = extra("other_crop_leaf")
    caplog.set_level("INFO")
    body = good(ask(client, name="farmer_name_phone.png"))
    case = body["research_case"]
    assert case["may_be_used_for_training"] is False and case["consent_status"] == "NOT_RECORDED" and case["label_history"] == []
    assert case["expert_review_status"] == "NOT_REVIEWED" and "farmer_name" not in json.dumps(body) + caplog.text
    assert body["prediction_id"] in caplog.text
    for wrong in ({"may_be_used_for_training": True}, {"is_a_new_disease": True}, {"label_history": [{"label": "rust"}]}):
        with pytest.raises(ValidationError):
            ResearchCase(**{**case, **wrong})


def test_an_inconsistent_answer_cannot_be_sent(client):
    body = good(ask(client))
    for wrong in ({"displayable_class": None}, {"decision_reasons": ["X"]}, {"final_status": "UNKNOWN"}, {"diagnosis_confirmed": True},
                  {"approved_for_farmer_display": True}):
        with pytest.raises(ValidationError):
            ImageAnalysisResponse(**{**{k: v for k, v in body.items() if k != "do_not_rely_on_prediction"}, **wrong})


def test_the_steps_are_measured(client):
    good(ask(client))
    assert 'ai_analysis_step_seconds_count{step="second_opinion"} 1' in client.get("/metrics").text


# --- extra models --------------------------------------------------------------------------------------------------------------------

def _second_bundle(folder, registry):
    from torchvision import models
    entries = {}
    for crop, entry in registry.items():
        name = f"{crop}_second.pt"
        digest = synthetic._save_checkpoint(str(folder / name), models.resnet18(weights=None, num_classes=len(entry["class_names"])), entry["class_names"])
        entries[crop] = {"version": f"{crop}@test", "checkpoint": name, "sha256": digest}
    synthetic.write_json(str(folder / "models.json"), {"second_opinion": entries})
    return str(folder / "models.json")


def test_extra_models_are_checked_and_a_changed_file_is_refused(tmp_path, _v2_template, _shared_managers):
    registry = _shared_managers[0].registry
    path = _second_bundle(tmp_path, registry)
    gate = Settings().reliability_gate_config_relpath
    models = AnalysisModels(str(tmp_path), _v2_template, gate, "cpu", registry, path)
    assert set(models.second) == {"cotton", "groundnut"} and models.crop_signal.look(synthetic.textured_image())["predicted_class"] == "cotton_leaf"
    assert not models.crop_signal._manager.disease_models, "V2's disease models must not be loaded"
    assert models.second["cotton"].predict(synthetic.textured_image())["class"] in COTTON
    with open(tmp_path / "cotton_second.pt", "ab") as f:
        f.write(b"x")
    shutil.rmtree(tmp_path / "gone", ignore_errors=True)
    damaged = AnalysisModels(str(tmp_path), str(tmp_path / "gone"), gate, "cpu", registry, path)
    assert set(damaged.second) == {"groundnut"} and damaged.crop_signal is None


def test_the_service_loads_the_extra_models_only_if_switched_on(synthetic_settings, monkeypatch):
    for on in (False, True):
        monkeypatch.setattr(settings, "enable_advanced_analysis", on)
        with TestClient(app) as client:
            assert hasattr(app.state, "analysis_models") is on
            assert client.get("/ready").json()["v2_enabled"] is False
        if on:
            assert app.state.analysis_models.crop_signal is not None


@pytest.mark.trained_weights
def test_real_models_hold_back_another_crop(monkeypatch, leaf_bytes):
    monkeypatch.setattr(settings, "device", "cpu")
    monkeypatch.setattr(settings, "enable_advanced_analysis", True)
    with TestClient(app) as client:
        if len(app.state.analysis_models.second) < 2:
            pytest.skip("the second models are not on this computer")
        other = good(ask(client, leaf_bytes["other_crop"]))
        assert_held_back(other, "NOT_RECOGNISED_AS_CHOSEN_CROP")
        body = good(ask(client, leaf_bytes["cotton"], include_pictures="true"))
        plain = client.post("/predict/cotton", files={"file": ("a.jpg", leaf_bytes["cotton"], "image/jpeg")}).json()
        assert body["disease_analysis"]["predicted_class"] == plain["predicted_class"]
        assert body["disease_analysis"]["localization"][0]["regions"] and body["pictures"]["heat_map"]
        assert body["second_opinion"]["status"] != "NOT_AVAILABLE"


def test_the_order_of_the_steps_is_fixed_and_no_step_runs_twice(client):
    names = [t["step"] for t in good(ask(client))["trace"]]
    assert len(names) == len(set(names)) == 9 and orchestrator.PIPELINE_VERSION == good(ask(client))["model_versions"]["pipeline"]


# --- the written contract ------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["analysis-openapi.json", "analysis-examples.json"])
def test_the_written_contract_is_the_real_one(name):
    written = synthetic.read_json(f"{export_analysis_contract.FOLDER}/{name}")
    assert written == json.loads(json.dumps(export_analysis_contract.contract()[name])), "Run tests/contract/export_analysis_contract.py"


def test_the_examples_fit_the_schema_and_only_one_is_accepted():
    found = synthetic.read_json(f"{export_analysis_contract.FOLDER}/analysis-examples.json")["examples"]
    analyses = [e["response"] for e in found if e["path"] == URL]
    for body in analyses:
        ImageAnalysisResponse(**{k: v for k, v in body.items() if k != "do_not_rely_on_prediction"})
    assert sum(b["final_status"] == "ACCEPTED" for b in analyses) == 1 and len(found) == 11

"""Settings, repeatability, continuing, failures and limits of training. All pictures are SYNTHETIC."""

import os

import pytest
import torch
from PIL import Image

from ml.experiments.e1.transforms import get_e1_eval_transform
from ml.inference import predictor
from ml.pipeline import preprocessing, splits, training
from ml.pipeline.common import PipelineError
from ml.pipeline.tests import support as S
from ml.pipeline.tests.test_datasets import _Stop
from ml.training.dataset import get_eval_transform

CFG = training.config({"architecture": "resnet18", **S.QUICK})


@pytest.fixture
def photos(ready):
    """A few pictures of each class are enough here."""
    splits.freeze(ready.storage, "synthetic-test", "1")
    split = splits.load(ready.storage, "synthetic-test", "1", "split-1")
    first = [r for c in S.CLASSES for p, n in (("train", 3), ("val", 1), ("test", 1)) for r in [r for r in split._rows if (r["class_name"], r["split"]) == (c, p)][:n]]
    split._rows = first
    return split


def go(photos, out, cfg=CFG, **more):
    out.mkdir(parents=True, exist_ok=True)
    return training.train(cfg, S.SMALL, more.pop("learning", photos.learning()), photos.roots, S.CLASSES, "cotton", out, **more)


@pytest.mark.parametrize("bad", [{"architecture": "vgg16"}, {"batch_size": 0}, {"batch_size": True}, {"stage2_lr": "0.1"}, {"seed": -1}, {"epochs": 5}, {"loss": "mse"},
                                 {"stage1_epochs": 0, "stage2_epochs": 0}, {"loss": "focal", "label_smoothing": 0.1}, {"init_weights": "download"}, {"optimizer": "sgd"}])
def test_wrong_settings_are_refused(bad):
    with _Stop("invalid_config"):
        training.config(bad)


def test_defaults_are_the_known_recipe():
    c = training.config()
    assert (c["architecture"], c["stage1_epochs"], c["stage2_epochs"], c["stage1_lr"], c["stage2_lr"], c["patience"], c["seed"]) == ("efficientnet_b0", 4, 12, 1e-3, 2e-4, 4, 42)


def test_photo_preparation_equals_v1_v2_and_the_service():
    photo = S.picture(3, 1, size=(420, 300))
    v1, v2 = preprocessing.transform(preprocessing.SQUASH), preprocessing.transform(preprocessing.CENTER_CROP)
    assert torch.equal(v1(photo), get_eval_transform()(photo)) and torch.equal(v2(photo), get_e1_eval_transform()(photo))
    assert not torch.equal(v1(photo), v2(photo)) and torch.equal(v2(photo), v2(photo))
    assert preprocessing.service_value(preprocessing.SQUASH) is None and preprocessing.service_value(preprocessing.CENTER_CROP)["crop_strategy"] == "CenterCrop"
    assert predictor.IMAGENET_MEAN == preprocessing.IMAGENET_MEAN
    with _Stop("not_servable"):
        preprocessing.service_value({"method": "squash", "size": 256})
    for bad in ({"method": "stretch"}, {"method": "squash"}, {"method": "center_crop", "resize_short_side": 100, "crop_size": 224}, {"method": "squash", "size": 9000}):
        with _Stop("invalid_config"):
            preprocessing.config(bad)


def test_augmentation_is_for_training_only(photos, tmp_path, monkeypatch):
    used = []
    original = preprocessing.transform
    monkeypatch.setattr(preprocessing, "transform", lambda cfg, augmentation="none": used.append(augmentation) or original(cfg, augmentation))
    go(photos, tmp_path / "a")
    assert used == ["flip_rotate", "none"] and preprocessing.describe(S.SMALL, "flip_rotate")["val_test_augmentation"] == []


def test_same_settings_give_the_same_model(photos, tmp_path):
    a, b = go(photos, tmp_path / "a"), go(photos, tmp_path / "b")
    c = go(photos, tmp_path / "c", {**CFG, "seed": 7})
    assert a["weights_sha256"] == b["weights_sha256"] != c["weights_sha256"]
    for field in ("started_at", "ended_at", "seconds", "best_epoch", "class_weights", "checkpoint_sha256", "environment", "starting_weights", "stop_reason"):
        assert a[field] not in (None, "")
    assert a["environment"]["torch"] == torch.__version__ and a["epochs"] == 3 and a["photos"]["train"] > a["photos"]["val"]
    saved = torch.load(tmp_path / "a" / "best.pt", weights_only=True)
    assert saved["class_names"] == S.CLASSES and saved["config"]["training"] == CFG
    assert len((tmp_path / "a" / "history.csv").read_text().splitlines()) == 4 and not (tmp_path / "a" / "last.pt").exists()


@pytest.mark.parametrize("stop_after", [1, 2])
def test_interrupted_training_continues_to_the_same_result(photos, tmp_path, stop_after):
    whole = go(photos, tmp_path / "whole")

    def stop(e):
        if e["epoch"] == stop_after:
            raise KeyboardInterrupt
    with pytest.raises(KeyboardInterrupt):
        go(photos, tmp_path / "cut", on_epoch=stop)
    assert not (tmp_path / "cut" / "best.pt").exists()
    rest = go(photos, tmp_path / "rest", continue_from=tmp_path / "cut" / "last.pt")
    assert rest["continued"] and rest["weights_sha256"] == whole["weights_sha256"] and rest["epochs"] == 3
    with _Stop("cannot_continue"):
        go(photos, tmp_path / "other", {**CFG, "seed": 1}, continue_from=tmp_path / "cut" / "last.pt")


def test_test_photos_are_refused(photos, tmp_path):
    learning, test = photos.learning(), photos.test("x", "test")
    with _Stop("test_photos_in_training"):
        go(photos, tmp_path / "a", learning={**learning, "train": learning["train"] + test[:1]})
    with _Stop("test_photos_in_training"):
        go(photos, tmp_path / "b", learning={**learning, "test": test})
    with _Stop("leakage"):
        go(photos, tmp_path / "c", learning={**learning, "val": [{**learning["train"][0], "split": "val"}]})


def test_unknown_class_and_old_checkpoint(photos, tmp_path):
    learning = photos.learning()
    with _Stop("unknown_class"):
        go(photos, tmp_path / "a", learning={**learning, "val": [{**learning["val"][0], "class_name": "boll_rot"}]})
    go(photos, tmp_path / "b")
    with _Stop("already_exists"):
        go(photos, tmp_path / "b")


def test_early_stopping_focal_loss_and_divergence(photos, tmp_path, monkeypatch):
    results = iter([(1.0, 0.5, 0.5), (1.0, 0.5, 0.5)] + [(1.0, 0.1, 0.1)] * 20)
    real = training.run_epoch
    monkeypatch.setattr(training, "run_epoch", lambda *a, **k: next(results))
    out = go(photos, tmp_path / "a", {**CFG, "stage2_epochs": 9, "patience": 2})
    assert out["stop_reason"] == "early_stopping" and out["epochs"] == 3 and out["best_epoch"] == 1
    monkeypatch.setattr(training, "run_epoch", lambda *a, **k: (float("nan"), 0.0, 0.0))
    with _Stop("training_diverged"):
        go(photos, tmp_path / "b")
    monkeypatch.setattr(training, "run_epoch", real)
    assert go(photos, tmp_path / "c", training.config({**CFG, "loss": "focal", "stage2_epochs": 0}))["epochs"] == 1


def test_starting_weights_are_never_downloaded(tmp_path, monkeypatch):
    monkeypatch.setattr(torch.hub, "get_dir", lambda: str(tmp_path))
    monkeypatch.setattr(torch.hub, "load_state_dict_from_url", lambda *a, **k: pytest.fail("a download was started"))
    with _Stop("weights_missing"):
        training.build_model("resnet18", 3, "imagenet")
    (tmp_path / "checkpoints").mkdir()
    (tmp_path / "checkpoints" / os.path.basename(training.ARCHITECTURES["resnet18"][1].url)).write_bytes(b"other content")
    with _Stop("weights_changed"):
        training.build_model("resnet18", 3, "imagenet")


def test_class_weights():
    assert training.class_weights([0, 0, 0, 0, 1], 2, "none") == [1.0, 1.0]
    few, many = training.class_weights([0, 0, 0, 0, 1], 2, "inverse_sqrt")[::-1]
    assert few == pytest.approx(2 * many, abs=1e-3)


def test_picture_turned_by_the_camera(tmp_path):
    photo = S.picture(1, size=(60, 40))
    exif = Image.Exif()
    exif[274] = 6
    photo.save(tmp_path / "a.jpg", exif=exif)
    assert preprocessing.load_rgb_exif(str(tmp_path / "a.jpg")).size == (40, 60)


def test_missing_graphics_card(monkeypatch):
    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    assert training.pick_device("auto").type == "cpu"
    with pytest.raises(PipelineError):
        training.pick_device("cuda")

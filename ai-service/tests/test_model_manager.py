"""V1 model registry verification, loading, caching and device selection."""

import os

import pytest
import synthetic
import torch

from app.services.model_manager import ModelManager
from app.utils import artifacts


def _load(bundle) -> ModelManager:
    manager = ModelManager("cpu", str(bundle[0]), str(bundle[1]))
    manager.load_all()
    return manager


def _edit(path, **changes):
    data = synthetic.read_json(path)
    data.update(changes)
    synthetic.write_json(path, data)


def test_loads_both_crops_with_metadata(v1_bundle):
    manager = _load(v1_bundle)
    assert manager.available_crops() == ["cotton", "groundnut"]
    assert manager.errors == {}
    cotton, groundnut = manager.list_models_metadata()
    assert (cotton["num_classes"], groundnut["num_classes"]) == (10, 8)
    assert cotton["model_version"] == "1.0.0"
    assert cotton["model_name"] == "cotton_efficientnet_b0"
    assert len(cotton["checkpoint_sha256"]) == 64


def test_models_are_loaded_once(v1_bundle, monkeypatch):
    manager = _load(v1_bundle)
    first = manager.get_predictor("cotton")
    monkeypatch.setattr(manager, "_load_one", lambda _crop: pytest.fail("reloaded a cached model"))
    manager.load_all()
    assert manager.get_predictor("cotton") is first


@pytest.mark.parametrize("suffix", ["best.pt", "config.json"])
def test_missing_artifact_disables_only_that_crop(v1_bundle, suffix):
    os.remove(os.path.join(v1_bundle[0], f"cotton_efficientnet_b0_{suffix}"))
    manager = _load(v1_bundle)
    assert manager.available_crops() == ["groundnut"]
    assert manager.errors == {"cotton": "Model artifact is missing."}
    assert manager.list_models_metadata()[0]["ready"] is False


def test_swapped_checkpoint_is_refused(v1_bundle):
    """A valid but different model must not load under the approved version."""
    path = os.path.join(v1_bundle[0], "cotton_efficientnet_b0_best.pt")
    checkpoint = torch.load(path, weights_only=True)
    checkpoint["model_state_dict"]["classifier.1.bias"] += 1
    torch.save(checkpoint, path)
    manager = _load(v1_bundle)
    assert manager.get_predictor("cotton") is None
    assert manager.errors["cotton"] == "Model artifact failed verification or loading."


def test_config_that_disagrees_with_registry_is_refused(v1_bundle):
    path = os.path.join(v1_bundle[0], "cotton_efficientnet_b0_config.json")
    names = synthetic.read_json(path)["class_names"]
    for change in (
        {"class_names": names[::-1]},
        {"temperature": 3.0},
        {"low_confidence_threshold": 0.1},
        {"preprocessing": {"crop_strategy": "CenterCrop"}},
        {"crop": "groundnut"},
    ):
        original = synthetic.read_json(path)
        _edit(path, **change)
        assert _load(v1_bundle).get_predictor("cotton") is None, change
        synthetic.write_json(path, original)
    assert _load(v1_bundle).get_predictor("cotton") is not None


@pytest.mark.parametrize("content", [None, "{not json", "{}"])
def test_bad_registry_disables_every_model(v1_bundle, content):
    if content is None:
        os.remove(v1_bundle[1])
    else:
        with open(v1_bundle[1], "w", encoding="utf-8") as f:
            f.write(content)
    manager = _load(v1_bundle)
    assert manager.available_crops() == []
    assert set(manager.errors) == {"cotton", "groundnut"}


def test_device_selection(monkeypatch):
    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    assert [artifacts.resolve_device(p) for p in ("auto", "cpu", "cuda", "cuda:1")] == ["cpu"] * 4
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    assert [artifacts.resolve_device(p) for p in ("auto", "CPU", "cuda", "cuda:1")] == ["cuda", "cpu", "cuda", "cuda:1"]
    with pytest.raises(ValueError):
        artifacts.resolve_device("gpu")


def test_windows_separators_resolve_on_every_platform(tmp_path):
    expected = os.path.realpath(tmp_path / "checkpoints" / "model.pt")
    assert artifacts.resolve_contained_path(str(tmp_path), "checkpoints\\model.pt") == expected
    assert artifacts.resolve_contained_path(str(tmp_path), "checkpoints/model.pt") == expected


@pytest.mark.parametrize("path", ["", "..\\x.pt", "../x.pt", "a/../../x.pt", "C:\\x.pt", "/x.pt", "\\\\host\\share\\x", "."])
def test_unsafe_artifact_paths_are_refused(tmp_path, path):
    with pytest.raises(ValueError):
        artifacts.resolve_contained_path(str(tmp_path), path)


def test_experimental_artifacts_are_never_resolved(tmp_path):
    for root, path in ((tmp_path, "experimental/x.pt"), (tmp_path, "Experimental\\x.pt"), (tmp_path / "experimental", "x.pt")):
        with pytest.raises(ValueError):
            artifacts.resolve_contained_path(str(root), path)


@pytest.mark.parametrize("mark", [{"status": "experimental"}, {"production_selectable": False}])
def test_registry_entry_marked_experimental_is_refused(v1_bundle, mark):
    registry = synthetic.read_json(v1_bundle[1])
    registry["models"]["groundnut"].update(mark)
    synthetic.write_json(v1_bundle[1], registry)
    manager = _load(v1_bundle)
    assert manager.available_crops() == ["cotton"]


def test_checkpoint_loading_blocks_pickled_code(tmp_path):
    class Payload:
        def __reduce__(self):
            return (os.mkdir, (str(tmp_path / "executed"),))

    torch.save({"model_state_dict": Payload()}, tmp_path / "evil.pt")
    with pytest.raises(Exception, match="[Ww]eights"):
        artifacts.load_checkpoint(str(tmp_path / "evil.pt"), "cpu")
    assert not (tmp_path / "executed").exists()

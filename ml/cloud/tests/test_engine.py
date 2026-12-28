"""The training engine with a very small network and synthetic pictures, on the processor."""

import pytest
import torch

from ml.cloud import engine, tracking, x3
from ml.cloud.tests.helpers import CLASSES, RECIPE, reader, same, tiny, training_photos
from ml.pipeline.common import PipelineError
from ml.pipeline.evaluation import load_model
from ml.pipeline.training import build_model

FEW = [CLASSES[4], CLASSES[-1]]
RUN = {"device": "cpu", "min_free_gb": 0}
CFG = {**RECIPE, "batch_size": 4}


@pytest.fixture
def data(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "build_model", tiny)
    folder = tmp_path / "photos"
    return folder, training_photos(folder, (4, 1), FEW)


def code(work):
    with pytest.raises(PipelineError) as e:
        work()
    return e.value.code


def weights(path):
    return torch.load(path, weights_only=True)["model_state_dict"]


class Stops:
    """Fails at the n-th photo, once or always."""
    def __init__(self, inner, at, error, always=False):
        self.inner, self.at, self.error, self.always, self.n, self.counts = inner, at, error, always, 0, inner.counts

    def read(self, photo):
        self.n += 1
        if self.n == self.at or (self.always and self.n > self.at):
            raise self.error
        return self.inner.read(photo)


def test_run_result_and_checkpoint(tmp_path, data):
    folder, photos = data
    tracker = tracking.Tracker(tmp_path / "out", "test", {})
    r = engine.train({**CFG, "sampling": "balanced"}, RUN, reader(folder), photos, FEW, tmp_path / "out", tracker)
    assert r["status"] == "FINISHED" and [h["stage"] for h in r["history"]] == [1, 2, 2] and r["history"][0]["val"]["photos"] == 2
    assert {"photos_per_second", "free_disk_gb", "peak_graphics_memory_mb", "waiting_for_photos_seconds"} <= set(r["history"][0])
    saved = torch.load(tmp_path / "out/model.pt", weights_only=True)
    assert saved["class_names"] == FEW and saved["preparation"] == {"id": "x3_pre_1", "fingerprint": x3.fingerprint()} and not (tmp_path / "out/last.pt").exists()
    assert code(lambda: engine.train(CFG, RUN, reader(folder), photos, FEW, tmp_path / "out")) == "already_exists"


@pytest.mark.parametrize("sampling, at", [("once", 25), ("once", 14), ("balanced", 28)])
def test_a_continued_run_equals_an_undisturbed_one(tmp_path, data, sampling, at):
    folder, photos = data
    cfg = {**CFG, "sampling": sampling}
    engine.train(cfg, RUN, reader(folder), photos, FEW, tmp_path / "a")
    with pytest.raises(KeyboardInterrupt):
        engine.train(cfg, RUN, Stops(reader(folder), at, KeyboardInterrupt()), photos, FEW, tmp_path / "b")
    assert (tmp_path / "b/last.pt").exists()
    assert code(lambda: engine.train({**cfg, "seed": 1}, RUN, reader(folder), photos, FEW, tmp_path / "b")) == "cannot_continue"
    engine.train(cfg, RUN, reader(folder), photos, FEW, tmp_path / "b")
    assert same(weights(tmp_path / "a/model.pt"), weights(tmp_path / "b/model.pt"))


def test_connection_problems_restart_the_epoch_but_not_forever(tmp_path, data):
    folder, photos = data
    engine.train(CFG, RUN, reader(folder), photos, FEW, tmp_path / "a")
    gone = PipelineError("source_unavailable", "x")
    r = engine.train(CFG, RUN, Stops(reader(folder), 20, gone), photos, FEW, tmp_path / "b")
    assert len(r["restarts"]) == 1 and same(weights(tmp_path / "a/model.pt"), weights(tmp_path / "b/model.pt"))
    assert code(lambda: engine.train(CFG, RUN, Stops(reader(folder), 5, gone, True), photos, FEW, tmp_path / "c")) == "source_unavailable"
    assert code(lambda: engine.train(CFG, RUN, Stops(reader(folder), 5, PipelineError("photo_changed", "x")), photos, FEW, tmp_path / "d")) == "photo_changed"


def test_time_limit_counts_over_all_starts(tmp_path, data, monkeypatch):
    folder, photos = data
    clock = [0.0]
    monkeypatch.setattr(engine.time, "monotonic", lambda: clock.__setitem__(0, clock[0] + 1) or clock[0])
    r = engine.train(CFG, {**RUN, "max_minutes": 0.5}, reader(folder), photos, FEW, tmp_path / "a")
    assert r["status"] == "INCOMPLETE" and not (tmp_path / "a/model.pt").exists()
    again = engine.train(CFG, {**RUN, "max_minutes": 0.5}, reader(folder), photos, FEW, tmp_path / "a")
    assert again["status"] == "INCOMPLETE" and again["epochs"] == r["epochs"]


def test_loss_that_is_no_number_stops(tmp_path, data, monkeypatch):
    folder, photos = data
    monkeypatch.setattr(x3, "for_training", lambda *a: x3.for_model(a[0]) * float("nan"))
    monkeypatch.setattr(x3, "check_parity", lambda s: {"id": "x3_pre_1", "fingerprint": "x"})
    assert code(lambda: engine.train(CFG, RUN, reader(folder), photos, FEW, tmp_path / "a")) == "training_diverged"


def test_too_little_graphics_memory_is_explained(tmp_path, data, monkeypatch):
    folder, photos = data

    def full(*a):
        raise torch.OutOfMemoryError("x")
    monkeypatch.setattr(engine, "_attempt", full)
    assert code(lambda: engine.train(CFG, RUN, reader(folder), photos, FEW, tmp_path / "a")) == "out_of_memory"


def test_unsafe_lists_and_settings(tmp_path, data):
    folder, photos = data
    go = lambda p, **c: code(lambda: engine.train({**CFG, **c}, RUN, reader(folder), p, FEW, tmp_path / "x"))  # noqa: E731
    assert go([{**photos[0], "part": "unseen_test"}]) == "test_photos_in_training" and go([photos[0], {**photos[0], "part": "val"}]) == "leakage"
    assert go([{**photos[0], "label": "cotton/x"}]) == "unknown_class" and go([p for p in photos if p["part"] == "val"]) == "no_training_photos"
    assert go(photos, batch_size=0) == "invalid_config" and go(photos, surprise=1) == "invalid_config" and not (tmp_path / "x").exists()


def test_disk_guard(tmp_path, data):
    assert code(lambda: engine.train(CFG, {**RUN, "min_free_gb": 1e9}, reader(data[0]), data[1], FEW, tmp_path / "x")) == "disk_almost_full"


def test_half_precision_only_where_it_is_safe(monkeypatch):
    cpu, card = torch.device("cpu"), torch.device("cuda")
    assert engine.half_precision(False, card)[0] is None and engine.half_precision(True, cpu)[0] is None
    monkeypatch.setattr(torch.cuda, "is_bf16_supported", lambda including_emulation: True)
    for name, expected in (("NVIDIA GeForce GTX 1650", None), ("NVIDIA RTX A5000", torch.bfloat16)):
        monkeypatch.setattr(torch.cuda, "get_device_name", lambda *_, n=name: n)
        assert engine.half_precision(True, card)[0] is expected


def test_real_network_and_blocks_that_learn(tmp_path, monkeypatch):
    """EfficientNet-B0 with random start weights: what learns in each mode, and the file can be opened by the existing evaluation code."""
    folder = tmp_path / "photos"
    photos = training_photos(folder, (2, 1), FEW)
    start = {}

    def build(*a):
        model, info = build_model(*a)
        start.update({k: v.clone() for k, v in model.state_dict().items()})
        return model, info
    monkeypatch.setattr(engine, "build_model", build)
    for mode, first_block_learns in (("all", True), ("last_three", False)):
        engine.train({**CFG, "head_epochs": 0, "fine_tune_epochs": 1, "trainable": mode}, RUN, reader(folder), photos, FEW, tmp_path / mode)
        now = weights(tmp_path / mode / "model.pt")
        assert torch.equal(start["features.0.0.weight"], now["features.0.0.weight"]) != first_block_learns
        assert not torch.equal(start["features.7.0.block.0.0.weight"], now["features.7.0.block.0.0.weight"])
    _, names, arch = load_model(tmp_path / "all/model.pt")
    assert names == FEW and arch == "efficientnet_b0"


def test_mlflow_record(tmp_path, data):
    pytest.importorskip("mlflow")
    from mlflow.tracking import MlflowClient
    folder, photos = data
    out = tmp_path / "out"
    with pytest.raises(KeyboardInterrupt):
        engine.train(CFG, RUN, Stops(reader(folder), 25, KeyboardInterrupt()), photos, FEW, out, tracking.Tracker(out, "run", {"dataset_sha256": "d1", "recipe": CFG}, True))
    t = tracking.Tracker(out, "run", {}, True)  # goes on in the same run
    t.finish("FINISHED", engine.train(CFG, RUN, reader(folder), photos, FEW, out, t))
    c = MlflowClient(tracking_uri=f"sqlite:///{(tmp_path / 'storage/mlflow/mlflow.db').as_posix()}")
    run, = c.search_runs([c.get_experiment_by_name("smart-crop-health").experiment_id])
    assert run.info.status == "FINISHED" and run.data.params["recipe.seed"] == "42" and run.data.params["dataset_sha256"] == "d1"
    assert len(c.get_metric_history(run.info.run_id, "train_loss")) == 3 and len(run.data.tags["model_sha256"]) == 64
    assert "SYNTHETIC" not in str(run.data) and not c.list_artifacts(run.info.run_id)


def test_missing_mlflow_and_bad_address(tmp_path, monkeypatch):
    import sys
    monkeypatch.setitem(sys.modules, "mlflow", None)
    monkeypatch.setitem(sys.modules, "mlflow.tracking", None)
    assert code(lambda: tracking.Tracker(tmp_path, "x", {}, True)) == "package_missing"


def test_a_tracking_problem_does_not_stop_the_training(tmp_path):
    t = tracking.Tracker(tmp_path, "x", {})

    class Broken:
        def log_metric(self, *a, **k):
            raise OSError("secret address")
    t.client = Broken()
    t.epoch({"epoch": 1, "loss": 0.5})
    text = (tmp_path / "log.jsonl").read_text()
    assert "mlflow_problem" in text and "secret" not in text

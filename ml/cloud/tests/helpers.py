"""SYNTHETIC test data. Coloured noise, not leaves: no result here says anything about model quality."""

import hashlib
import io
import json

import numpy as np
import torch

from ml.cloud import checks, data, jobs, registry
from ml.cloud.connectors import connect
from ml.cloud.stream import Reader
from ml.pipeline.common import ROOT, read_json
from ml.pipeline.storage import LocalStorage
from ml.pipeline.tests.support import picture

CLASSES = [c["class_id"] for c in read_json(ROOT / "ml/experiments/v3_shared_x3/data/class_map.json")["classes"]]
RECIPE = {"architecture": "efficientnet_b0", "init_weights": "none", "batch_size": 16, "head_epochs": 1, "fine_tune_epochs": 2, "head_lr": 1e-3, "fine_tune_lr": 2e-4,
          "weight_decay": 1e-4, "seed": 42, "mixed_precision": False, "sampling": "once", "augmentation": "light", "trainable": "all"}
SOURCE = {"source_id": "synthetic", "synthetic": True, "licence_statements": [{"where": "tests", "licence": "project-generated"}]}
APPROVERS = {"approvers": [{"id": "rev", "name": "Test Reviewer", "roles": ["reviewer", "data_reviewer"]}, {"id": "boss", "name": "Test Approver", "roles": ["release_approver"]},
                           {"id": "ops", "name": "Test Manager", "roles": ["release_manager"]}]}


def tiny(architecture, classes, init_weights="none"):
    """A very small network in place of EfficientNet, for tests of everything around the network."""
    model = torch.nn.Sequential()
    model.features = torch.nn.Sequential(*[torch.nn.Identity() for _ in range(5)], torch.nn.Conv2d(3, 8, 7, 8), torch.nn.BatchNorm2d(8), torch.nn.ReLU())
    model.pool = torch.nn.Sequential(torch.nn.AdaptiveAvgPool2d(4), torch.nn.Flatten())
    model.classifier = torch.nn.Sequential(torch.nn.Dropout(0.2), torch.nn.Linear(128, classes))
    return model, {"kind": "none"}


def photo(folder, seed, label, part, crop=None, source="synthetic", group=None, augmented="0", content=None, name=None):
    if content is None:
        out = io.BytesIO()
        picture(seed, CLASSES.index(label) if label in CLASSES else 0, (96, 72)).save(out, "PNG")
        content = out.getvalue()
    name = name or f"SYNTHETIC_{seed}.png"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_bytes(content)
    return {"photo_id": name.split(".")[0], "path": name, "sha256": hashlib.sha256(content).hexdigest(), "size": str(len(content)), "label": label,
            "crop": crop or label.split("/")[0], "source_id": source, "group_id": group or f"g{seed}", "part": part, "augmented": augmented}


def training_photos(folder, each=(3, 1), classes=CLASSES):
    return [photo(folder, 1000 * c + 100 * p + i, name, part) for c, name in enumerate(classes) for p, (part, n) in enumerate(zip(("train", "val"), each)) for i in range(n)]


def test_photos(folder, each=2):
    rows = [photo(folder, 50_000 + 1000 * c + 100 * p + i, name, part, source=source) for c, name in enumerate(CLASSES)
            for p, (part, source) in enumerate((("familiar_test", "synthetic"), ("unseen_test", "new-place"))) for i in range(each)]
    rows += [photo(folder, 90_000 + i, f"{crop}/never_seen_{crop}", "unknown_test", source="new-place") for i, crop in enumerate(["cotton", "groundnut"] * 3)]
    return rows + [photo(folder, 91_000 + i, "wheat/healthy", "other_crop_test", source="new-place") for i in range(3)]


test_photos.__test__ = False


def declare(folder, purpose="training", dataset_id="synthetic", sources=(SOURCE,), **changes):
    return {"dataset_id": dataset_id, "version": "1", "name": "SYNTHETIC pictures", "purpose": purpose, "submitted_by": "Test Submitter",
            "connection": {"provider": "local", "folder": str(folder)}, "classes": CLASSES, "sources": list(sources), **changes}


def store(tmp_path):
    storage = LocalStorage(tmp_path / "records")
    if not storage.exists("approvers.json"):
        storage.put_json("approvers.json", APPROVERS)
    return storage


def reader(folder, cache=None):
    return Reader(connect({"provider": "local", "folder": str(folder)}, attempts=1), cache)


def validated(tmp_path, photos, folder, locked=None, **changes):
    storage = store(tmp_path)
    data.register(storage, declare(folder, **changes), photos)
    return storage, checks.validate(storage, changes.get("dataset_id", "synthetic"), "1", reader(folder), locked or {})


def gates(**limits):
    from ml.cloud.evaluate import NEEDED
    easy = {m: ("at_most", 1.0) if "accepted" in m or "at_most" in m else ("at_least", -1.0) for m in NEEDED}
    return {"gates": [{"id": m, "metric": m, "rule": r, "threshold": limits.get(m, t), "agreed_by": "test", "agreed_on": "2026-01-01"} for m, (r, t) in easy.items()]}


def request(**changes):
    return {"candidate_id": "test-model", "version": "a1", "dataset": {"id": "synthetic", "version": "1"}, "recipe": RECIPE, "gates": gates(), "started_by": "Test Submitter", **changes}


WHO = ("test-model", "a1")


def permitted(storage, provider="local", **changes):
    form = {**registry.permit_form(storage, *WHO), "decision": "PERMIT", "approver_id": "boss", "provider": provider, "max_hours": 1, "max_cost": 5, "statement": "test", **changes}
    return registry.permit(storage, *WHO, form, "test-model a1")


def ready(tmp_path, photos, folder, provider="local", options=None, **changes):
    """A candidate with a prepared job."""
    storage, _ = validated(tmp_path, photos, folder)
    registry.create(storage, request(**changes))
    registry.confirm_data(storage, *WHO)
    permitted(storage, provider)
    job = jobs.prepare(storage, *WHO, tmp_path / "run" / "job", {"device": "cpu", "min_free_gb": 0, **(options or {})})
    return storage, tmp_path / "run" / "job", job


def codes(report, severity=None):
    return {f["code"] for f in report["findings"] if severity in (None, f["severity"])}


def events(folder):
    return [json.loads(x) for x in (folder / "out" / "log.jsonl").read_text(encoding="utf-8").splitlines()]


def same(a, b):
    return all(np.array_equal(a[k].numpy(), b[k].numpy()) for k in a)

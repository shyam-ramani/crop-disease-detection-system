"""SYNTHETIC test pictures and helpers. Coloured noise, not leaves: no result here says anything about model quality."""

import copy
import csv
import json

import numpy as np
from PIL import Image

from ml.pipeline import approval, datasets, validation
from ml.pipeline.common import class_mapping, production_classes
from ml.pipeline.comparison import V2_DIR
from ml.pipeline.common import V1_DIR
from ml.pipeline.storage import LocalStorage

CLASSES = production_classes("cotton")
HAVE_MODELS = (V1_DIR / "cotton_efficientnet_b0_best.pt").is_file() and (V2_DIR / "checkpoints").is_dir()
SMALL = {"method": "center_crop", "resize_short_side": 36, "crop_size": 32}
QUICK = {"init_weights": "none", "batch_size": 16, "stage1_epochs": 1, "stage2_epochs": 2, "device": "cpu"}


def picture(seed: int, class_index: int = 0, size=(48, 48)) -> Image.Image:
    """Blurry random blocks with the colour of the class. Two seeds never look alike to the fingerprint."""
    rng = np.random.default_rng(seed)
    blocks = rng.integers(0, 200, (9, 9, 3))
    blocks[..., class_index % 3] += 55
    blocks[: class_index + 1, 0] = 255
    return Image.fromarray(blocks.astype(np.uint8)).resize(size, Image.Resampling.BICUBIC)


def make_folders(root, per_class=12, classes=CLASSES, start=0):
    for c, name in enumerate(classes):
        (root / name).mkdir(parents=True)
        for i in range(per_class):
            picture(start + c * 1000 + i, c).save(root / name / f"SYNTHETIC_{i:03d}.png")
    return root


def make_manifest(root, farms=12, per_farm=3, classes=CLASSES):
    """Every farm has photos of one class only here; several farms for each class."""
    (root / "photos").mkdir(parents=True)
    rows = []
    for c, name in enumerate(classes):
        for f in range(farms):
            for i in range(per_farm):
                path = f"photos/SYNTHETIC_{name}_{f}_{i}.png"
                picture(c * 10_000 + f * 100 + i, c).save(root / path)
                rows.append({"path": path, "label": name, "farm_id": f"farm-{c}-{f}", "device": f"phone-{f % 2}"})
    with open(root / "list.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return root


def declaration(root, **changes) -> dict:
    source = {"source_id": "synthetic-pictures", "path": str(root), "synthetic": True, "licence_statements": [{"where": "tests", "licence": "project-generated"}],
              "image_references_permitted": True, **changes.pop("source", {})}
    return {"dataset_id": "synthetic-test", "version": "1", "name": "SYNTHETIC test pictures", "crop": "cotton", "submitted_by": "Test Submitter", "sources": [source], **changes}


REAL = {"synthetic": False, "origin": {"authors": "Example", "url": "https://example.org/1"}, "licence_statements": [{"where": "page", "licence": "CC BY 4.0"}]}


def registered(tmp_path, root, **changes):
    storage = LocalStorage(tmp_path / "workspace")
    record = datasets.register(storage, declaration(root, **changes))
    return storage, record


def checked(tmp_path, root, **changes):
    storage, _ = registered(tmp_path, root, **changes)
    return storage, validation.validate(storage, "synthetic-test", "1")


def codes(report, severity=None) -> set:
    return {f["code"] for f in report["findings"] if severity in (None, f["severity"])}


def plan(run_id="run-1", **changes) -> dict:
    base = {"run_id": run_id, "started_by": "Test Starter", "purpose": "SYNTHETIC test of the process", "dataset": {"dataset_id": "synthetic-test", "version": "1"},
            "model": {"model_id": "cotton-test", "version": "0.0.1"}, "preprocessing": SMALL, "training": {"architecture": "efficientnet_b0", **QUICK},
            "evaluation": {"bootstrap": 50}, "baselines": ["V1", "V2"] if HAVE_MODELS else []}
    base = copy.deepcopy(base)
    for k, v in changes.items():
        base[k] = {**base[k], **v} if isinstance(v, dict) and k in base else v
    return base


def gates(threshold=0.0, **changes) -> dict:
    return {"gates": [{"id": "macro_f1", "metric": "test.macro_f1", "rule": "at_least", "threshold": threshold, "agreed_by": "TEST ONLY", "agreed_on": "2026-12-26", **changes}]}


def name_people(storage):
    """Invented people, only inside a temporary test folder."""
    storage.set_state(approval._FILE, {"approvers": [
        {"id": "tester-data", "name": "Test Data", "roles": ["data_reviewer"]}, {"id": "tester-review", "name": "Test Review", "roles": ["reviewer"]},
        {"id": "tester-approve", "name": "Test Approve", "roles": ["release_approver"]}, {"id": "tester-release", "name": "Test Release", "roles": ["release_manager"]},
        {"id": "tester-starter", "name": "Test Starter", "roles": list(approval.ROLES)}]})


def filled_form(entry) -> dict:
    form = approval.template(entry)
    form.update(decision="APPROVE", approver_id="tester-approve", statement="TEST ONLY")
    for r in form["reviews"].values():
        r.update(result="ACCEPTED", reviewer_id="tester-review", evidence="TEST ONLY")
    return form


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


__all__ = [n for n in dir() if not n.startswith("_")] + ["class_mapping"]

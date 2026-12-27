"""The field collection template works with the existing audit tool, and the labelling guide uses real codes."""

import csv
import os
import re

import numpy as np
from PIL import Image

from ml.experiments.e6_field_collection.audit_collection import REQUIRED_META_FIELDS, run_audit
from ml.knowledge_base.validation import validate_kb as V

DOCS = os.path.join(V.KB_DIR, "..", "..", "docs")
KIT = os.path.join(DOCS, "ai-audit", "e6-field-validation", "collection")
PACKAGE = os.path.join(DOCS, "agricultural-intelligence", "field-collection")


def _rows(folder, name):
    with open(os.path.join(folder, name), encoding="utf-8", newline="") as f:
        return list(csv.reader(f))


def test_template_extends_the_kit_and_holds_no_data():
    rows = _rows(PACKAGE, "IMAGE_METADATA_TEMPLATE.csv")
    kit = _rows(KIT, "IMAGE_METADATA_TEMPLATE.csv")[0]
    assert len(rows) == 1 and len(set(rows[0])) == len(rows[0])
    assert rows[0][:len(kit)] == kit and set(REQUIRED_META_FIELDS) <= set(rows[0])
    assert {"plant_id", "severity", "days_after_sowing", "image_permission", "expert_id", "lab_result"} <= set(rows[0])


def test_guide_lists_every_knowledge_base_code_once():
    with open(os.path.join(PACKAGE, "EXPERT_LABELLING_GUIDE.md"), encoding="utf-8") as f:
        codes = re.findall(r"^\| `((?:COTTON|GROUNDNUT)_\w+)`", f.read(), re.M)
    assert sorted(codes) == sorted(e["disease_id"] for e in V.load()["entries"].values())


def test_filled_template_passes_the_audit_tool(tmp_path):
    """Generated noise image, only to exercise the tool."""
    image = tmp_path / "raw" / "FARM_SYN_01" / "a.jpg"
    image.parent.mkdir(parents=True)
    Image.fromarray(np.random.default_rng(1).integers(55, 200, (256, 256, 3), dtype=np.uint8)).save(image)
    farm = dict.fromkeys(_rows(KIT, "FARM_REGISTRY_TEMPLATE.csv")[0], "")
    farm.update(farm_id="FARM_SYN_01", collection_consent_status="verified")
    photo = dict.fromkeys(_rows(PACKAGE, "IMAGE_METADATA_TEMPLATE.csv")[0], "")
    photo.update(image_id="IMG_1", farm_id="FARM_SYN_01", image_relative_path="raw/FARM_SYN_01/a.jpg", crop_type="cotton",
                 collection_date="2027-08-01", collector_id="COL_01", dataset_partition="train", consent_status="verified",
                 expert_review_status="pending", plant_id="FARM_SYN_01_P001", severity="mild")
    for name, row in (("farm_registry.csv", farm), ("image_metadata.csv", photo)):
        with open(tmp_path / name, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(row))
            writer.writeheader()
            writer.writerow(row)
    summary = run_audit(str(tmp_path), str(tmp_path / "report"))
    assert summary["acceptance_counts"] == {"pending_expert_review": 1}
    assert summary["metadata_error_count"] == 0

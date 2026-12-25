"""Comprehensive tests for FastAPI /v2 reliability pipeline integration (E5-B6.2)."""

import csv
import io
import os
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import numpy as np
import torch
from fastapi.testclient import TestClient
from PIL import Image, ImageFilter

_AI_SERVICE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
_REPO_ROOT = os.path.abspath(os.path.join(_AI_SERVICE_ROOT, ".."))
if _AI_SERVICE_ROOT not in sys.path:
    sys.path.insert(0, _AI_SERVICE_ROOT)

from app.core.config import settings
from app.main import app


def _first_e1_test_image(crop: str) -> str:
    meta = os.path.join(_REPO_ROOT, "ml", "experiments", "e1", "data", crop, "metadata.csv")
    with open(meta, "r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["split"] == "test":
                return os.path.join(_REPO_ROOT, r["original_image_path"])
    raise RuntimeError(f"No E1 test image for {crop}")


def _first_gate_test_image(gate_class: str, source_dataset: str | None = None) -> str:
    meta = os.path.join(_REPO_ROOT, "ml", "experiments", "e5b2", "data", "gate_manifest.csv")
    with open(meta, "r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["split"] == "test" and r["gate_class"] == gate_class:
                if source_dataset is None or r["source_dataset"] == source_dataset:
                    return os.path.join(_REPO_ROOT, r["image_path"])
    raise RuntimeError(f"No gate test image for {gate_class}")


def _image_bytes(img_path: str) -> bytes:
    with open(img_path, "rb") as f:
        return f.read()


def test_v2_disabled_by_default_and_v1_unaffected():
    assert settings.enable_v2_reliability_pipeline is False
    with TestClient(app) as client:
        hv2 = client.get("/v2/health")
        assert hv2.status_code == 200
        assert hv2.json()["enabled"] is False
        assert hv2.json()["ready"] is False

        resp = client.post(
            "/v2/predict/cotton",
            files={"file": ("leaf.jpg", _image_bytes(_first_e1_test_image("cotton")), "image/jpeg")},
        )
        assert resp.status_code == 404


def test_v2_missing_and_corrupted_artifacts_fail_closed(monkeypatch):
    with tempfile.TemporaryDirectory() as tmp:
        art = os.path.join(tmp, "art")
        shutil.copytree(settings.reliability_artifacts_dir, art)
        with open(os.path.join(art, "checkpoints", "mobilenet_v3_small_gate_weighted_best.pt"), "wb") as f:
            f.write(b"corrupted_ckpt")

        monkeypatch.setattr(settings, "enable_v2_reliability_pipeline", True)
        monkeypatch.setattr(settings, "reliability_artifacts_dir", art)

        with TestClient(app) as client:
            hv2 = client.get("/v2/health")
            assert hv2.status_code == 200
            assert hv2.json()["enabled"] is True
            assert hv2.json()["ready"] is False

            resp = client.post(
                "/v2/predict/cotton",
                files={"file": ("leaf.jpg", _image_bytes(_first_e1_test_image("cotton")), "image/jpeg")},
            )
            assert resp.status_code == 503


def test_v2_full_pipeline_scenarios_and_lifecycle(monkeypatch):
    monkeypatch.setattr(settings, "enable_v2_reliability_pipeline", True)
    cotton_bytes = _image_bytes(_first_e1_test_image("cotton"))
    groundnut_bytes = _image_bytes(_first_e1_test_image("groundnut"))
    other_bytes = _image_bytes(_first_gate_test_image("other_crop_leaf"))
    non_plant_bytes = _image_bytes(_first_gate_test_image("non_plant", "wikimedia_commons:environment"))

    with TestClient(app) as client:
        assert client.get("/v2/health").json()["ready"] is True
        rm = app.state.reliability_manager
        assert rm is not None and rm.ready is True

        # 1. Valid Cotton leaf
        r_cot = client.post("/v2/predict/cotton", files={"file": ("c.jpg", cotton_bytes, "image/jpeg")})
        assert r_cot.status_code == 200
        b_cot = r_cot.json()
        assert b_cot["success"] is True
        assert b_cot["gate_status"] == "ACCEPTED"
        assert b_cot["detected_crop"] == "cotton_leaf"
        assert b_cot["disease_prediction"] is not None
        assert len(b_cot["disease_prediction"]["top_3"]) == 3

        # 2. Valid Groundnut leaf
        r_gnd = client.post("/v2/predict/groundnut", files={"file": ("g.jpg", groundnut_bytes, "image/jpeg")})
        assert r_gnd.status_code == 200
        b_gnd = r_gnd.json()
        assert b_gnd["success"] is True
        assert b_gnd["gate_status"] == "ACCEPTED"
        assert b_gnd["detected_crop"] == "groundnut_leaf"
        assert b_gnd["disease_prediction"] is not None

        # 3. Unsupported crop (other_crop_leaf)
        r_oth = client.post("/v2/predict/cotton", files={"file": ("o.jpg", other_bytes, "image/jpeg")})
        assert r_oth.status_code == 200
        assert r_oth.json()["success"] is False
        assert r_oth.json()["gate_status"] == "REJECTED_UNSUPPORTED_CROP"
        assert r_oth.json()["disease_prediction"] is None

        # 4. Wrong target crop (Cotton sent to Groundnut endpoint)
        r_mis = client.post("/v2/predict/groundnut", files={"file": ("c.jpg", cotton_bytes, "image/jpeg")})
        assert r_mis.status_code == 200
        assert r_mis.json()["success"] is False
        assert r_mis.json()["gate_status"] == "REJECTED_UNSUPPORTED_CROP"
        assert r_mis.json()["disease_prediction"] is None

        # 5. Non-plant upload
        r_np = client.post("/v2/predict/cotton", files={"file": ("np.jpg", non_plant_bytes, "image/jpeg")})
        assert r_np.status_code == 200
        assert r_np.json()["success"] is False
        assert r_np.json()["gate_status"] == "REJECTED_NON_PLANT"
        assert r_np.json()["disease_prediction"] is None

        # 6. Blurry image
        blur_buf = io.BytesIO()
        Image.open(io.BytesIO(cotton_bytes)).filter(ImageFilter.GaussianBlur(radius=8.0)).save(blur_buf, format="JPEG")
        r_blur = client.post("/v2/predict/cotton", files={"file": ("blur.jpg", blur_buf.getvalue(), "image/jpeg")})
        assert r_blur.status_code == 200
        assert r_blur.json()["success"] is False
        assert r_blur.json()["gate_status"] == "REJECTED_QUALITY"
        assert r_blur.json()["disease_prediction"] is None

        # 7. Dark image
        dark_buf = io.BytesIO()
        Image.new("RGB", (256, 256), color=(5, 5, 5)).save(dark_buf, format="JPEG")
        r_dark = client.post("/v2/predict/groundnut", files={"file": ("dark.jpg", dark_buf.getvalue(), "image/jpeg")})
        assert r_dark.status_code == 200
        assert r_dark.json()["success"] is False
        assert r_dark.json()["gate_status"] == "REJECTED_QUALITY"
        assert r_dark.json()["disease_prediction"] is None

        # 8. Low gate margin (< 0.30)
        with patch.object(rm, "_gate_probs", return_value=np.array([0.55, 0.35, 0.05, 0.05])):
            r_marg = client.post("/v2/predict/cotton", files={"file": ("m.jpg", cotton_bytes, "image/jpeg")})
        assert r_marg.status_code == 200
        assert r_marg.json()["success"] is False
        assert r_marg.json()["gate_status"] == "REJECTED_LOW_GATE_MARGIN"
        assert r_marg.json()["disease_prediction"] is None

        # 9. OOD rejection
        ood_fwd = {"emb": np.full(1280, 100.0, dtype=np.float64), "logits": torch.zeros(10), "temp": 0.6496}
        with patch.object(rm, "_disease_and_ood_forward", return_value=ood_fwd):
            r_ood = client.post("/v2/predict/cotton", files={"file": ("ood.jpg", cotton_bytes, "image/jpeg")})
        assert r_ood.status_code == 200
        assert r_ood.json()["success"] is False
        assert r_ood.json()["gate_status"] == "REJECTED_OOD"
        assert r_ood.json()["disease_prediction"] is None

        # 10. Pipeline exception does not fabricate disease label
        with patch.object(rm, "_disease_and_ood_forward", side_effect=RuntimeError("boom")):
            r_err = client.post("/v2/predict/cotton", files={"file": ("err.jpg", cotton_bytes, "image/jpeg")})
        assert r_err.status_code == 200
        assert r_err.json()["success"] is False
        assert r_err.json()["gate_status"] == "INTERNAL_ERROR"
        assert r_err.json()["disease_prediction"] is None

        # 11. Invalid/corrupt, unsupported format, oversized, unknown crop
        assert client.post("/v2/predict/cotton", files={"file": ("bad.jpg", b"not_img", "image/jpeg")}).status_code == 400
        bmp_buf = io.BytesIO()
        Image.new("RGB", (64, 64), color=(10, 100, 10)).save(bmp_buf, format="BMP")
        assert client.post("/v2/predict/cotton", files={"file": ("bad.bmp", bmp_buf.getvalue(), "image/bmp")}).status_code == 415
        assert client.post("/v2/predict/tomato", files={"file": ("c.jpg", cotton_bytes, "image/jpeg")}).status_code == 404
        big = b"0" * (settings.max_upload_bytes + 1)
        assert client.post("/v2/predict/cotton", files={"file": ("big.jpg", big, "image/jpeg")}).status_code == 413

        # 12. Concurrent requests
        def _call(idx: int):
            ep, payload = ("cotton", cotton_bytes) if idx % 2 == 0 else ("groundnut", groundnut_bytes)
            return client.post(f"/v2/predict/{ep}", files={"file": (f"{idx}.jpg", payload, "image/jpeg")})

        with ThreadPoolExecutor(max_workers=4) as pool:
            resps = list(pool.map(_call, range(8)))
        assert all(r.status_code == 200 and r.json()["success"] is True for r in resps)

    # Shutdown lifecycle clears reliability_manager
    assert app.state.reliability_manager is None

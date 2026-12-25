"""Security hardening tests for E5-B6.4 (path containment & /health v2 visibility)."""

import json
import os
import shutil
import sys
import tempfile

import pytest
from fastapi.testclient import TestClient

_AI_SERVICE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _AI_SERVICE_ROOT not in sys.path:
    sys.path.insert(0, _AI_SERVICE_ROOT)

from app.core.config import settings
from app.main import app
from app.services.reliability_manager import ReliabilityManager


def test_valid_relative_paths_and_hashes_succeed():
    rm = ReliabilityManager(
        artifacts_dir=settings.reliability_artifacts_dir,
        gate_config_relpath=settings.reliability_gate_config_relpath,
        device_pref="cpu",
    )
    rm.load_all()
    assert rm.ready is True
    assert rm.error is None
    rm.unload()


def test_dotdot_traversal_rejected_and_fails_closed():
    with tempfile.TemporaryDirectory() as tmp:
        art = os.path.join(tmp, "art")
        shutil.copytree(settings.reliability_artifacts_dir, art)
        outside = os.path.join(tmp, "outside.json")
        with open(outside, "w", encoding="utf-8") as f:
            json.dump({"malicious": True}, f)

        # 1. Traversal via gate_config_relpath
        rm1 = ReliabilityManager(art, os.path.join("..", "outside.json"), device_pref="cpu")
        rm1.load_all()
        assert rm1.ready is False
        assert ".." not in (rm1.error or "")

        # 2. Traversal via checkpoint_relpath inside gate config
        gate_cfg_p = os.path.join(art, settings.reliability_gate_config_relpath)
        with open(gate_cfg_p, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        cfg["checkpoint_relpath"] = os.path.join("..", "outside.json")
        with open(gate_cfg_p, "w", encoding="utf-8") as f:
            json.dump(cfg, f)

        rm2 = ReliabilityManager(art, settings.reliability_gate_config_relpath, device_pref="cpu")
        rm2.load_all()
        assert rm2.ready is False


def test_absolute_path_outside_root_rejected():
    with tempfile.TemporaryDirectory() as tmp:
        art = os.path.join(tmp, "art")
        shutil.copytree(settings.reliability_artifacts_dir, art)
        outside_npz = os.path.join(tmp, "outside.npz")
        shutil.copy2(os.path.join(art, "ood", "cotton_e5_ood_params.npz"), outside_npz)

        ood_cfg_p = os.path.join(art, "ood", "cotton_e5_ood_config.json")
        with open(ood_cfg_p, "r", encoding="utf-8") as f:
            ocfg = json.load(f)
        ocfg["params_npz"] = os.path.abspath(outside_npz)
        with open(ood_cfg_p, "w", encoding="utf-8") as f:
            json.dump(ocfg, f)

        rm = ReliabilityManager(art, settings.reliability_gate_config_relpath, device_pref="cpu")
        rm.load_all()
        assert rm.ready is False


def test_symlink_escape_rejected():
    with tempfile.TemporaryDirectory() as tmp:
        art = os.path.join(tmp, "art")
        shutil.copytree(settings.reliability_artifacts_dir, art)
        outside_ckpt = os.path.join(tmp, "outside.pt")
        ckpt_rel = os.path.join("checkpoints", "mobilenet_v3_small_gate_weighted_best.pt")
        ckpt_dst = os.path.join(art, ckpt_rel)
        shutil.move(ckpt_dst, outside_ckpt)
        try:
            os.symlink(outside_ckpt, ckpt_dst)
        except OSError:
            pytest.skip("OS does not permit creating symlinks without elevated privileges.")

        rm = ReliabilityManager(art, settings.reliability_gate_config_relpath, device_pref="cpu")
        rm.load_all()
        assert rm.ready is False


def test_missing_artifact_fails_closed():
    with tempfile.TemporaryDirectory() as tmp:
        art = os.path.join(tmp, "art")
        shutil.copytree(settings.reliability_artifacts_dir, art)
        os.remove(os.path.join(art, "ood", "groundnut_e5_ood_params.npz"))

        rm = ReliabilityManager(art, settings.reliability_gate_config_relpath, device_pref="cpu")
        rm.load_all()
        assert rm.ready is False


def test_health_visibility_across_v2_states(monkeypatch):
    # 1. Disabled (default)
    monkeypatch.setattr(settings, "enable_v2_reliability_pipeline", False)
    with TestClient(app) as client:
        h = client.get("/health").json()
        assert h["status"] == "healthy"
        assert h["v2_pipeline_ready"] is False
        assert client.get("/v2/health").json()["enabled"] is False

    # 2. Enabled & ready
    monkeypatch.setattr(settings, "enable_v2_reliability_pipeline", True)
    with TestClient(app) as client:
        h = client.get("/health").json()
        assert h["status"] == "healthy"
        assert h["v2_pipeline_ready"] is True
        hv2 = client.get("/v2/health").json()
        assert hv2["enabled"] is True and hv2["ready"] is True

    # 3. Enabled & failed startup (or initializing) -> degraded & v2_pipeline_ready=False
    with tempfile.TemporaryDirectory() as tmp:
        monkeypatch.setattr(settings, "reliability_artifacts_dir", os.path.join(tmp, "missing"))
        with TestClient(app) as client:
            h = client.get("/health").json()
            assert h["status"] == "degraded"
            assert h["v2_pipeline_ready"] is False
            hv2 = client.get("/v2/health").json()
            assert hv2["enabled"] is True and hv2["ready"] is False
            assert "missing" not in json.dumps(h)
            assert "missing" not in json.dumps(hv2)

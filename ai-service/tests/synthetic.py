"""Deterministic images and model bundles, so tests need no dataset and no trained weights.

The bundles contain real architectures in the real on-disk format, loaded and hash-checked by
the production code. Their weights are untrained: the final layer has zero weights and a chosen
bias, so a test decides the logits. They prove pipeline behaviour, never model accuracy.
"""

import hashlib
import io
import json
import os
import shutil

import numpy as np
import torch
from PIL import Image
from torchvision import models

SEED = 1234
V1_LOGIT = 6.0


def png(image: Image.Image) -> bytes:
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def encode(image: Image.Image, fmt: str) -> bytes:
    buf = io.BytesIO()
    image.save(buf, format=fmt)
    return buf.getvalue()


def _noisy(base: np.ndarray, spread: int) -> Image.Image:
    noise = np.random.default_rng(SEED).integers(-spread, spread, base.shape)
    return Image.fromarray(np.clip(base + noise, 0, 255).astype(np.uint8))


def textured_image(size=(256, 256)) -> Image.Image:
    """Green textured image that passes the quality gate for both crops."""
    base = np.zeros((size[1], size[0], 3), dtype=np.int64)
    base[:] = (60, 130, 50)
    return _noisy(base, 40)


def non_plant_image() -> Image.Image:
    """Grey noisy ramp that the trained crop gate classifies as non_plant."""
    ramp = np.tile(np.linspace(40, 220, 256), (256, 1))
    noise = np.random.default_rng(SEED).integers(-15, 15, (256, 256, 3))
    return Image.fromarray(np.clip(np.stack([ramp] * 3, axis=-1) + noise, 0, 255).astype(np.uint8))


def solid_image(color, size=(256, 256)) -> Image.Image:
    return Image.new("RGB", size, color=color)


def set_logits(model: torch.nn.Module, logits) -> None:
    """Make a model return these logits for every input."""
    head = model.classifier[-1]
    with torch.no_grad():
        head.weight.zero_()
        head.bias.copy_(torch.tensor(logits, dtype=torch.float32))


def one_hot_logits(size: int, index: int, value: float = V1_LOGIT) -> list:
    return [value if i == index else 0.0 for i in range(size)]


def _save_checkpoint(path: str, model: torch.nn.Module, class_names: list) -> str:
    torch.save({"model_state_dict": model.state_dict(), "class_names": class_names}, path)
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _efficientnet(num_classes: int) -> torch.nn.Module:
    torch.manual_seed(SEED)
    model = models.efficientnet_b0(weights=None, num_classes=num_classes)
    set_logits(model, one_hot_logits(num_classes, 0))
    return model


def read_json(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path: str, data: dict) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)


def build_v1_bundle(root: str, committed_registry: str) -> tuple[str, str]:
    """Write untrained V1 checkpoints, configs and a matching registry."""
    models_dir = os.path.join(root, "models")
    os.makedirs(models_dir)
    registry = read_json(committed_registry)
    for crop, entry in registry["models"].items():
        model = _efficientnet(len(entry["class_names"]))
        entry["checkpoint_sha256"] = _save_checkpoint(
            os.path.join(models_dir, entry["checkpoint"]), model, entry["class_names"]
        )
        fields = ("arch", "class_names", "temperature", "low_confidence_threshold", "preprocessing")
        write_json(os.path.join(models_dir, entry["config"]), {"crop": crop, **{k: entry[k] for k in fields}})
    registry_path = os.path.join(root, "registry.json")
    write_json(registry_path, registry)
    return models_dir, registry_path


def build_v2_bundle(root: str, committed_artifacts: str) -> str:
    """Copy the committed V2 configs and add untrained checkpoints plus neutral OOD parameters."""
    art = os.path.join(root, "artifacts")
    shutil.copytree(os.path.join(committed_artifacts, "configs"), os.path.join(art, "configs"))
    os.makedirs(os.path.join(art, "checkpoints"))
    os.makedirs(os.path.join(art, "ood"))

    gate_cfg_path = os.path.join(art, "configs", "crop_gate_e5b2_calibrated_v2_config.json")
    gate_cfg = read_json(gate_cfg_path)
    torch.manual_seed(SEED)
    gate = models.mobilenet_v3_small(weights=None, num_classes=gate_cfg["num_classes"])
    set_logits(gate, one_hot_logits(gate_cfg["num_classes"], gate_cfg["class_names"].index("cotton_leaf"), 10.0))
    gate_cfg["checkpoint_sha256"] = _save_checkpoint(
        os.path.join(art, *gate_cfg["checkpoint_relpath"].split("\\")), gate, gate_cfg["class_names"]
    )
    write_json(gate_cfg_path, gate_cfg)

    for crop, cfg_name in (("cotton", "cotton_e3a_config.json"), ("groundnut", "groundnut_e4_config.json")):
        cfg_path = os.path.join(art, "configs", cfg_name)
        cfg = read_json(cfg_path)
        cfg["checkpoint_sha256"] = _save_checkpoint(
            os.path.join(art, *cfg["checkpoint_relpath"].split("\\")),
            _efficientnet(cfg["num_classes"]),
            cfg["class_names"],
        )
        write_json(cfg_path, cfg)

        npz_path = os.path.join(art, "ood", f"{crop}_e5_ood_params.npz")
        np.savez_compressed(
            npz_path, means=np.zeros((cfg["num_classes"], 1280)), precision_diag_0_01=np.zeros((1280, 1280))
        )
        ood_cfg = read_json(os.path.join(committed_artifacts, "ood", f"{crop}_e5_ood_config.json"))
        with open(npz_path, "rb") as f:
            ood_cfg["params_npz_sha256"] = hashlib.sha256(f.read()).hexdigest()
        # Mahalanobis is always 0 here, so the score is just the energy term.
        ood_cfg.update(e_center=0.0, e_scale=1.0, m_center=0.0, m_scale=1.0, threshold_val95=1.0)
        write_json(os.path.join(art, "ood", f"{crop}_e5_ood_config.json"), ood_cfg)
    return art

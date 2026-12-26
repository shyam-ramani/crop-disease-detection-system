"""Test inputs that need no dataset, plus a check for the gitignored trained weights."""

import glob
import json
import os

import numpy as np
from PIL import Image

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
_FIXTURES = os.path.join(_REPO_ROOT, "ai-service", "tests", "fixtures")
_ARTIFACTS = os.path.join(_REPO_ROOT, "ml", "experiments", "e5b2", "inference_artifacts")

BLOCKED_REASON = "BLOCKED: trained checkpoints are gitignored and not present in this checkout"


def leaf_photo(name: str) -> str:
    """Path of a committed CC BY 4.0 photo: "cotton", "groundnut" or "other_crop"."""
    return os.path.join(_FIXTURES, f"{name}_leaf.jpg")


def non_plant_image() -> Image.Image:
    """Synthetic grey ramp with noise, which the trained gate classifies as non_plant."""
    ramp = np.tile(np.linspace(40, 220, 256), (256, 1))
    noise = np.random.default_rng(1234).integers(-15, 15, (256, 256, 3))
    return Image.fromarray(np.clip(np.stack([ramp] * 3, axis=-1) + noise, 0, 255).astype(np.uint8))


def trained_weights_available(*extra_paths: str) -> bool:
    paths = [os.path.join(_REPO_ROOT, *p.split("/")) for p in extra_paths]
    for config in glob.glob(os.path.join(_ARTIFACTS, "configs", "*.json")):
        with open(config, "r", encoding="utf-8") as f:
            relpath = json.load(f).get("checkpoint_relpath")
        if relpath:
            paths.append(os.path.join(_ARTIFACTS, *relpath.split("\\")))
    return all(os.path.isfile(p) for p in paths)

"""The recipe of v3_shared_x3, read from its locked plan. The plan's words are translated here one by one; an unknown wording stops the work."""

import hashlib
import io

import numpy as np
from PIL import Image, ImageOps

from ml.pipeline.common import ROOT, PipelineError, sha256_data
from ml.pipeline.validation import FORMATS
from ml.v3_candidate.prepare_tests import small_copy, v3_input
from ml.v3_candidate.train import change, tensor

PREPROCESSING = "x3_pre_1"
_STEPS_SHA256 = "3d2d9762cf3787bcea4db291ff96bed5f6a1046f8801de9f4a825a032d6b94f4"
_WORDS = {
    "sampling": {"every photo once per epoch": "once", "weight = 1/sqrt(photos of the class) x 1/sqrt(photos of the class in this source)": "balanced"},
    "augmentation": {"light: left-right flip, turn up to 15 degrees": "light", "strong, as in X1": "strong"},
    "trainable": {"all blocks after the first 3 epochs": "all", "only the last three blocks after the first 3 epochs": "last_three"},
}
_FIXED = {"optimizer": "AdamW", "schedule": "cosine", "early_stop": False, "init_weights": "imagenet, already on this computer"}


def upright(data: bytes) -> Image.Image:
    with Image.open(io.BytesIO(data), formats=FORMATS) as im:
        return ImageOps.exif_transpose(im).convert("RGB")


def for_model(data: bytes) -> np.ndarray:
    """The one way a photo reaches an X3 model in tuning, evaluation and any later service."""
    return tensor(v3_input(upright(data)))


def for_training(data: bytes, kind: str, seed: list) -> np.ndarray:
    return tensor(change(small_copy(upright(data)), kind, np.random.default_rng(seed)))


def _reference_photo() -> bytes:
    """A fixed artificial photo with an orientation mark, so that every step of the preparation is used."""
    y, x = np.mgrid[0:420, 0:640]
    im = Image.fromarray(np.stack([(x * 3 + y) % 256, (x + y * 2) % 256, (x * y // 97) % 256], 2).astype(np.uint8))
    exif, out = Image.Exif(), io.BytesIO()
    exif[274] = 6
    im.save(out, "JPEG", quality=95, exif=exif)
    return out.getvalue()


def fingerprint() -> str:
    """Changes if this computer prepares photos differently, for example with another version of Pillow."""
    return hashlib.sha256(for_model(_reference_photo()).tobytes()).hexdigest()


def check_parity(samples: list) -> dict:
    """Without augmentation, the training way and the model way must give the same numbers for the same photo."""
    for data in [_reference_photo(), *samples]:
        if not np.array_equal(for_training(data, "none", [0]), for_model(data)):
            raise PipelineError("preprocessing_differs", "Training and inference prepare the same photo differently.")
    return {"id": PREPROCESSING, "photos_compared": 1 + len(samples), "fingerprint": fingerprint()}


def settings(experiment: str, seed: int = None, plan: dict = None) -> dict:
    """Settings of one planned experiment. A seed that is not in the plan is refused."""
    from ml.experiments.v3_shared_x3 import manifests
    plan = plan or manifests.plan()
    if sha256_data(plan["preprocessing"]["steps"]) != _STEPS_SHA256 or plan["preprocessing"]["id"] != PREPROCESSING:
        raise PipelineError("plan_not_understood", "The photo preparation in the plan is not the one in this program.")
    if experiment not in plan["experiments"]:
        raise PipelineError("unknown_experiment", f"The plan holds {sorted(plan['experiments'])}.")
    s = {**plan["shared"], **plan["experiments"][experiment]["changes"]}
    seeds = s["seed"] if isinstance(s["seed"], list) else [s["seed"]]
    seed = seeds[0] if seed is None else seed
    if seed not in seeds:
        raise PipelineError("seed_not_in_plan", f"{experiment} may use the seeds {seeds}.")
    if any(s[k] != v for k, v in _FIXED.items()) or any(s[k] not in words for k, words in _WORDS.items()):
        raise PipelineError("plan_not_understood", "The plan holds a setting that this program does not know.")
    return {"architecture": s["architecture"], "init_weights": "imagenet", "batch_size": s["batch_size"], "head_epochs": s["head_epochs"],
            "fine_tune_epochs": s["fine_tune_epochs"], "head_lr": s["head_lr"], "fine_tune_lr": s["fine_tune_lr"], "weight_decay": s["weight_decay"], "seed": seed,
            "mixed_precision": s["mixed_precision"], **{k: words[s[k]] for k, words in _WORDS.items()}}


def plan_file():
    return ROOT / "ml" / "experiments" / "v3_shared_x3" / "configs" / "plan.json"

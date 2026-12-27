"""Train one candidate. It sees training and tuning photos only and writes only into its own run folder."""

import csv
import hashlib
import math
import os
import platform
import random
import time
from collections import Counter
from pathlib import Path

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")  # needed for repeatable results on a graphics card

import numpy as np
import torch
import torchvision
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision import models

from ml.pipeline import preprocessing
from ml.pipeline.common import PipelineError, check_keys, now, sha256_data, sha256_file
from ml.training.train_baseline import run_epoch, set_deterministic, set_trainable_stage

ARCHITECTURES = {"efficientnet_b0": (models.efficientnet_b0, models.EfficientNet_B0_Weights.IMAGENET1K_V1),
                 "resnet18": (models.resnet18, models.ResNet18_Weights.IMAGENET1K_V1)}
# The recipe of V1 and V2. These are engineering defaults that worked before, not values proven to be best.
DEFAULTS = {"architecture": "efficientnet_b0", "init_weights": "imagenet", "batch_size": 32, "stage1_epochs": 4, "stage2_epochs": 12,
            "stage1_lr": 1e-3, "stage2_lr": 2e-4, "weight_decay": 1e-4, "optimizer": "adamw", "scheduler": "cosine", "patience": 4,
            "loss": "cross_entropy", "focal_gamma": 2.0, "label_smoothing": 0.0, "class_weighting": "inverse_sqrt", "augmentation": "flip_rotate",
            "seed": 42, "num_workers": 0, "device": "auto", "max_minutes": 240}
_CHOICES = {"architecture": ARCHITECTURES, "init_weights": ("imagenet", "none"), "optimizer": ("adamw",), "scheduler": ("cosine", "none"),
            "loss": ("cross_entropy", "focal"), "class_weighting": ("inverse_sqrt", "none"), "augmentation": preprocessing.AUGMENTATIONS,
            "device": ("auto", "cpu", "cuda")}
_WHOLE = {"batch_size": (1, 256), "stage1_epochs": (0, 100), "stage2_epochs": (0, 300), "patience": (1, 100), "seed": (0, 2**31 - 1),
          "num_workers": (0, 8), "max_minutes": (1, 10_000)}
_NUMBERS = {"stage1_lr": (0, 1), "stage2_lr": (0, 1), "weight_decay": (0, 1), "focal_gamma": (0, 10), "label_smoothing": (0, 0.5)}


def config(given: dict = None) -> dict:
    cfg = {**DEFAULTS, **check_keys(given or {}, set(), set(DEFAULTS), "training")}
    for k, allowed in _CHOICES.items():
        if cfg[k] not in allowed:
            raise PipelineError("invalid_config", f"training.{k} must be one of {sorted(allowed)}.")
    for k, (low, high) in _WHOLE.items():
        if type(cfg[k]) is not int or not low <= cfg[k] <= high:
            raise PipelineError("invalid_config", f"training.{k} must be a whole number from {low} to {high}.")
    for k, (low, high) in _NUMBERS.items():
        if isinstance(cfg[k], bool) or not isinstance(cfg[k], (int, float)) or not low <= cfg[k] <= high:
            raise PipelineError("invalid_config", f"training.{k} must be a number from {low} to {high}.")
    if cfg["stage1_epochs"] + cfg["stage2_epochs"] == 0:
        raise PipelineError("invalid_config", "At least one epoch is needed.")
    if cfg["loss"] == "focal" and cfg["label_smoothing"]:
        raise PipelineError("invalid_config", "label_smoothing works only with cross_entropy.")
    return cfg


def imagenet_weights(architecture: str) -> tuple:
    """(path, checksum) of starting weights that are already on this computer. Nothing is downloaded."""
    name = os.path.basename(ARCHITECTURES[architecture][1].url)
    path = Path(torch.hub.get_dir()) / "checkpoints" / name
    if not path.is_file():
        raise PipelineError("weights_missing", f"{name} is not on this computer. The pipeline does not download weights.")
    digest = sha256_file(path)
    if not digest.startswith(name.rsplit("-", 1)[1].split(".")[0]):
        raise PipelineError("weights_changed", f"{name} does not match the checksum in its name.")
    return path, digest


def build_model(architecture: str, classes: int, init_weights: str = "none") -> tuple:
    """(model, description of the starting weights)."""
    model, start = ARCHITECTURES[architecture][0](weights=None), {"kind": "none"}
    if init_weights == "imagenet":
        path, digest = imagenet_weights(architecture)
        model.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
        start = {"kind": "imagenet", "file": path.name, "sha256": digest}
    if architecture == "resnet18":
        model.fc = nn.Linear(model.fc.in_features, classes)
    else:
        model.classifier[1] = nn.Linear(model.classifier[1].in_features, classes)
    return model, start


class Photos(Dataset):
    def __init__(self, rows: list, roots: dict, classes: list, tfm) -> None:
        index = {c: i for i, c in enumerate(classes)}
        unknown = {r["class_name"] for r in rows} - set(index)
        if unknown:
            raise PipelineError("unknown_class", f"Classes that the model does not have: {sorted(unknown)}")
        self.items = [(str(roots[r["source_id"]] / r["path"]), index[r["class_name"]]) for r in rows]
        self.tfm = tfm

    def __len__(self):
        return len(self.items)

    def __getitem__(self, i):
        path, label = self.items[i]
        return self.tfm(preprocessing.load_rgb_exif(path)), label


def _seed_worker(_):
    seed = torch.initial_seed() % 2**32
    np.random.seed(seed)
    random.seed(seed)


def pick_device(name: str) -> torch.device:
    if name == "cuda" and not torch.cuda.is_available():
        raise PipelineError("no_graphics_card", "device is 'cuda', but no graphics card can be used.")
    return torch.device("cuda" if name != "cpu" and torch.cuda.is_available() else "cpu")


def weights_checksum(state: dict) -> str:
    """Checksum of the numbers in a model. It does not depend on how the file was packed."""
    digest = hashlib.sha256()
    for name in sorted(state):
        array = state[name].cpu().numpy()
        digest.update(f"{name}|{array.dtype}|{array.shape}|".encode() + array.tobytes())
    return digest.hexdigest()


def class_weights(labels: list, n: int, method: str) -> list:
    if method == "none":
        return [1.0] * n
    counts = Counter(labels)
    raw = [(len(labels) / (n * max(1, counts[i]))) ** 0.5 for i in range(n)]
    return [round(w / (sum(raw) / n), 4) for w in raw]


def _save(data: dict, path: Path) -> None:
    temporary = path.with_suffix(".tmp")
    torch.save(data, temporary)
    os.replace(temporary, path)


def environment(device: torch.device) -> dict:
    return {"python": platform.python_version(), "system": platform.system(), "torch": torch.__version__, "torchvision": torchvision.__version__,
            "numpy": np.__version__, "device": device.type,
            "hardware": torch.cuda.get_device_name(0) if device.type == "cuda" else f"{platform.machine()}, {os.cpu_count()} threads"}


def train(cfg: dict, prep: dict, learning: dict, roots: dict, classes: list, crop: str, out_dir: Path, continue_from: Path = None, on_epoch=None) -> dict:
    """Train, keep the epoch with the best macro F1 on the tuning photos, and describe the run.

    `continue_from` is the last.pt of an interrupted attempt with the same settings. Each epoch has its own seed, so a continued
    run follows the same path as an uninterrupted one.
    """
    if set(learning) != {"train", "val"} or any(r["split"] != part for part, rows in learning.items() for r in rows):
        raise PipelineError("test_photos_in_training", "Training accepts only photos marked 'train' and 'val'.")
    if {r["sha256"] for r in learning["train"]} & {r["sha256"] for r in learning["val"]}:
        raise PipelineError("leakage", "The same photo is in training and tuning.")
    out_dir = Path(out_dir)
    if any(out_dir.glob("*.pt")):
        raise PipelineError("already_exists", "This attempt already holds a checkpoint.")
    set_deterministic(cfg["seed"])
    torch.use_deterministic_algorithms(True, warn_only=True)
    device = pick_device(cfg["device"])
    fingerprint = sha256_data({"training": cfg, "preprocessing": prep, "classes": classes,
                               "photos": {p: sorted((r["sha256"], r["class_name"]) for r in rows) for p, rows in learning.items()}})

    train_set = Photos(learning["train"], roots, classes, preprocessing.transform(prep, cfg["augmentation"]))
    val_set = Photos(learning["val"], roots, classes, preprocessing.transform(prep))
    order = torch.Generator()
    common = {"batch_size": cfg["batch_size"], "num_workers": cfg["num_workers"], "pin_memory": device.type == "cuda", "worker_init_fn": _seed_worker}
    train_loader = DataLoader(train_set, shuffle=True, generator=order, **common)
    val_loader = DataLoader(val_set, shuffle=False, **common)

    weights = class_weights([label for _, label in train_set.items], len(classes), cfg["class_weighting"])
    tensor = torch.tensor(weights, dtype=torch.float32, device=device)
    if cfg["loss"] == "focal":
        from ml.experiments.e4.train_e4 import FocalLoss
        criterion = FocalLoss(alpha=tensor, gamma=cfg["focal_gamma"]).to(device)
    else:
        criterion = nn.CrossEntropyLoss(weight=tensor, label_smoothing=cfg["label_smoothing"])
    model, start = build_model(cfg["architecture"], len(classes), cfg["init_weights"])
    model.to(device)

    history, best, done, started, clock = [], {"macro_f1": -1.0, "epoch": 0}, 0, now(), time.monotonic()
    waited, earlier_seconds, best_state, stop = 0, 0.0, None, "all_epochs_done"
    saved = None
    if continue_from:
        saved = torch.load(continue_from, map_location="cpu", weights_only=True)
        if saved["fingerprint"] != fingerprint:
            raise PipelineError("cannot_continue", "The interrupted attempt used other settings or photos.")
        model.load_state_dict(saved["model"])
        history, best, done, waited = saved["history"], saved["best"], saved["epoch"], saved["waited"]
        earlier_seconds, best_state = saved["seconds"], saved["best_state"]

    def seconds():
        return earlier_seconds + time.monotonic() - clock

    def optimiser(stage):
        set_trainable_stage(model, cfg["architecture"], stage)
        opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=cfg[f"stage{stage}_lr"], weight_decay=cfg["weight_decay"])
        plan = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=max(1, cfg["stage2_epochs"])) if stage == 2 and cfg["scheduler"] == "cosine" else None
        return opt, plan

    current, opt, plan = None, None, None
    for epoch in range(done + 1, cfg["stage1_epochs"] + cfg["stage2_epochs"] + 1):
        if waited >= cfg["patience"]:
            stop = "early_stopping"
            break
        if seconds() > cfg["max_minutes"] * 60:
            stop = "time_limit"
            break
        stage = 1 if epoch <= cfg["stage1_epochs"] else 2
        if stage != current:
            opt, plan = optimiser(stage)
            if saved and saved["stage"] == stage and epoch == done + 1:
                opt.load_state_dict(saved["optimizer"])
                if plan:
                    plan.load_state_dict(saved["scheduler"])
            current = stage
        epoch_seed = cfg["seed"] * 1000 + epoch
        random.seed(epoch_seed)
        np.random.seed(epoch_seed % 2**32)
        torch.manual_seed(epoch_seed)
        order.manual_seed(epoch_seed)
        tr_loss, tr_acc, tr_f1 = run_epoch(model, train_loader, criterion, opt, device, train=True)
        va_loss, va_acc, va_f1 = run_epoch(model, val_loader, criterion, opt, device, train=False)
        if not (math.isfinite(tr_loss) and math.isfinite(va_loss)):
            raise PipelineError("training_diverged", f"The loss is not a number in epoch {epoch}.")
        if plan:
            plan.step()
        history.append({"epoch": epoch, "stage": stage, "train_loss": tr_loss, "train_accuracy": tr_acc, "train_macro_f1": float(tr_f1),
                        "val_loss": va_loss, "val_accuracy": va_acc, "val_macro_f1": float(va_f1), "seconds": round(seconds(), 1)})
        if va_f1 > best["macro_f1"]:
            best, waited = {"macro_f1": float(va_f1), "epoch": epoch}, 0
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        elif stage == 2:  # as in V1 and V2, patience counts only while the upper layers learn
            waited += 1
        _save({"fingerprint": fingerprint, "epoch": epoch, "stage": stage, "model": model.state_dict(), "optimizer": opt.state_dict(),
               "scheduler": plan.state_dict() if plan else None, "history": history, "best": best, "best_state": best_state, "waited": waited,
               "seconds": seconds()}, out_dir / "last.pt")
        if on_epoch:
            on_epoch(history[-1])
    if best_state is None:
        raise PipelineError("no_checkpoint", f"No epoch finished ({stop}).")

    _save({"model_state_dict": best_state, "class_names": classes, "arch": cfg["architecture"], "crop": crop, "val_macro_f1": best["macro_f1"],
           "epoch": best["epoch"], "config": {"training": cfg, "preprocessing": prep}}, out_dir / "best.pt")
    with open(out_dir / "history.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, list(history[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(history)
    (out_dir / "last.pt").unlink()  # only needed to continue an interrupted attempt
    return {"started_at": started, "ended_at": now(), "seconds": round(seconds(), 1), "continued": bool(continue_from), "stop_reason": stop,
            "epochs": len(history), "best_epoch": best["epoch"], "best_val_macro_f1": round(best["macro_f1"], 4), "class_weights": dict(zip(classes, weights)),
            "photos": {p: len(rows) for p, rows in learning.items()}, "starting_weights": start, "settings_and_photos_sha256": fingerprint,
            "checkpoint_sha256": sha256_file(out_dir / "best.pt"), "weights_sha256": weights_checksum(best_state), "environment": environment(device),
            "repeatability": "Same computer, same library versions and same settings. Other hardware may give slightly different numbers."}

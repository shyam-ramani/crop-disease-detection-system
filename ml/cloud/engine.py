"""Train one model from a recipe while the photos arrive in batches. Writes only into its own run folder.

It always keeps the last epoch and never picks the best one, as the X3 plan demands. After each finished epoch the state is saved, and a
stopped run goes on from there. Every epoch has its own random numbers, so a continued run takes the same path as an undisturbed one.
"""

import json
import math
import os
import random
import time
from collections import Counter
from pathlib import Path

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")  # needed for repeatable results on a graphics card

import numpy as np
import torch
from sklearn.metrics import f1_score, recall_score

from ml.cloud import place, stream, x3
from ml.pipeline.common import PipelineError, check_keys, now, read_json, sha256_data, sha256_file
from ml.pipeline.training import ARCHITECTURES, _save, build_model, environment, pick_device, weights_checksum
from ml.training.train_baseline import set_deterministic, set_trainable_stage

RECIPE = {"architecture": tuple(ARCHITECTURES), "init_weights": ("imagenet", "none"), "sampling": ("once", "balanced"), "augmentation": ("none", "light", "strong"),
          "trainable": ("all", "last_three"), "mixed_precision": (True, False)}
WHOLE = {"batch_size": (1, 512), "head_epochs": (0, 100), "fine_tune_epochs": (0, 300), "seed": (0, 2**31 - 1)}
NUMBERS = {"head_lr": (0, 1), "fine_tune_lr": (0, 1), "weight_decay": (0, 1)}
RUN = {"device": "auto", "max_minutes": 240, "threads": 4, "restarts": 2, "min_free_gb": place.MIN_FREE_GB}


def recipe(given: dict) -> dict:
    check_keys(given, {*RECIPE, *WHOLE, *NUMBERS}, set(), "recipe")
    for k, allowed in RECIPE.items():
        if given[k] not in allowed:
            raise PipelineError("invalid_config", f"recipe.{k} must be one of {allowed}.")
    for k, (low, high) in (WHOLE | NUMBERS).items():
        kinds = (int,) if k in WHOLE else (int, float)
        if type(given[k]) not in kinds or not low <= given[k] <= high:
            raise PipelineError("invalid_config", f"recipe.{k} must be a number from {low} to {high}.")
    if given["head_epochs"] + given["fine_tune_epochs"] == 0:
        raise PipelineError("invalid_config", "At least one epoch is needed.")
    return given


def half_precision(wanted: bool, device: torch.device) -> tuple:
    """(number type or None, reason). Cards of the GTX 16 family give wrong numbers in half precision, so it stays off there."""
    if not wanted:
        return None, "not requested"
    if device.type != "cuda":
        return None, "off: no graphics card"
    if "GTX 16" in torch.cuda.get_device_name(0):
        return None, "off: this card family is unreliable in half precision"
    return (torch.bfloat16, "bfloat16") if torch.cuda.is_bf16_supported(including_emulation=False) else (torch.float16, "float16 with loss scaling")


def _parts(photos: list, classes: list) -> dict:
    index = {c: i for i, c in enumerate(classes)}
    parts = {p: [r for r in photos if r["part"] == p] for p in ("train", "val", "dev_test")}
    if sum(map(len, parts.values())) != len(photos):
        raise PipelineError("test_photos_in_training", "Training accepts only the parts train, val and dev_test.")
    if {r["label"] for r in photos} - set(index):
        raise PipelineError("unknown_class", "A photo has a class that the model does not have.")
    if any(n > 1 for n in Counter(r["sha256"] for r in photos).values()):
        raise PipelineError("leakage", "The same photo is listed twice.")
    if not parts["train"]:
        raise PipelineError("no_training_photos", "The training part is empty.")
    return {p: (rows, np.array([index[r["label"]] for r in rows], np.int64)) for p, rows in parts.items()}


def _chances(rows, y):
    """How often each photo is drawn: 1/sqrt(photos of the class) x 1/sqrt(photos of the class in this source)."""
    per_class, per_source = Counter(y.tolist()), Counter(zip(y.tolist(), (r["source_id"] for r in rows)))
    w = np.array([1 / (per_class[k] * per_source[k, r["source_id"]]) ** 0.5 for k, r in zip(y.tolist(), rows)])
    return w / w.sum()


def outputs(model, reader, rows, device, threads: int, size: int = 32) -> np.ndarray:
    model.eval()
    with torch.no_grad():
        return np.concatenate([model(torch.from_numpy(x).to(device)).float().cpu().numpy()
                               for x, _ in stream.batches(reader, rows, list(range(len(rows))), size, lambda data, _: x3.for_model(data), threads)])


def _score(model, reader, rows, y, device, threads) -> dict:
    if not rows:
        return {}
    pred, present = outputs(model, reader, rows, device, threads).argmax(1), sorted(set(y.tolist()))
    return {"accuracy": round(float((pred == y).mean()), 4), "macro_f1": round(float(f1_score(y, pred, labels=present, average="macro", zero_division=0)), 4),
            "average_recall": round(float(recall_score(y, pred, labels=present, average="macro", zero_division=0)), 4), "classes": len(present), "photos": len(rows)}


class _TimeUp(Exception):
    pass


def train(cfg: dict, run: dict, reader, photos: list, classes: list, out_dir, tracker=None) -> dict:
    """Returns the result; its status is FINISHED, or INCOMPLETE if the time limit was reached. Calling it again continues."""
    cfg, run, out_dir = recipe(cfg), {**RUN, **check_keys(run, set(), set(RUN), "run settings")}, Path(out_dir)
    parts = _parts(photos, classes)
    if (out_dir / "model.pt").exists():
        raise PipelineError("already_exists", "This run is finished. A finished model is never replaced.")
    out_dir.mkdir(parents=True, exist_ok=True)
    place.need_space(out_dir, run["min_free_gb"])
    parity = x3.check_parity([reader.read(r) for r in parts["train"][0][:2]])
    fingerprint = sha256_data({"recipe": cfg, "classes": classes, "preparation": parity["fingerprint"],
                               "photos": sorted((r["sha256"], r["label"], r["part"], r["source_id"]) for r in photos)})
    spent = out_dir / "spent.json"  # the time limit counts over all starts of this job
    clock, restarts = time.monotonic() - (read_json(spent)["seconds"] if spent.exists() else 0), []
    say = tracker.event if tracker else (lambda *a, **k: None)
    while True:
        try:
            return _attempt(cfg, run, reader, parts, classes, out_dir, tracker, parity, fingerprint, clock, restarts)
        except torch.OutOfMemoryError:
            raise PipelineError("out_of_memory", f"The graphics card has too little memory for batches of {cfg['batch_size']}. Another batch size is another experiment, "
                                                 "so it is not changed automatically. Use a card with more memory.") from None
        except PipelineError as exc:
            if exc.code != "source_unavailable" or len(restarts) >= run["restarts"]:
                raise
            restarts.append(str(exc))
            say("restarted_after_connection_problem", number=len(restarts))
        finally:
            spent.write_text(json.dumps({"seconds": round(time.monotonic() - clock, 1)}), encoding="utf-8")


def _attempt(cfg, run, reader, parts, classes, out_dir, tracker, parity, fingerprint, clock, restarts) -> dict:
    (rows, y), last = parts["train"], out_dir / "last.pt"
    set_deterministic(cfg["seed"])
    torch.use_deterministic_algorithms(True, warn_only=True)
    device = pick_device(run["device"])
    half, half_reason = half_precision(cfg["mixed_precision"], device)
    scaler = torch.amp.GradScaler("cuda", enabled=half is torch.float16)
    model, start = build_model(cfg["architecture"], len(classes), cfg["init_weights"])
    model.to(device)
    saved = torch.load(last, map_location="cpu", weights_only=True) if last.exists() else None
    history, begun, before = [], now(), 0.0
    if saved:
        if saved["fingerprint"] != fingerprint:
            raise PipelineError("cannot_continue", "The stopped run used other settings, photos or photo preparation.")
        model.load_state_dict(saved["model"])
        history, begun, before = saved["history"], saved["begun"], saved["seconds"]
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()
    chances = _chances(rows, y) if cfg["sampling"] == "balanced" else None
    loss_fn, size, attempt_start = torch.nn.CrossEntropyLoss(), cfg["batch_size"], time.monotonic()

    def check_time():
        if time.monotonic() - clock > run["max_minutes"] * 60:
            raise _TimeUp

    def one_epoch(epoch, optimizer, schedule):
        rng, seed = np.random.default_rng([cfg["seed"], epoch]), cfg["seed"] * 1000 + epoch
        order = (rng.permutation(len(rows)) if chances is None else rng.choice(len(rows), len(rows), p=chances)).tolist()
        random.seed(seed)
        np.random.seed(seed % 2**32)
        torch.manual_seed(seed)
        model.train()
        total, right, waiting, mark = 0.0, 0, 0.0, time.monotonic()
        for x, ids in stream.batches(reader, rows, order, size, lambda data, at: x3.for_training(data, cfg["augmentation"], [seed, at]), run["threads"]):
            waiting += time.monotonic() - mark
            check_time()
            x, wanted = torch.from_numpy(x).to(device), torch.from_numpy(y[ids]).to(device)
            optimizer.zero_grad(set_to_none=True)
            with torch.autocast(device.type, dtype=half or torch.float16, enabled=half is not None):
                z = model(x)
            loss = loss_fn(z.float(), wanted)
            if not math.isfinite(loss.item()):
                raise PipelineError("training_diverged", f"The loss is not a number in epoch {epoch}.")
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            schedule.step()
            total, right, mark = total + loss.item() * len(ids), right + int((z.argmax(1) == wanted).sum()), time.monotonic()
        return {"train_loss": round(total / len(rows), 4), "train_accuracy": round(right / len(rows), 4), "waiting_for_photos_seconds": round(waiting, 1)}

    epoch, status = 0, "FINISHED"
    try:
        for stage, epochs, lr in ((1, cfg["head_epochs"], cfg["head_lr"]), (2, cfg["fine_tune_epochs"], cfg["fine_tune_lr"])):
            if epoch + epochs <= len(history):  # this stage is done, or empty
                epoch += epochs
                continue
            set_trainable_stage(model, cfg["architecture"], stage)
            if stage == 2 and cfg["trainable"] == "all":
                model.requires_grad_(True)
            optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=lr, weight_decay=cfg["weight_decay"])
            schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, epochs * -(-len(rows) // size))
            for _ in range(epochs):
                epoch += 1
                if epoch <= len(history):
                    continue
                if saved and epoch == len(history) + 1 and saved["stage"] == stage:
                    optimizer.load_state_dict(saved["optimizer"])
                    schedule.load_state_dict(saved["schedule"])
                    scaler.load_state_dict(saved["scaler"])
                saved = None
                check_time()
                place.need_space(out_dir, run["min_free_gb"])
                began = time.monotonic()
                done = {"epoch": epoch, "stage": stage, **one_epoch(epoch, optimizer, schedule)}
                seconds = time.monotonic() - began
                done.update(val=_score(model, reader, *parts["val"], device, run["threads"]), seconds=round(time.monotonic() - began, 1),
                            photos_per_second=round(len(rows) / max(seconds, 1e-9), 1), free_disk_gb=round(place.free_gb(out_dir), 1),
                            peak_graphics_memory_mb=round(torch.cuda.max_memory_allocated() / 2**20) if device.type == "cuda" else None)
                history.append(done)
                _save({"fingerprint": fingerprint, "stage": stage, "model": model.state_dict(), "optimizer": optimizer.state_dict(), "schedule": schedule.state_dict(),
                       "scaler": scaler.state_dict(), "history": history, "begun": begun, "seconds": before + time.monotonic() - attempt_start}, last)
                (out_dir / "spent.json").write_text(json.dumps({"seconds": round(time.monotonic() - clock, 1)}), encoding="utf-8")
                if tracker:
                    tracker.epoch(done)
    except _TimeUp:
        status = "INCOMPLETE"
    result = {"status": status, "started_at": begun, "ended_at": now(), "seconds": round(before + time.monotonic() - attempt_start, 1), "epochs": len(history), "history": history,
              "fingerprint": fingerprint, "photos": {p: len(r) for p, (r, _) in parts.items()}, "starting_weights": start, "preparation": parity, "half_precision": half_reason,
              "restarts": restarts, "transfer": dict(reader.counts), "environment": environment(device), "checkpoint_rule": "last epoch, never a picked one"}
    if status == "INCOMPLETE":
        return result
    result["dev_test"] = _score(model, reader, *parts["dev_test"], device, run["threads"])
    state = {k: v.detach().cpu() for k, v in model.state_dict().items()}
    _save({"arch": cfg["architecture"], "class_names": classes, "model_state_dict": state, "preparation": {"id": parity["id"], "fingerprint": parity["fingerprint"]},
           "recipe": cfg, "fingerprint": fingerprint}, out_dir / "model.pt")
    last.unlink()  # only needed to continue
    return {**result, "model_sha256": sha256_file(out_dir / "model.pt"), "weights_sha256": weights_checksum(state)}

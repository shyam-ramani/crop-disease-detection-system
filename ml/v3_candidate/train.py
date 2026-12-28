"""Train one V3 experiment. Writes only below ml/v3_candidate/. Reads the small photo copies, never the test photos.

    ml/.venv/Scripts/python.exe -m ml.v3_candidate.train X1
"""

import csv
import json
import os
import shutil
import sys
import time
from collections import Counter, deque
from concurrent.futures import ThreadPoolExecutor

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

import numpy as np
import torch
from PIL import Image, ImageEnhance, ImageFilter
from sklearn.metrics import f1_score

from ml.pipeline.common import sha256_file
from ml.pipeline.training import build_model, environment, weights_checksum
from ml.training.train_baseline import set_deterministic, set_trainable_stage
from ml.v3_candidate import data_sources as ds

COTTON = ["alternaria_leaf_spot", "bacterial_blight", "curl_virus", "fusarium_wilt", "healthy", "herbicide_growth_damage", "leaf_hopper_jassids",
          "leaf_reddening", "leaf_variegation", "verticillium_wilt"]
GROUNDNUT = ["alternaria_leaf_spot", "early_leaf_spot", "healthy", "late_leaf_spot", "leaf_spot_combined", "nutrition_deficiency", "rust"]
CLASSES = [f"cotton/{c}" for c in COTTON] + [f"groundnut/{c}" for c in GROUNDNUT] + ["other_crop"]
SIZE = 224
MEAN, STD = np.float32([0.485, 0.456, 0.406]), np.float32([0.229, 0.224, 0.225])
SAFE_FREE_BYTES = 6e9


def class_name(row):
    return "other_crop" if row["label"] == "other_crop" else f"{row['crop']}/{row['label']}"


def cached(row):
    return os.path.join(ds.HERE, "data", "cache", row["sha256"][:2], row["sha256"] + ".jpg")


def turn(im, degrees):
    """Turn without black corners: the borders are mirrored first."""
    pad = im.width // 4
    big = Image.fromarray(np.pad(np.asarray(im), ((pad, pad), (pad, pad), (0, 0)), mode="reflect"))
    return big.rotate(degrees, Image.Resampling.BILINEAR).crop((pad, pad, pad + im.width, pad + im.height))


def change(im, kind, rng):
    if kind == "strong":
        w, h = im.size
        for _ in range(10):
            area, ratio = w * h * rng.uniform(0.5, 1), np.exp(rng.uniform(np.log(0.75), np.log(4 / 3))) * w / h
            cw, ch = round((area * ratio) ** 0.5), round((area / ratio) ** 0.5)
            if cw <= w and ch <= h:
                x, y = rng.integers(0, w - cw + 1), rng.integers(0, h - ch + 1)
                im = im.crop((int(x), int(y), int(x) + cw, int(y) + ch))
                break
    im = im.resize((SIZE, SIZE), Image.Resampling.BILINEAR)
    if kind == "none":
        return im
    if rng.random() < 0.5:
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if kind == "strong" and rng.random() < 0.5:
        im = im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    most = 30 if kind == "strong" else 15
    im = turn(im, rng.uniform(-most, most))
    if kind == "strong":
        im = ImageEnhance.Brightness(im).enhance(rng.uniform(0.7, 1.3))
        im = ImageEnhance.Contrast(im).enhance(rng.uniform(0.7, 1.3))
        im = ImageEnhance.Color(im).enhance(rng.uniform(0.75, 1.25))
        h, s, v = im.convert("HSV").split()
        move = int(rng.integers(-8, 9))
        im = Image.merge("HSV", (h.point(lambda p: (p + move) % 256), s, v)).convert("RGB")
        if rng.random() < 0.2:
            im = im.filter(ImageFilter.GaussianBlur(rng.uniform(0.3, 1.5)))
    return im


def tensor(im):
    # A plain copy is needed: the transposed view would reach the graphics card in a layout that is 10 times slower on this card
    return np.ascontiguousarray(((np.asarray(im, np.float32) / 255 - MEAN) / STD).transpose(2, 0, 1))


def batches(rows, order, size, kind, seed, pool):
    """Batches in a fixed order. Each photo has its own random numbers, so the result does not depend on thread timing."""
    def one(job):
        place, i = job
        with Image.open(cached(rows[i])) as im:
            return tensor(change(im.convert("RGB"), kind, np.random.default_rng([seed, place])))

    waiting = deque()
    jobs = [[(p, order[p]) for p in range(s, min(s + size, len(order)))] for s in range(0, len(order), size)]
    for n, job in enumerate(jobs):
        waiting.append((job, [pool.submit(one, j) for j in job]))
        if len(waiting) > 3 or n == len(jobs) - 1:
            while waiting and (len(waiting) > 3 or n == len(jobs) - 1):
                done, futures = waiting.popleft()
                yield torch.from_numpy(np.stack([f.result() for f in futures])), [i for _, i in done]


def outputs(model, rows, device, pool, size=64):
    model.eval()
    out = []
    with torch.no_grad():
        for x, _ in batches(rows, list(range(len(rows))), size, "none", 0, pool):
            out.append(model(x.to(device)).float().cpu().numpy())
    return np.concatenate(out)


def main(name):
    with open(os.path.join(ds.HERE, "configs", "plan.json"), encoding="utf-8") as f:
        plan = json.load(f)
    cfg, exp = plan["shared"], plan["experiments"][name]
    target = os.path.join(ds.HERE, "checkpoints", f"v3_{name.lower()}_best.pt")
    if os.path.exists(target):
        sys.exit(f"{target} exists. A finished experiment is not overwritten.")
    if shutil.disk_usage(ds.ROOT).free < SAFE_FREE_BYTES:
        sys.exit("STOP: too little free disk space")
    manifest = os.path.join(ds.HERE, "data", "dataset_manifest.csv")
    with open(manifest, encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["split"] in ("train", "val") and r[exp["data"]] == "1"]
    train, val = [r for r in rows if r["split"] == "train"], [r for r in rows if r["split"] == "val"]
    index = {c: i for i, c in enumerate(CLASSES)}
    y, vy = np.array([index[class_name(r)] for r in train]), np.array([index[class_name(r)] for r in val])
    per_class, per_source = Counter(y.tolist()), Counter(zip(y.tolist(), (r["source"] for r in train)))
    weight = np.array([1 / (per_class[k] ** 0.5 * per_source[k, r["source"]] ** 0.5) for k, r in zip(y.tolist(), train)])
    weight /= weight.sum()

    set_deterministic(cfg["seed"])
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model, start_weights = build_model(cfg["architecture"], len(CLASSES), cfg["init_weights"])
    model.to(device)
    loss_fn = torch.nn.CrossEntropyLoss()
    size, best, bad, history, begin = cfg["batch_size"], -1.0, 0, [], time.time()
    pool = ThreadPoolExecutor(cfg["loader_threads"])
    half = cfg["mixed_precision"] and device.type == "cuda"
    scaler = torch.amp.GradScaler("cuda", enabled=half)
    log = open(os.path.join(ds.HERE, "logs", f"{name}.log"), "w", encoding="utf-8")

    def say(text):
        print(text, flush=True)
        log.write(text + "\n")
        log.flush()
    say(f"{name}: {len(train)} training photos, {len(val)} tuning photos, {device}")
    epoch = 0
    for stage, epochs, lr in ((1, cfg["head_epochs"], cfg["head_lr"]), (2, cfg["fine_tune_epochs"], cfg["fine_tune_lr"])):
        set_trainable_stage(model, cfg["architecture"], stage)
        optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=lr, weight_decay=cfg["weight_decay"])
        steps = epochs * -(-len(train) // size)
        schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, steps)
        for _ in range(epochs):
            epoch += 1
            t, total, seen, right = time.time(), 0.0, 0, 0
            order = np.random.default_rng([cfg["seed"], epoch]).choice(len(train), len(train), p=weight).tolist()
            model.train()
            for x, ids in batches(train, order, size, exp["augmentation"], cfg["seed"] * 1000 + epoch, pool):
                x, target_y = x.to(device), torch.from_numpy(y[ids]).to(device)
                optimizer.zero_grad(set_to_none=True)
                with torch.autocast(device.type, dtype=torch.float16, enabled=half):
                    z = model(x)
                loss = loss_fn(z.float(), target_y)
                if not torch.isfinite(loss):
                    sys.exit("STOP: the loss is not a number")
                scaler.scale(loss).backward()
                scaler.step(optimizer)
                scaler.update()
                schedule.step()
                total, seen, right = total + loss.item() * len(ids), seen + len(ids), right + int((z.argmax(1) == target_y).sum())
            vz = outputs(model, val, device, pool)
            pred = vz.argmax(1)
            f1 = float(f1_score(vy, pred, average="macro"))
            history.append({"epoch": epoch, "stage": stage, "train_loss": round(total / seen, 4), "train_accuracy": round(right / seen, 4),
                            "val_accuracy": round(float((pred == vy).mean()), 4), "val_macro_f1": round(f1, 4), "seconds": round(time.time() - t)})
            say(json.dumps(history[-1]))
            if f1 > best:
                best, bad = f1, 0
                state = {k: v.cpu() for k, v in model.state_dict().items()}
                torch.save({"arch": cfg["architecture"], "class_names": CLASSES, "model_state_dict": state, "experiment": name}, target + ".tmp")
                os.replace(target + ".tmp", target)
                best_epoch, digest = epoch, weights_checksum(state)
            else:
                bad += 1
            if stage == 2 and bad >= cfg["patience"]:
                break
    peak = round(torch.cuda.max_memory_allocated() / 2**20) if device.type == "cuda" else None
    report = {"experiment": name, "status": "REVIEW_REQUIRED", "purpose": exp["purpose"], "manifest": "ml/v3_candidate/data/dataset_manifest.csv",
              "manifest_sha256": sha256_file(manifest), "plan_sha256": sha256_file(os.path.join(ds.HERE, "configs", "plan.json")), "config": cfg,
              "data_column": exp["data"], "augmentation": exp["augmentation"], "start_weights": start_weights, "classes": CLASSES,
              "photos": {"train": len(train), "val": len(val), "train_per_class": {CLASSES[k]: v for k, v in sorted(per_class.items())}},
              "best_epoch": best_epoch, "best_val_macro_f1": round(best, 4), "history": history, "minutes": round((time.time() - begin) / 60, 1),
              "peak_graphics_memory_mb": peak, "environment": environment(device), "checkpoint": os.path.relpath(target, ds.ROOT).replace("\\", "/"),
              "checkpoint_sha256": sha256_file(target), "weights_checksum": digest}
    with open(os.path.join(ds.HERE, "results", f"training_{name}.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1)
    say(f"done, best epoch {best_epoch}, macro F1 {best:.4f}, {report['minutes']} min, peak {peak} MB")


if __name__ == "__main__":
    for wanted in sys.argv[1:]:
        main(wanted)

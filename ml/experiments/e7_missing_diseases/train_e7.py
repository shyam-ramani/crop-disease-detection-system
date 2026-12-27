"""Compare E7 configurations by grouped cross-validation, then fit the candidate.

The holdout is not read here. Epoch counts are fixed, so no fold is used both
for stopping and for scoring.
Run: ml/.venv python -m ml.experiments.e7_missing_diseases.train_e7
"""

import csv
import json
import os
import time
from collections import Counter

import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms as T
from torchvision.transforms import functional as TF

from ml.experiments.e1.train_e1 import build_efficientnet_b0, set_deterministic, set_trainable_stage
from ml.experiments.e1.transforms import (IMAGENET_MEAN, IMAGENET_STD, get_e1_eval_transform,
                                          get_e1_train_transform, get_preprocessing_config, load_rgb_exif)
from ml.experiments.e7_missing_diseases import common as C

DATASET = "groundnut_zenodo_17053222"
MODEL_ID = "groundnut-webblotch-e7-exp-0.1.0"
CONFIGS = {
    "e7a_standard_aug": {"strong_aug": False, "label_smoothing": 0.0,
                         "why": "The E3-B recipe already used for V1/V2 classifiers"},
    "e7b_strong_aug": {"strong_aug": True, "label_smoothing": 0.05,
                       "why": "Random crop and colour change, to rely less on photo background"},
}
FROZEN_EPOCHS, TUNE_EPOCHS, BATCH = 4, 8, 32
HEAD_LR, BACKBONE_LR = 2e-4, 5e-5


def strong_transform():
    return T.Compose([T.RandomResizedCrop(224, scale=(0.5, 1.0)), T.RandomHorizontalFlip(), T.RandomVerticalFlip(),
                      T.RandomRotation(20), T.ColorJitter(0.3, 0.3, 0.3, 0.05), T.ToTensor(),
                      T.Normalize(IMAGENET_MEAN, IMAGENET_STD)])


class CachedImages(Dataset):
    """Holds images at a 256 px short side, the first step of the eval transform."""

    def __init__(self, items, transform):
        self.items, self.transform = items, transform

    def __len__(self):
        return len(self.items)

    def __getitem__(self, i):
        img, y = self.items[i]
        return self.transform(img), y


def load_rows(split: str):
    """Usable rows of one split, limited to classes that passed the data gate."""
    with open(os.path.join(C.DATA_DIR, "e7_dataset_summary.json"), encoding="utf-8") as f:
        gate = json.load(f)["datasets"][DATASET]
    classes = sorted(c for c, g in gate["classes"].items() if g["decision"].startswith("TRAINABLE"))
    with open(C.manifest_path(DATASET), encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f)
                if r["status"] == "ok" and r["split"] == split and r["unified_class"] in classes]
    return rows, classes, gate["manifest_sha256"]


def load_cached(rows, classes):
    return [(TF.resize(load_rgb_exif(os.path.join(C.REPO_ROOT, r["path"])), 256), classes.index(r["unified_class"]))
            for r in rows]


def fit(items, n_classes: int, cfg: dict, seed: int):
    set_deterministic(seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    gen = torch.Generator().manual_seed(seed)
    loader = DataLoader(CachedImages(items, strong_transform() if cfg["strong_aug"] else get_e1_train_transform()),
                        BATCH, shuffle=True, generator=gen)
    counts = Counter(y for _, y in items)
    w = torch.tensor([(len(items) / (n_classes * counts[i])) ** 0.5 for i in range(n_classes)])
    loss_fn = nn.CrossEntropyLoss((w / w.mean()).float().to(device), label_smoothing=cfg["label_smoothing"])
    net = build_efficientnet_b0(n_classes).to(device)
    log = []
    for stage, epochs in ((1, FROZEN_EPOCHS), (2, TUNE_EPOCHS)):
        set_trainable_stage(net, stage)
        if stage == 1:
            opt = torch.optim.AdamW(net.classifier.parameters(), 1e-3, weight_decay=1e-4)
        else:
            opt = torch.optim.AdamW([{"params": net.features[5:].parameters(), "lr": BACKBONE_LR},
                                     {"params": net.classifier.parameters(), "lr": HEAD_LR}], weight_decay=1e-4)
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
        for _ in range(epochs):
            net.train()
            total = 0.0
            for x, y in loader:
                opt.zero_grad()
                loss = loss_fn(net(x.to(device)), y.to(device))
                loss.backward()
                opt.step()
                total += loss.item() * len(y)
            sched.step()
            log.append(round(total / len(items), 4))
    return net.eval(), log


@torch.no_grad()
def logits_of(net, items) -> np.ndarray:
    device = next(net.parameters()).device
    loader = DataLoader(CachedImages(items, get_e1_eval_transform()), 64)
    return torch.cat([net(x.to(device)).cpu() for x, _ in loader]).numpy()


def frozen_features(items) -> np.ndarray:
    net = build_efficientnet_b0(2)
    net.classifier = nn.Identity()
    return logits_of(net.to("cuda" if torch.cuda.is_available() else "cpu").eval(), items)


def hide_leaf(img: Image.Image) -> Image.Image:
    """Grey out the central leaf area, leaving mostly the photo background."""
    img = img.copy()
    w, h = img.size
    img.paste((128, 128, 128), (int(w * .12), int(h * .08), int(w * .88), int(h * .92)))
    return img


def probe():
    return make_pipeline(StandardScaler(), LogisticRegression(C=0.01, max_iter=3000, class_weight="balanced"))


def main() -> None:
    os.makedirs(C.OUT_DIR, exist_ok=True)
    os.makedirs(C.CKPT_DIR, exist_ok=True)
    rows, classes, manifest_sha = load_rows("dev")
    items = load_cached(rows, classes)
    y = np.array([t for _, t in items])
    fold = np.array([int(r["fold"]) for r in rows])
    print("dev", len(items), classes, flush=True)

    def score(pred):
        return {"macro_f1": round(f1_score(y, pred, average="macro"), 4),
                "fold_macro_f1": [round(f1_score(y[fold == k], pred[fold == k], average="macro"), 4) for k in range(C.N_FOLDS)],
                "per_class_f1": dict(zip(classes, np.round(f1_score(y, pred, average=None), 4).tolist()))}

    cv = {"majority_class": score(np.full(len(y), np.bincount(y).argmax()))}
    background = [(hide_leaf(i), t) for i, t in items]
    for name, feats in (("linear_probe_frozen_backbone", frozen_features(items)),
                        ("background_only_probe", frozen_features(background))):
        pred = np.empty_like(y)
        for k in range(C.N_FOLDS):
            pred[fold == k] = probe().fit(feats[fold != k], y[fold != k]).predict(feats[fold == k])
        cv[name] = score(pred)
        print(name, cv[name]["macro_f1"], flush=True)

    oof = {}
    for name, cfg in CONFIGS.items():
        t0 = time.time()
        z = np.empty((len(y), len(classes)), dtype=np.float32)
        for k in range(C.N_FOLDS):
            net, log = fit([items[i] for i in np.where(fold != k)[0]], len(classes), cfg, C.SEED)
            z[fold == k] = logits_of(net, [items[i] for i in np.where(fold == k)[0]])
            print(name, "fold", k, round(f1_score(y[fold == k], z[fold == k].argmax(1), average="macro"), 4),
                  f"{time.time() - t0:.0f}s", flush=True)
        oof[name] = z
        cv[name] = {**score(z.argmax(1)), "seconds": round(time.time() - t0)}

    selected = max(CONFIGS, key=lambda n: cv[n]["macro_f1"])
    grid = np.arange(0.5, 3.01, 0.05)
    nll = [nn.functional.cross_entropy(torch.tensor(oof[selected] / t), torch.tensor(y)).item() for t in grid]
    temperature = round(float(grid[int(np.argmin(nll))]), 2)
    net, log = fit(items, len(classes), CONFIGS[selected], C.SEED)
    config = {
        "model_id": MODEL_ID, "crop": "groundnut", "arch": "efficientnet_b0", "class_names": classes,
        "config_name": selected, **CONFIGS[selected], "seed": C.SEED, "frozen_epochs": FROZEN_EPOCHS,
        "tune_epochs": TUNE_EPOCHS, "batch_size": BATCH, "head_lr": HEAD_LR, "backbone_lr": BACKBONE_LR,
        "temperature": temperature, "temperature_fitted_on": "out-of-fold dev predictions",
        "dataset": DATASET, "manifest_sha256": manifest_sha, "dev_images": len(items),
        "torch_version": str(torch.__version__), "preprocessing": get_preprocessing_config(), "final_train_loss": log,
    }
    ckpt = os.path.join(C.CKPT_DIR, f"{MODEL_ID}.pt")
    torch.save({"model_state_dict": net.cpu().state_dict(), "class_names": classes, "arch": "efficientnet_b0",
                "crop": "groundnut", "experiment": "E7", "config": config}, ckpt)
    with open(os.path.join(C.OUT_DIR, "cv_results.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"selection_metric": "pooled out-of-fold macro F1", "selected": selected, "configs": cv,
                   "final_config": config, "checkpoint_sha256": C.sha256_file(ckpt)}, f, indent=2)
    print(json.dumps(cv, indent=1), selected, temperature)


if __name__ == "__main__":
    main()

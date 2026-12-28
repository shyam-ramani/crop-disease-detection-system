"""Untouched test-set evaluator & validation-only temperature calibration for Tomato models.

Fits temperature T strictly on val logits. Evaluates test ONCE.
Outputs per-class CSV, confusion matrix CSV, calibration report (NLL/ECE), latency, model size, and uncertain rate.
"""

from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from PIL import Image, ImageOps
from sklearn.metrics import balanced_accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support
from torchvision import models, transforms

REPO_ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent


def build_model(arch: str, num_classes: int):
    if arch == "efficientnet_b0":
        m = models.efficientnet_b0(weights=None)
        m.classifier[1] = nn.Linear(m.classifier[1].in_features, num_classes)
        return m
    if arch == "resnet18":
        m = models.resnet18(weights=None)
        m.fc = nn.Linear(m.fc.in_features, num_classes)
        return m
    if arch == "mobilenet_v3_small":
        m = models.mobilenet_v3_small(weights=None)
        m.classifier[3] = nn.Linear(m.classifier[3].in_features, num_classes)
        return m
    raise ValueError(arch)


def ece_score(probs: np.ndarray, y: np.ndarray, bins: int = 15) -> float:
    conf = probs.max(1)
    pred = probs.argmax(1)
    acc = (pred == y).astype(np.float64)
    edges = np.linspace(0, 1, bins + 1)
    ece = 0.0
    for i in range(bins):
        mask = (conf > edges[i]) & (conf <= edges[i + 1])
        if mask.any():
            ece += abs(acc[mask].mean() - conf[mask].mean()) * mask.mean()
    return round(float(ece), 4)


def fit_temperature(logits: np.ndarray, y: np.ndarray) -> float:
    z = torch.tensor(logits, dtype=torch.float32)
    t_y = torch.tensor(y, dtype=torch.long)
    log_t = torch.zeros(1, requires_grad=True)
    opt = torch.optim.LBFGS([log_t], lr=0.1, max_iter=50)
    crit = nn.CrossEntropyLoss()

    def closure():
        opt.zero_grad()
        loss = crit(z / torch.exp(log_t).clamp(0.1, 10.0), t_y)
        loss.backward()
        return loss

    opt.step(closure)
    return round(float(torch.exp(log_t).clamp(0.1, 10.0).item()), 4)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkpoint", required=True)
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ckpt_path = Path(args.checkpoint)
    ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    classes = ckpt["classes"]
    c2i = {c: i for i, c in enumerate(classes)}
    prep = ckpt["preprocessing"]
    tf = transforms.Compose([
        transforms.Resize(prep["resize"]),
        transforms.CenterCrop(prep["crop"]),
        transforms.ToTensor(),
        transforms.Normalize(prep["mean"], prep["std"]),
    ])

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = build_model(ckpt["architecture"], len(classes)).to(device)
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    rows = list(csv.DictReader((HERE / "split_manifest.csv").open(encoding="utf-8")))

    def infer(split_rows):
        logits_all, ys = [], []
        t0 = time.perf_counter()
        with torch.no_grad():
            for r in split_rows:
                with Image.open(REPO_ROOT / r["rel_path"]) as im:
                    x = tf(ImageOps.exif_transpose(im).convert("RGB")).unsqueeze(0).to(device)
                logits_all.append(model(x).cpu().numpy()[0])
                ys.append(c2i[r["canonical_class"]])
        ms = ((time.perf_counter() - t0) * 1000.0) / max(1, len(split_rows))
        return np.array(logits_all), np.array(ys), round(ms, 2)

    val_z, val_y, _ = infer([r for r in rows if r["split"] == "val"])
    temp = fit_temperature(val_z, val_y)

    test_z, test_y, lat_ms = infer([r for r in rows if r["split"] == "test"])
    probs = torch.softmax(torch.tensor(test_z) / temp, dim=1).numpy()
    pred = probs.argmax(1)
    nll = round(float(nn.CrossEntropyLoss()(torch.tensor(test_z) / temp, torch.tensor(test_y)).item()), 4)
    ece = ece_score(probs, test_y)

    p, r, f, s = precision_recall_fscore_support(test_y, pred, labels=list(range(len(classes))), zero_division=0)
    with (out_dir / "per_class_test.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["class", "support", "precision", "recall", "f1"])
        for i, c in enumerate(classes):
            w.writerow([c, int(s[i]), round(float(p[i]), 4), round(float(r[i]), 4), round(float(f[i]), 4)])

    cm = confusion_matrix(test_y, pred, labels=list(range(len(classes))))
    with (out_dir / "confusion_test.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["true_class", *classes])
        for i, c in enumerate(classes):
            w.writerow([c, *cm[i].tolist()])

    # Provisional uncertain / needs_expert_review threshold fitted at 0.70 calibrated confidence (to be reviewed with val!)
    max_conf = probs.max(1)
    accepted = max_conf >= 0.70
    report = {
        "architecture": ckpt["architecture"],
        "checkpoint": str(ckpt_path),
        "model_size_mb": round(ckpt_path.stat().st_size / (1024 ** 2), 2),
        "temperature_fitted_on_val": temp,
        "test_photos": int(len(test_y)),
        "latency_ms_per_photo": lat_ms,
        "accuracy": round(float((pred == test_y).mean()), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(test_y, pred)), 4),
        "macro_f1": round(float(f1_score(test_y, pred, average="macro", zero_division=0)), 4),
        "calibrated_nll": nll,
        "calibrated_ece": ece,
        "accepted_share_at_0_70": round(float(accepted.mean()), 4),
        "accepted_accuracy_at_0_70": round(float((pred[accepted] == test_y[accepted]).mean()), 4) if accepted.any() else None,
        "uncertain_review_share_at_0_70": round(float((~accepted).mean()), 4),
    }
    (out_dir / "evaluation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

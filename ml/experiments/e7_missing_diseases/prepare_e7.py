"""Audit the E7 candidate datasets, then group, split and gate them.

Deterministic: the same raw files give the same manifests. Raw data is read-only.
Run: ml/.venv python -m ml.experiments.e7_missing_diseases.prepare_e7
"""

import csv
import json
import os
import random
import warnings
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import torch
from PIL import Image, ImageOps
from torchvision import models
from torchvision import transforms as T

from ml.datasets.audit.image_analyzer import compute_dhash
from ml.experiments.e7_missing_diseases import common as C

FIELDS = ["path", "dataset", "crop", "original_class", "unified_class", "sha256", "dhash",
          "width", "height", "group_id", "split", "fold", "status"]
MIN_SIDE = 224


def inspect(path: str) -> dict:
    """Hash, decode and measure one image. A failure is recorded, not hidden."""
    row = {"path": os.path.relpath(path, C.REPO_ROOT).replace("\\", "/"), "sha256": C.sha256_file(path),
           "dhash": "", "width": 0, "height": 0, "status": "ok", "_tensor": None}
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            with Image.open(path) as im:
                im.draft("RGB", (1024, 1024))
                full = im.size if im.format != "JPEG" else Image.open(path).size
                rgb = ImageOps.exif_transpose(im).convert("RGB")
        row["width"], row["height"] = full
        row["dhash"] = str(compute_dhash(rgb))
        row["_tensor"] = _EMBED_TF(rgb)
        if min(full) < MIN_SIDE:
            row["status"] = "excluded_low_resolution"
    except Exception as exc:  # any decoder error means the file is unusable
        row["status"] = f"excluded_corrupt:{type(exc).__name__}"
    return row


_EMBED_TF = T.Compose([T.Resize((224, 224)), T.ToTensor(),
                       T.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])])


def embed(tensors: list) -> np.ndarray:
    """Unit-length ImageNet features. Used only to find re-shots of one leaf."""
    device = "cuda" if torch.cuda.is_available() else "cpu"
    net = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.IMAGENET1K_V1)
    net.classifier = torch.nn.Identity()
    net.to(device).eval()
    out = []
    with torch.no_grad():
        for i in range(0, len(tensors), 32):
            out.append(net(torch.stack(tensors[i:i + 32]).to(device)).cpu())
    return torch.nn.functional.normalize(torch.cat(out), dim=1).numpy()


def connected_groups(n: int, edges) -> list:
    parent = list(range(n))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for a, b in edges:
        parent[find(int(a))] = find(int(b))
    return [find(i) for i in range(n)]


def quarantine_and_dedupe(rows: list) -> None:
    """Quarantine photos filed under two labels; keep one of same-label copies."""
    by_sha = defaultdict(list)
    for r in rows:
        if r["status"] == "ok":
            by_sha[r["sha256"]].append(r)
    for copies in by_sha.values():
        if len({r["unified_class"] for r in copies}) > 1:
            for r in copies:
                r["status"] = "quarantined_label_conflict"
        else:
            for r in sorted(copies, key=lambda x: x["path"])[1:]:
                r["status"] = "excluded_exact_duplicate"


def assign_splits(rows: list, seed: int = C.SEED) -> None:
    """Hold out whole groups first, then put the remaining groups into CV folds."""
    rng = random.Random(seed)
    groups = defaultdict(list)
    for r in rows:
        groups[r["group_id"]].append(r)
    by_class = defaultdict(list)
    for g in groups.values():
        by_class[sorted(Counter(r["unified_class"] for r in g).items(), key=lambda kv: (-kv[1], kv[0]))[0][0]].append(g)
    for cls in sorted(by_class):
        gs = sorted(by_class[cls], key=lambda g: min(r["sha256"] for r in g))
        rng.shuffle(gs)
        target = round(sum(map(len, gs)) * C.HOLDOUT_FRACTION)
        held, dev = 0, []
        for g in gs:
            if held + len(g) <= target:
                held += len(g)
                for r in g:
                    r["split"], r["fold"] = "holdout", ""
            else:
                dev.append(g)
        sizes = [0] * C.N_FOLDS
        for g in sorted(dev, key=len, reverse=True):
            k = sizes.index(min(sizes))
            sizes[k] += len(g)
            for r in g:
                r["split"], r["fold"] = "dev", k


def class_gate(rows: list, new_classes: list) -> dict:
    """Decide per class whether there is enough valid data to train and measure it."""
    out = {}
    for cls in sorted({r["unified_class"] for r in rows}):
        ok = [r for r in rows if r["unified_class"] == cls and r["status"] == "ok"]
        n, groups = len(ok), len({r["group_id"] for r in ok})
        held = sum(r["split"] == "holdout" for r in ok)
        new = cls in new_classes
        need = C.MIN_NEW_CLASS_IMAGES if new else C.MIN_SUPPORT_CLASS_IMAGES
        passed = n >= need and held >= C.MIN_HOLDOUT_IMAGES and (not new or groups >= C.MIN_NEW_CLASS_GROUPS)
        out[cls] = {"usable_images": n, "leaf_groups": groups, "holdout_images": held, "is_new_class": new,
                    "decision": "TRAINABLE_EXPERIMENTAL" if passed else "BLOCKED_INSUFFICIENT_DATA"}
    return out


def prepare(dataset: str) -> dict:
    cfg = C.DATASETS[dataset]
    root = os.path.join(C.REPO_ROOT, cfg["root"])
    files = []
    for folder, cls in cfg["classes"].items():
        d = os.path.join(root, folder)
        files += [(os.path.join(d, f), folder, cls) for f in sorted(os.listdir(d))
                  if f.lower().endswith((".jpg", ".jpeg", ".png")) and not f.startswith(".")]
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(lambda t: inspect(t[0]), files))
    for r, (_, folder, cls) in zip(rows, files):
        r.update(dataset=dataset, crop=cfg["crop"], original_class=folder, unified_class=cls,
                 group_id="", split="", fold="")
    quarantine_and_dedupe(rows)

    ok = [r for r in rows if r["status"] == "ok"]
    sim = (lambda x: x @ x.T)(embed([r["_tensor"] for r in ok]))
    iu = np.triu_indices(len(ok), 1)
    vals = sim[iu]
    conflicts = {i for a, b, v in zip(*iu, vals) if v >= C.CONFLICT_COSINE
                 and ok[a]["unified_class"] != ok[b]["unified_class"] for i in (a, b)}
    near = [(a, b) for a, b, v in zip(*iu, vals)
            if v >= C.SAME_LEAF_COSINE or bin(int(ok[a]["dhash"]) ^ int(ok[b]["dhash"])).count("1") <= 5]
    for r, g in zip(ok, connected_groups(len(ok), near)):
        r["group_id"] = f"{cfg['crop'][:3].upper()}7_{g:04d}"
    for i in conflicts:
        ok[i]["status"] = "quarantined_near_duplicate_label_conflict"
    kept = [r for r in ok if r["status"] == "ok"]
    assign_splits(kept)

    gate = class_gate(rows, cfg["new_classes"])
    trainable = any(g["is_new_class"] and g["decision"].startswith("TRAINABLE") for g in gate.values())
    os.makedirs(C.DATA_DIR, exist_ok=True)
    with open(C.manifest_path(dataset), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r["path"]))
    return {
        **{k: cfg[k] for k in ("crop", "license", "source", "geography")},
        "files_found": len(rows),
        "status_counts": dict(sorted(Counter(r["status"] for r in rows).items())),
        "largest_group": max(Counter(r["group_id"] for r in kept).values()),
        "classes": gate,
        "dataset_decision": "TRAINABLE_EXPERIMENTAL" if trainable else "BLOCKED_INSUFFICIENT_DATA",
        "manifest_sha256": C.sha256_file(C.manifest_path(dataset)),
    }


def main() -> None:
    summary = {"seed": C.SEED, "folds": C.N_FOLDS, "holdout_fraction": C.HOLDOUT_FRACTION,
               "same_leaf_cosine": C.SAME_LEAF_COSINE,
               "minimums": {"new_class_images": C.MIN_NEW_CLASS_IMAGES, "new_class_groups": C.MIN_NEW_CLASS_GROUPS,
                            "support_class_images": C.MIN_SUPPORT_CLASS_IMAGES, "holdout_images": C.MIN_HOLDOUT_IMAGES},
               "datasets": {d: prepare(d) for d in C.DATASETS}}
    with open(os.path.join(C.DATA_DIR, "e7_dataset_summary.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary["datasets"], indent=1))


if __name__ == "__main__":
    main()

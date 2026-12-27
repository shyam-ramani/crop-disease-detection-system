"""Measure a model, fit its temperature on the tuning photos, and list its errors.

Three separate steps. Only the first and the third see test photos; the temperature never does.
"""

import time
from collections import Counter, defaultdict

import numpy as np
import torch
from scipy.optimize import minimize_scalar
from sklearn.metrics import confusion_matrix, f1_score, precision_recall_fscore_support
from torch.torch_version import TorchVersion

from ml.pipeline import preprocessing
from ml.pipeline.common import PipelineError, check_keys
from ml.pipeline.training import Photos, build_model

# Engineering defaults. 0.70 is the limit that V1 and V2 already use; it was never proven to be the right one.
DEFAULTS = {"confidence_threshold": 0.70, "top_k": 3, "ece_bins": 10, "high_confidence": 0.90, "few_images": 20, "bootstrap": 1000, "extra_sets": []}


def config(given: dict = None) -> dict:
    cfg = {**DEFAULTS, **check_keys(given or {}, set(), set(DEFAULTS), "evaluation")}
    for k in ("confidence_threshold", "high_confidence"):
        if isinstance(cfg[k], bool) or not isinstance(cfg[k], (int, float)) or not 0 < cfg[k] < 1:
            raise PipelineError("invalid_config", f"evaluation.{k} must be between 0 and 1.")
    for k, low, high in (("top_k", 1, 10), ("ece_bins", 2, 100), ("few_images", 1, 1000), ("bootstrap", 0, 10_000)):
        if type(cfg[k]) is not int or not low <= cfg[k] <= high:
            raise PipelineError("invalid_config", f"evaluation.{k} must be a whole number from {low} to {high}.")
    for s in cfg["extra_sets"]:
        check_keys(s, {"name", "kind", "folder"}, set(), "extra set")
        if s["kind"] not in ("other_or_unknown_plants", "poor_photos"):
            raise PipelineError("invalid_config", "An extra set is 'other_or_unknown_plants' or 'poor_photos'.")
    return cfg


def load_model(path, device="cpu"):
    """(model, class names, architecture) from a checkpoint. Only plain data is read, never program code."""
    with torch.serialization.safe_globals([TorchVersion]):  # the V2 files hold a version number of this harmless type
        saved = torch.load(path, map_location="cpu", weights_only=True)
    model, _ = build_model(saved["arch"], len(saved["class_names"]))
    model.load_state_dict(saved["model_state_dict"])
    return model.to(device).eval(), list(saved["class_names"]), saved["arch"]


def predict(model, dataset, batch_size: int = 32, device="cpu") -> np.ndarray:
    out = []
    with torch.no_grad():
        for images, _ in torch.utils.data.DataLoader(dataset, batch_size=batch_size):
            out.append(model(images.to(device)).float().cpu().numpy())
    return np.concatenate(out)


def logits_for(model, rows, roots, classes, prep, batch_size=32, device="cpu") -> np.ndarray:
    return predict(model, Photos(rows, roots, classes, preprocessing.transform(prep)), batch_size, device)


def softmax(logits, temperature: float = 1.0) -> np.ndarray:
    z = np.asarray(logits, dtype=np.float64) / temperature
    e = np.exp(z - z.max(1, keepdims=True))
    return e / e.sum(1, keepdims=True)


def confidence_measures(logits, y, temperature: float, cfg: dict) -> dict:
    """How well the stated confidence fits the results, and what the confidence limit does."""
    p, y = softmax(logits, temperature), np.asarray(y)
    top, hit = p.max(1), p.argmax(1) == y
    bins = np.minimum((top * cfg["ece_bins"]).astype(int), cfg["ece_bins"] - 1)
    ece = sum((bins == b).mean() * abs(top[bins == b].mean() - hit[bins == b].mean()) for b in range(cfg["ece_bins"]) if (bins == b).any())
    accepted = top >= cfg["confidence_threshold"]
    share = lambda part, whole: round(float(part.sum() / whole.sum()), 4) if whole.sum() else None  # noqa: E731
    return {"temperature": round(float(temperature), 4), "ece": round(float(ece), 4),
            "brier": round(float(((p - np.eye(p.shape[1])[y]) ** 2).sum(1).mean()), 4),
            "nll": round(float(-np.log(np.maximum(p[np.arange(len(y)), y], 1e-12)).mean()), 4),
            "confidence": {"mean": round(float(top.mean()), 4), "median": round(float(np.median(top)), 4), "lowest": round(float(top.min()), 4),
                           "histogram_10_bins": np.histogram(top, 10, (0, 1))[0].tolist()},
            "limit": cfg["confidence_threshold"], "accepted": int(accepted.sum()), "accepted_wrong": int((accepted & ~hit).sum()),
            "rejected_correct": int((~accepted & hit).sum()), "false_acceptance_rate": share(accepted & ~hit, ~hit),
            "false_rejection_rate": share(~accepted & hit, hit), "error_rate_among_accepted": share(accepted & ~hit, accepted)}


def classification(logits, y, classes: list, cfg: dict, groups=None) -> dict:
    """Overall and per-class results. A class without test photos has no score, and is not hidden in an average."""
    y, pred = np.asarray(y), np.asarray(logits).argmax(1)
    if not len(y):
        raise PipelineError("no_test_photos", "There is nothing to measure.")
    labels = list(range(len(classes)))
    p, r, f, n = precision_recall_fscore_support(y, pred, labels=labels, average=None, zero_division=0)
    present = [i for i in labels if n[i]]
    order = np.argsort(-np.asarray(logits), axis=1)[:, :cfg["top_k"]]
    out = {"images": len(y), "accuracy": round(float((y == pred).mean()), 4), "balanced_accuracy": round(float(np.mean([r[i] for i in present])), 4),
           "macro_precision": round(float(np.mean([p[i] for i in present])), 4), "macro_recall": round(float(np.mean([r[i] for i in present])), 4),
           "macro_f1": round(float(np.mean([f[i] for i in present])), 4), "weighted_f1": round(float((f * n).sum() / n.sum()), 4),
           f"top_{cfg['top_k']}_accuracy": round(float((order == y[:, None]).any(1).mean()), 4),
           "classes_measured": len(present), "classes_without_test_photos": [classes[i] for i in labels if not n[i]],
           "lowest_class_recall": round(float(min(r[i] for i in present)), 4),
           "per_class": {c: {"images": int(n[i]), "precision": round(float(p[i]), 4), "recall": round(float(r[i]), 4), "f1": round(float(f[i]), 4),
                             "enough_images": bool(n[i] >= cfg["few_images"])} if n[i] else {"images": 0, "result": "NO_TEST_PHOTOS"}
                         for i, c in enumerate(classes)},
           "confusion_matrix": {"rows": "true class", "columns": "predicted class", "classes": classes,
                                "counts": confusion_matrix(y, pred, labels=labels).tolist()}}
    if groups is not None and cfg["bootstrap"]:  # whole groups are drawn, because photos in a group are not independent
        ids = np.asarray(groups)
        members = [np.flatnonzero(ids == g) for g in np.unique(ids)]
        rng, scores = np.random.default_rng(0), []
        for _ in range(cfg["bootstrap"]):
            k = np.concatenate([members[j] for j in rng.integers(0, len(members), len(members))])
            scores.append(f1_score(y[k], pred[k], average="macro", labels=present, zero_division=0))
        out["macro_f1_95_percent_interval"] = [round(float(v), 4) for v in np.percentile(scores, [2.5, 97.5])]
        out["independent_groups"] = len(members)
    return out


def fit_temperature(val_logits, val_y) -> float:
    """One number that makes the model more or less sure. Fitted on tuning photos; it never changes which class wins."""
    y = np.asarray(val_y)

    def nll(log_t):
        p = softmax(val_logits, float(np.exp(log_t)))
        return -np.log(np.maximum(p[np.arange(len(y)), y], 1e-12)).mean()
    return round(float(np.exp(minimize_scalar(nll, bounds=(np.log(0.05), np.log(20)), method="bounded").x)), 4)


def errors(rows: list, logits, y, classes: list, temperature: float, cfg: dict, references_permitted: set) -> dict:
    """Where the model fails. A photo is named only if its source allows it."""
    p, y = softmax(logits, temperature), np.asarray(y)
    pred, top = p.argmax(1), p.max(1)
    wrong = pred != y
    c = np.array(classes)

    def part(values):
        table = defaultdict(list)
        for i, v in enumerate(values):
            table[v].append(i)
        return {str(k): {"images": len(i), "accuracy": round(float((~wrong[i]).mean()), 4), "enough_images": len(i) >= cfg["few_images"]}
                for k, i in sorted(table.items())}

    def by_column(name):
        return part([r[name] or "not_recorded" for r in rows]) if any(r[name] for r in rows) else "NOT_RECORDED"

    def show(i):
        r = rows[i]
        return {"photo": f"{r['source_id']}/{r['path']}" if r["source_id"] in references_permitted else f"checksum {r['sha256'][:12]}",
                "true": classes[y[i]], "predicted": classes[pred[i]], "confidence": round(float(top[i]), 4)}

    f1 = f1_score(y, pred, labels=range(len(classes)), average=None, zero_division=0)
    sure = [i for i in np.argsort(-top) if wrong[i] and top[i] >= cfg["high_confidence"]]
    sources = defaultdict(set)
    for r in rows:
        sources[r["class_name"]].add(r["source_id"])
    poor = ["possible_blur", "very_small", "almost_one_colour", "unusual_shape"]
    return {"errors": int(wrong.sum()), "images": len(y),
            "confused_pairs": [{"true": a, "predicted": b, "count": n} for (a, b), n in Counter(zip(c[y[wrong]].tolist(), c[pred[wrong]].tolist())).most_common(20)],
            "missed_by_class": dict(Counter(c[y[wrong]].tolist())), "wrongly_named_as_class": dict(Counter(c[pred[wrong]].tolist())),
            "weakest_classes": [{"class": classes[i], "f1": round(float(f1[i]), 4), "images": int((y == i).sum())}
                                for i in sorted((i for i in range(len(classes)) if (y == i).any()), key=lambda i: f1[i])[:3]],
            "below_confidence_limit": {"images": int((top < cfg["confidence_threshold"]).sum()), "wrong": int((wrong & (top < cfg["confidence_threshold"])).sum())},
            "confident_errors": {"limit": cfg["high_confidence"], "count": len(sure), "examples": [show(i) for i in sure[:20]]},
            "by_source": part([r["source_id"] for r in rows]),
            "by_photo_quality": part(["poor_photo_warning" if any(f in r["flags"].split(";") for f in poor) else "no_warning" for r in rows]),
            "by_device": by_column("device"), "by_background": by_column("background"),
            "classes_from_one_source_only": sorted(k for k, v in sources.items() if len(v) == 1) if len({r["source_id"] for r in rows}) > 1 else [],
            "note": "If a class comes from one source only, the model may have learned the source and not the disease."}


def extra_set(model, name: str, kind: str, paths: list, prep: dict, temperature: float, limit: float, device="cpu") -> dict:
    """Photos that the model should not be sure about: how often is it sure? They have no disease label."""
    if not paths:
        raise PipelineError("no_test_photos", f"The extra set '{name}' has no photos.")
    tfm = preprocessing.transform(prep)

    class Unlabelled(torch.utils.data.Dataset):
        def __len__(self):
            return len(paths)

        def __getitem__(self, i):
            return tfm(preprocessing.load_rgb_exif(str(paths[i]))), 0
    top = softmax(predict(model, Unlabelled(), device=device), temperature).max(1)
    return {"name": name, "kind": kind, "images": len(top), "accepted": int((top >= limit).sum()), "accepted_share": round(float((top >= limit).mean()), 4)}


def cost(model, prep: dict, path, runs: int = 30) -> dict:
    """Time for one picture on the processor, and size. Comparable only on the same computer."""
    side = prep.get("crop_size") or prep["size"]
    model, x, times = model.cpu().eval(), torch.zeros(1, 3, side, side), []
    with torch.no_grad():
        for i in range(runs + 5):
            start = time.perf_counter()
            model(x)
            if i >= 5:
                times.append((time.perf_counter() - start) * 1000)
    tensors = [*model.parameters(), *model.buffers()]
    return {"device": "cpu", "median_ms": round(float(np.median(times)), 1), "p95_ms": round(float(np.percentile(times, 95)), 1),
            "threads": torch.get_num_threads(), "checkpoint_mb": round(path.stat().st_size / 1e6, 2), "parameters": sum(p.numel() for p in model.parameters()),
            "weights_in_memory_mb": round(sum(t.numel() * t.element_size() for t in tensors) / 1e6, 2)}

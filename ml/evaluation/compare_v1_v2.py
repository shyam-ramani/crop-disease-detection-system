"""Compare the deployed V1 and V2 inference paths on the same held-out photos.

Read-only: uses the service's own managers, trains nothing and changes no threshold.
Needs the local datasets listed in the split manifests, so it is a script and not a test.

    ai-service\\venv\\Scripts\\python.exe ml\\evaluation\\compare_v1_v2.py

Most of V2's (E1) test photos were in V1's training split. Results are therefore given
for "all" E1 test photos and for "unseen": photos in the test split of both models.
"""

import argparse
import csv
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path[:0] = [os.path.join(_REPO_ROOT, "ai-service"), _REPO_ROOT]

CROPS = ("cotton", "groundnut")
SAMPLE_SEED = 42


def _rows(*parts):
    with open(os.path.join(_REPO_ROOT, *parts), "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _abs(rel):
    return os.path.join(_REPO_ROOT, *rel.split("\\"))


def load_samples(other_crop_count):
    samples = []
    for crop in CROPS:
        v1_split = {
            r["sha256"]: r["split"]
            for r in _rows("ml", "datasets", "processed", crop, "metadata.csv")
            if r["is_augmented"].lower() != "true"
        }
        for r in _rows("ml", "experiments", "e1", "data", crop, "metadata.csv"):
            if r["split"] == "test":
                samples.append({
                    "path": _abs(r["original_image_path"]), "crop": crop, "label": r["unified_class"],
                    "unseen": v1_split.get(r["sha256"]) == "test",
                })
    other = [r for r in _rows("ml", "experiments", "e5b2", "data", "gate_manifest.csv")
             if r["split"] == "test" and r["gate_class"] == "other_crop_leaf"]
    picks = np.random.default_rng(SAMPLE_SEED).choice(len(other), min(other_crop_count, len(other)), replace=False)
    for n, i in enumerate(sorted(picks)):
        samples.append({"path": _abs(other[i]["image_path"]), "crop": CROPS[n % 2], "label": None, "unseen": False})
    return samples


_state = {}
_captured = threading.local()


def _capture(_module, _inputs, output):
    _captured.logits = output.detach().squeeze(0).numpy()


def _init():
    import torch

    torch.set_num_threads(2)
    from app.core.config import settings
    from app.services.model_manager import ModelManager
    from app.services.reliability_manager import ReliabilityManager

    _state["v1"] = ModelManager("cpu")
    _state["v1"].load_all()
    _state["v2"] = ReliabilityManager(
        settings.reliability_artifacts_dir, settings.reliability_gate_config_relpath, "cpu"
    )
    _state["v2"].load_all()
    if _state["v1"].errors or not _state["v2"].ready:
        raise RuntimeError("Trained V1 and V2 artifacts are required.")
    for crop in CROPS:
        _state["v1"].get_predictor(crop).model.classifier.register_forward_hook(_capture)
        _state["v2"].disease_models[crop].classifier.register_forward_hook(_capture)


def _evaluate(sample):
    from app.utils.image_validation import decode_rgb

    with open(sample["path"], "rb") as f:
        rgb, _ = decode_rgb(f.read())
    crop = sample["crop"]
    predictor, v2 = _state["v1"].get_predictor(crop), _state["v2"]
    v1 = predictor.predict(rgb)
    v1_logits, _captured.logits = _captured.logits, None
    if v1["predicted_class"] != predictor.class_names[int(v1_logits.argmax())]:
        raise RuntimeError("V1 logits disagree with the service prediction.")
    small = v2._shared_resize(rgb)
    response = v2.predict(small, crop)
    if _captured.logits is None:  # rejected before the disease model ran
        v2._disease_and_ood_forward(small, crop)
    v2_logits, _captured.logits = _captured.logits, None
    return {
        **sample,
        "v1_logits": v1_logits.tolist(),
        "v2_logits": v2_logits.tolist(),
        "v1_low": v1["low_confidence"],
        "v2_status": response["gate_status"],
        "v2_low": bool(response["disease_prediction"] and response["disease_prediction"]["low_confidence"]),
    }


def softmax(logits, temperature):
    z = np.asarray(logits, dtype=np.float64) / temperature
    z = np.exp(z - z.max(axis=1, keepdims=True))
    return z / z.sum(axis=1, keepdims=True)


def ece(probs, y, bins=10):
    conf, hit = probs.max(axis=1), probs.argmax(axis=1) == y
    which = np.minimum((conf * bins).astype(int), bins - 1)
    return float(sum((which == b).mean() * abs(hit[which == b].mean() - conf[which == b].mean())
                     for b in range(bins) if (which == b).any()))


def classification_metrics(logits, y, temperature, names):
    raw, cal = softmax(logits, 1.0), softmax(logits, temperature)
    pred = cal.argmax(axis=1)
    per_class, exact = {}, []
    for i, name in enumerate(names):
        tp, support, predicted = int(((pred == i) & (y == i)).sum()), int((y == i).sum()), int((pred == i).sum())
        p, r = tp / predicted if predicted else 0.0, tp / support if support else 0.0
        f1 = 2 * p * r / (p + r) if p + r else 0.0
        if support:
            exact.append((p, r, f1))
        one_vs_rest = (y == i).astype(float)
        per_class[name] = {
            "support": support, "precision": round(p, 4), "recall": round(r, 4),
            "f1": round(f1, 4),
            "calibration_gap": round(float(cal[:, i].mean() - one_vs_rest.mean()), 4),
        }
    macro_p, macro_r, macro_f1 = np.mean(exact, axis=0)
    onehot = np.eye(len(names))[y]
    conf, bin_of = cal.max(axis=1), np.minimum((cal.max(axis=1) * 10).astype(int), 9)
    return {
        "n": len(y),
        "accuracy": round(float((pred == y).mean()), 4),
        "macro_precision": round(float(macro_p), 4),
        "macro_recall": round(float(macro_r), 4),
        "macro_f1": round(float(macro_f1), 4),
        "ece_raw": round(ece(raw, y), 4), "ece_calibrated": round(ece(cal, y), 4),
        "brier_raw": round(float(((raw - onehot) ** 2).sum(axis=1).mean()), 4),
        "brier_calibrated": round(float(((cal - onehot) ** 2).sum(axis=1).mean()), 4),
        "per_class": per_class,
        "reliability_bins": [
            {"bin": f"{b / 10:.1f}-{(b + 1) / 10:.1f}", "n": int((bin_of == b).sum()),
             "mean_confidence": round(float(conf[bin_of == b].mean()), 4),
             "accuracy": round(float((pred == y)[bin_of == b].mean()), 4)}
            for b in range(10) if (bin_of == b).any()
        ],
    }


def summarise(rows, crop, names, v1_t, v2_t):
    y = np.array([names.index(r["label"]) for r in rows])
    v1, v2 = np.array([r["v1_logits"] for r in rows]), np.array([r["v2_logits"] for r in rows])
    accepted = np.array([r["v2_status"] == "ACCEPTED" for r in rows])
    v1_low, v2_low = np.array([r["v1_low"] for r in rows]), np.array([r["v2_low"] for r in rows])
    v1_ok, v2_ok = v1.argmax(axis=1) == y, v2.argmax(axis=1) == y
    statuses = [r["v2_status"] for r in rows]
    return {
        "v1_model": classification_metrics(v1, y, v1_t, names),
        "v2_model": classification_metrics(v2, y, v2_t, names),
        "v2_pipeline": {
            "status_counts": {s: statuses.count(s) for s in sorted(set(statuses))},
            "coverage": round(float(accepted.mean()), 4),
            "accuracy_when_accepted": round(float(v2_ok[accepted].mean()), 4),
            "accuracy_when_rejected": round(float(v2_ok[~accepted].mean()), 4) if (~accepted).any() else None,
        },
        "low_confidence": {
            "v1_flagged": int(v1_low.sum()), "v1_errors": int((~v1_ok).sum()),
            "v1_errors_flagged": int((v1_low & ~v1_ok).sum()),
            "v2_flagged": int(v2_low.sum()), "v2_accepted_errors": int((accepted & ~v2_ok).sum()),
            "v2_accepted_errors_flagged": int((v2_low & ~v2_ok).sum()),
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--workers", type=int, default=5,
                        help="threads; models are shared, so memory use stays near 1 GB")
    parser.add_argument("--other-crop", type=int, default=200, help="number of unsupported-crop photos to sample")
    parser.add_argument("--output", default=os.path.join(_REPO_ROOT, "ml", "evaluation", "v1_v2_comparison.json"))
    parser.add_argument("--shard", help="evaluate only part I of N, given as I/N, to check a setup quickly")
    args = parser.parse_args()

    samples = load_samples(args.other_crop)
    if args.shard:
        part, total = map(int, args.shard.split("/"))
        samples = samples[part::total]
    missing = [s["path"] for s in samples if not os.path.isfile(s["path"])]
    if missing:
        sys.exit(f"BLOCKED: {len(missing)} of {len(samples)} evaluation photos are missing, e.g. {missing[0]}")

    t0 = time.time()
    _init()
    with ThreadPoolExecutor(args.workers) as pool:
        rows = list(pool.map(_evaluate, samples))

    report = {"device": "cpu", "sample_seed": SAMPLE_SEED, "crops": {}}
    for crop in CROPS:
        predictor, cfg = _state["v1"].get_predictor(crop), _state["v2"].disease_cfgs[crop]
        if predictor.class_names != cfg["class_names"]:
            raise RuntimeError("V1 and V2 class orders differ.")
        mine = [r for r in rows if r["crop"] == crop and r["label"]]
        report["crops"][crop] = {
            name: summarise(subset, crop, predictor.class_names, predictor.temperature, cfg["temperature"])
            for name, subset in (("all", mine), ("unseen", [r for r in mine if r["unseen"]]))
        }
    other = [r for r in rows if r["label"] is None]
    statuses = [r["v2_status"] for r in other]
    report["unsupported_crop"] = {
        "n": len(other),
        "v1_labelled_without_low_confidence_flag": sum(not r["v1_low"] for r in other),
        "v2_status_counts": {s: statuses.count(s) for s in sorted(set(statuses))},
    }
    with open(args.output, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(report, indent=2) + "\n")

    for crop, parts in report["crops"].items():
        for name, part in parts.items():
            for key in ("v1_model", "v2_model"):
                print(crop, name, key, {k: v for k, v in part[key].items() if k not in ("per_class", "reliability_bins")})
            print(crop, name, part["v2_pipeline"], part["low_confidence"])
    print("unsupported_crop", report["unsupported_crop"])
    print(f"{len(rows)} photos in {time.time() - t0:.0f}s -> {args.output}")


if __name__ == "__main__":
    main()

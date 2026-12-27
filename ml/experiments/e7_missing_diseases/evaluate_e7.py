"""Score the E7 candidate once on the holdout, then on photos it was not built for.

Run: ml/.venv python -m ml.experiments.e7_missing_diseases.evaluate_e7
"""

import csv
import json
import os
import random
import time
from collections import Counter

import numpy as np
import torch
from sklearn.metrics import balanced_accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support

from ml.experiments.e1.train_e1 import E1_DATA_DIR
from ml.experiments.e7_missing_diseases import common as C
from ml.experiments.e7_missing_diseases import predict_e7 as P
from ml.experiments.e7_missing_diseases import train_e7 as T

N_BOOT = 2000


def softmax(z, t):
    z = z / t
    e = np.exp(z - z.max(1, keepdims=True))
    return e / e.sum(1, keepdims=True)


def ece(probs, y, bins=10):
    conf, hit = probs.max(1), probs.argmax(1) == y
    which = np.minimum((conf * bins).astype(int), bins - 1)
    return float(sum((which == b).mean() * abs(conf[which == b].mean() - hit[which == b].mean())
                     for b in range(bins) if (which == b).any()))


def report(y, pred, classes, groups=None):
    labels = list(range(len(classes)))
    p, r, f, n = precision_recall_fscore_support(y, pred, labels=labels, zero_division=0)
    out = {"images": len(y), "macro_f1": round(f1_score(y, pred, average="macro"), 4),
           "balanced_accuracy": round(balanced_accuracy_score(y, pred), 4), "accuracy": round(float((y == pred).mean()), 4),
           "per_class": {c: {"precision": round(p[i], 4), "recall": round(r[i], 4), "f1": round(f[i], 4), "images": int(n[i])}
                         for i, c in enumerate(classes)},
           "confusion_matrix": confusion_matrix(y, pred, labels=labels).tolist()}
    if groups is not None:  # resample whole leaf groups, not single photos
        rng, ids = np.random.default_rng(C.SEED), np.array(groups)
        members = [np.where(ids == g)[0] for g in sorted(set(groups))]
        s = []
        for _ in range(N_BOOT):
            k = np.concatenate([members[j] for j in rng.integers(0, len(members), len(members))])
            s.append(f1_score(y[k], pred[k], average="macro", labels=labels, zero_division=0))
        out["macro_f1_95ci"] = [round(v, 4) for v in np.percentile(s, [2.5, 97.5])]
    return out


def unit(x):
    return x / np.linalg.norm(x, axis=1, keepdims=True)


def cached(paths):
    from torchvision.transforms import functional as TF
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as pool:
        return list(pool.map(lambda p: (TF.resize(T.load_rgb_exif(p), 256), 0), paths))


def absolute(p):
    return os.path.join(C.REPO_ROOT, *p.replace("\\", "/").split("/"))


def sample(paths, n):
    paths = sorted(p for p in set(paths) if os.path.isfile(absolute(p)))
    return [absolute(p) for p in random.Random(C.SEED).sample(paths, min(n, len(paths)))]


def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def latency(net, device, runs=40):
    x, net = torch.randn(1, 3, 224, 224, device=device), net.to(device)
    t = []
    with torch.no_grad():
        for i in range(runs + 5):
            t0 = time.perf_counter()
            net(x)
            if device == "cuda":
                torch.cuda.synchronize()
            if i >= 5:
                t.append((time.perf_counter() - t0) * 1000)
    return {"median_ms": round(float(np.median(t)), 1), "p95_ms": round(float(np.percentile(t, 95)), 1)}


def main():
    with open(os.path.join(C.OUT_DIR, "cv_results.json"), encoding="utf-8") as f:
        cv = json.load(f)
    cfg = cv["final_config"]
    rel = f"ml/models/experimental/{T.MODEL_ID}.pt"
    entry = {"model_id": T.MODEL_ID, "checkpoint": rel, "checkpoint_sha256": cv["checkpoint_sha256"],
             "class_map": {str(i): c for i, c in enumerate(cfg["class_names"])}}
    device = "cuda" if torch.cuda.is_available() else "cpu"
    net, classes = P.load_model(entry, device)
    temp = cfg["temperature"]

    dev_rows, _, _ = T.load_rows("dev")
    hold_rows, _, manifest_sha = T.load_rows("holdout")
    assert manifest_sha == cfg["manifest_sha256"], "The manifest changed after training."
    dev, hold = T.load_cached(dev_rows, classes), T.load_cached(hold_rows, classes)
    y_dev, y = np.array([t for _, t in dev]), np.array([t for _, t in hold])

    f_dev = unit(T.frozen_features(dev))
    sim = f_dev @ f_dev.T
    g = np.array([r["group_id"] for r in dev_rows])
    sim[g[:, None] == g[None, :]] = -1  # compare each leaf with other leaves only
    max_distance = float(np.percentile(1 - sim.max(1), 95))
    ref = os.path.join(C.CKPT_DIR, f"{T.MODEL_ID}-novelty.npz")
    np.savez(ref, features=f_dev)

    def run(items):
        probs = softmax(T.logits_of(net, items), temp)
        dist = 1 - (unit(T.frozen_features(items)) @ f_dev.T).max(1)
        return probs, [P.decide(p, classes, d, max_distance) for p, d in zip(probs, dist)]

    probs, decisions = run(hold)
    groups = [r["group_id"] for r in hold_rows]
    result = report(y, probs.argmax(1), classes, groups)
    answered = np.array([d["predicted_class"] is not None for d in decisions])
    result["after_abstention"] = {"answered": int(answered.sum()), "answered_fraction": round(float(answered.mean()), 4),
                                  "accuracy_when_answered": round(float((probs.argmax(1) == y)[answered].mean()), 4)}
    result["ece_10_bins"] = round(ece(probs, y), 4)
    base = T.probe().fit(T.frozen_features(dev), y_dev).predict(T.frozen_features(hold))
    baseline = report(y, base, classes, groups)

    # Indian photos from the existing V1/V2 test split. E7 never saw this source.
    e1 = [r for r in read(os.path.join(E1_DATA_DIR, "groundnut", "metadata.csv")) if r["split"] == "test"]
    shared = [r for r in e1 if r["unified_class"] in classes]
    ip, idec = run(cached([absolute(r["original_image_path"]) for r in shared]))
    iy = np.array([classes.index(r["unified_class"]) for r in shared])
    present = [i for i in range(len(classes)) if (iy == i).any()]
    ext = {"images": len(iy), "macro_f1_shared_classes": round(f1_score(iy, ip.argmax(1), average="macro", labels=present), 4),
           "recall": {classes[i]: round(float((ip.argmax(1)[iy == i] == i).mean()), 4) for i in present},
           "called_web_blotch": int((ip.argmax(1) == classes.index("web_blotch")).sum()),
           "called_web_blotch_after_abstention": sum(d["predicted_class"] == "web_blotch" for d in idec),
           "answered_fraction": round(float(np.mean([d["predicted_class"] is not None for d in idec])), 4)}

    kenya = read(C.manifest_path(T.DATASET))
    probes = {"rosette_kenya_not_trained": sample([r["path"] for r in kenya if r["unified_class"] == "rosette_virus" and r["status"] == "ok"], 100),
              "indian_groundnut_other_classes": sample([r["original_image_path"] for r in e1 if r["unified_class"] not in classes], 100),
              "other_crops": sample([r["image_path"] for r in read(os.path.join(C.REPO_ROOT, "ml/experiments/e5/data/unsupported_crop_manifest.csv"))], 100),
              "non_plant": sample([r["verified_path"] for r in read(os.path.join(C.REPO_ROOT, "ml/experiments/e5b2/data/non_plant_manifest.csv")) if r["split"] == "test"], 100)}
    unseen = {}
    for name, paths in probes.items():
        if paths:
            _, d = run(cached(paths))
            unseen[name] = {"images": len(paths), "wrongly_given_a_name": sum(x["predicted_class"] is not None for x in d),
                            "statuses": dict(Counter(x["status"] for x in d))}

    speed = {"cpu": latency(net, "cpu"), "cpu_threads": torch.get_num_threads()}
    if torch.cuda.is_available():
        speed["gpu"] = {**latency(net, "cuda"), "name": torch.cuda.get_device_name(0)}
    size = os.path.getsize(absolute(rel))
    full = {"model_id": T.MODEL_ID, "classes": classes, "holdout": result, "baseline_linear_probe_holdout": baseline,
            "indian_external_test": ext, "unseen_inputs_without_crop_gate": unseen, "latency_forward_pass_only": speed,
            "checkpoint_bytes": size, "novelty_max_distance": round(max_distance, 4)}
    with open(os.path.join(C.OUT_DIR, "evaluation.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(full, f, indent=2)

    entry.update({
        "crop": "groundnut", "version": "0.1.0", "architecture": "efficientnet_b0", "temperature": temp,
        "dataset": T.DATASET, "dataset_manifest_sha256": manifest_sha, "training_config": cfg["config_name"],
        "novelty": {"reference": f"ml/models/experimental/{T.MODEL_ID}-novelty.npz", "reference_sha256": C.sha256_file(ref),
                    "max_distance": max_distance},
        "evaluation": "ml/experiments/e7_missing_diseases/outputs/evaluation.json",
        "new_classes": ["web_blotch"], "supported_region": "Kenya photos only",
        "geographic_domain": "Kenya", "approved_for_india": False, "production_selectable": False,
        "not_approved_reasons": [
            "Web blotch is not in the list of diseases reported from India", "Trained only on photos from Kenya",
            "Failed on Indian groundnut photos in our own test", "No plant pathologist has checked the photo labels",
            "No field test in Gujarat"],
        "not_supported": ["India", "groundnut rosette", "Alternaria", "nutrient shortage", "any cotton disease"],
        "status": "experimental", "approval": {"state": "not_approved", "approved_by": None, "approved_on": None},
    })
    with open(P.REGISTRY_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"registry": "experimental", "note": "Never read by the AI service. Listing here is not approval.",
                   "auto_promotion": False, "models": [entry]}, f, indent=2)
        f.write("\n")
    print(json.dumps(full, indent=1))


if __name__ == "__main__":
    main()

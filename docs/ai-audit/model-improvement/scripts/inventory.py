"""List every model file and every photo collection with checksums and counts. Read only.

    ml/.venv/Scripts/python.exe docs/ai-audit/model-improvement/scripts/inventory.py            files, checksums, counts
    ml/.venv/Scripts/python.exe docs/ai-audit/model-improvement/scripts/inventory.py speed      time and memory of V1, V3 X2 and the V2 crop check
"""

import csv
import glob
import hashlib
import json
import os
import sys
import time
from collections import Counter, defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
METRICS = os.path.join(HERE, "..", "metrics")
sys.path.insert(0, ROOT)


def sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def write(name, lines):
    with open(os.path.join(METRICS, name), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(lines[0]))
        w.writeheader()
        w.writerows(lines)


def model_files():
    import torch
    from torch.torch_version import TorchVersion
    lines = []
    paths = [p for folder in ("ml/models", "ml/experiments", "ml/v3_candidate") for p in glob.glob(os.path.join(ROOT, folder, "**", "*.pt"), recursive=True)]
    for p in sorted(paths):
        with torch.serialization.safe_globals([TorchVersion]):
            c = torch.load(p, map_location="cpu", weights_only=True)
        state = c.get("model_state_dict", {})
        lines.append({"file": os.path.relpath(p, ROOT).replace("\\", "/"), "architecture": c.get("arch", "not stored"), "classes": len(c.get("class_names", [])),
                      "million_parameters": round(sum(v.numel() for k, v in state.items() if "running" not in k and "num_batches" not in k) / 1e6, 2),
                      "megabytes": round(os.path.getsize(p) / 1e6, 1), "sha256": sha(p), "class_names": " ".join(map(str, c.get("class_names", [])))})
    write("models.csv", lines)
    return len(lines)


def photo_counts():
    with open(os.path.join(ROOT, "ml", "v3_candidate", "data", "dataset_manifest.csv"), encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    count = defaultdict(Counter)
    for r in rows:
        k = count[r["source"], r["crop"], r["label"]]
        k["photos"] += 1
        k[f"v1_{r['old_split']}" if r["old_split"] in ("train", "val", "test") and r["source"].startswith(("mendeley_", "groundnut_mendeley")) else "v1_not_used"] += 1
        k[f"v3_{r['split']}"] += 1
    columns = ["photos", "v1_train", "v1_val", "v1_test", "v1_not_used", *(f"v3_{s}" for s in ("train", "val", "test_seen_source", "holdout_new_source", "external_test", "unknown_test",
               "two_condition_test", "other_crop_test", "non_leaf_test", "not_used", "review"))]
    write("photos_by_source_and_class.csv", [{"source": s, "crop": c, "label": lab, **{k: v[k] for k in columns}} for (s, c, lab), v in sorted(count.items())])
    by = defaultdict(list)
    for r in rows:
        by[r["source"]].append(r)
    write("photos_by_source.csv", [{"source": s, "crop": v[0]["crop"], "photos": len(v), "formats": " ".join(f"{k}:{n}" for k, n in Counter(r["format"] for r in v).most_common()),
                                    "most_common_size": Counter(f"{r['width']}x{r['height']}" for r in v).most_common(1)[0][0], "different_sizes": len({(r["width"], r["height"]) for r in v}),
                                    "exact_copies": len(v) - len({r["sha256"] for r in v}), "same_photo_two_labels": sum(r["reason"] == "same_photo_has_two_labels" for r in v),
                                    "version": v[0]["dataset_version"], "licence": " | ".join(sorted({r["licence"] for r in v})), "licence_state": " | ".join(sorted({r["licence_state"] for r in v}))} for s, v in sorted(by.items())])
    return len(rows)


def speed():
    import torch
    sys.path.insert(0, os.path.join(ROOT, "ai-service"))
    from app.services.reliability_manager import _build_mobilenet_v3_small
    from ml.pipeline.evaluation import load_model
    files = {"V1 cotton": "ml/models/cotton_efficientnet_b0_best.pt", "V1 groundnut": "ml/models/groundnut_efficientnet_b0_best.pt", "V3 X2 (one model for both crops)": "ml/v3_candidate/checkpoints/v3_x2_best.pt",
             "ResNet18 cotton (unused)": "ml/models/cotton_resnet18_best.pt", "V2 crop check": "ml/experiments/e5b2/inference_artifacts/checkpoints/mobilenet_v3_small_gate_weighted_best.pt"}
    out, x = {}, torch.from_numpy(np.random.default_rng(0).normal(size=(1, 3, 224, 224)).astype(np.float32))
    for name, path in files.items():
        res = {"megabytes": round(os.path.getsize(os.path.join(ROOT, path)) / 1e6, 1)}
        for device in ("cpu", "cuda") if torch.cuda.is_available() else ("cpu",):
            if name == "V2 crop check":  # its file does not store the architecture, so the service's own builder is used
                saved = torch.load(os.path.join(ROOT, path), map_location="cpu", weights_only=True)
                model = _build_mobilenet_v3_small(len(saved["class_names"]))
                model.load_state_dict(saved["model_state_dict"])
                model = model.to(device).eval()
            else:
                model = load_model(os.path.join(ROOT, path), device)[0]
            if device == "cuda":
                torch.cuda.reset_peak_memory_stats()
            y, times = x.to(device), []
            with torch.no_grad():
                for _ in range(60):
                    t = time.perf_counter()
                    model(y).cpu()
                    times.append(1000 * (time.perf_counter() - t))
            res[f"{device}_ms_median"], res[f"{device}_ms_p95"] = round(float(np.median(times[10:])), 1), round(float(np.quantile(times[10:], 0.95)), 1)
            if device == "cuda":
                res["graphics_memory_peak_mb"] = round(torch.cuda.max_memory_allocated() / 1e6, 1)
            del model
        out[name] = res
    with open(os.path.join(METRICS, "speed.json"), "w", encoding="utf-8") as f:
        json.dump({"what": "Only the calculation of the model, one photo at a time. Reading and resizing the photo is not included.", "threads": torch.get_num_threads(), "models": out}, f, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    if sys.argv[1:] == ["speed"]:
        speed()
    else:
        print(model_files(), "model files,", photo_counts(), "photos")

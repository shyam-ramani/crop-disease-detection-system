"""Run both V1 models once on every photo of a part and keep the raw scores, so that rules can be compared without new runs.

    ml\\.venv\\Scripts\\python.exe -m ml.experiments.e9_prediction_quality.collect <part> <output folder>

Parts: val, test, new, strange, train. It changes no model, no limit and no setting. The crop check of V2 is only measured here, it is not switched on.
Labels are those of the publishers, not of an expert. Nothing here comes from Gujarat.
"""

import io
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import torch
from PIL import Image, ImageOps
from torchvision import transforms

from ml.experiments.e8_advanced_analysis.photos import CROPS, ROOT, fitting_photos, full_path, photo_sets, rows

sys.path.insert(0, os.path.join(ROOT, "ai-service"))
from app.core.config import Settings  # noqa: E402
from app.services.quality import compute_224_quality_metrics_numpy  # noqa: E402
from app.services.reliability_manager import ReliabilityManager  # noqa: E402
from ml.inference import load_cotton_predictor, load_groundnut_predictor  # noqa: E402

WAYS = ("live", "as in training", "centre crop")


def photos(part):
    """(group, true crop or None, label or None, path)"""
    if part == "val":
        return [("tuning photos", c, label, p) for c, label, p in fitting_photos("val")]
    if part == "train":
        return [("training photos", c, r["unified_class"], r["processed_image_path"]) for c in CROPS
                for r in rows("ml", "datasets", "processed", c, "metadata.csv") if r["split"] == "train" and r["is_augmented"].lower() != "true"]
    sets = photo_sets()
    if part == "test":
        return [("known sources", c, label, p) for g, c, label, p in sets if g.startswith("same sources")]
    if part == "new":
        return [(g, c, label, p) for g, c, label, p in sets if g in ("new source, known disease", "new source, unknown disease")]
    tomato = [("tomato", None, None, r["image_path"]) for r in rows("ml", "experiments", "e5b2", "data", "gate_manifest.csv")
              if r["split"] == "test" and r["gate_class"] == "other_crop_leaf" and "tomato" in r["image_path"].lower()]
    folder = os.path.join("ml", "datasets", "raw", "non_leaf", "wikimedia_commons")
    things = [("no crop leaf", None, None, os.path.join(folder, f)) for f in sorted(os.listdir(os.path.join(ROOT, folder))) if f.endswith(".jpg")]
    return tomato + [("other crops", None, None, p) for g, _, _, p in sets if g == "other crops" and "tomato" not in p.lower()] + things


def main(part, out):
    start = time.time()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    models = {"cotton": load_cotton_predictor(device), "groundnut": load_groundnut_predictor(device)}
    settings = Settings()
    gate = ReliabilityManager(settings.reliability_artifacts_dir, settings.reliability_gate_config_relpath, device)
    gate.load_all()
    assert gate.ready, gate.error
    live = models["cotton"].transform
    crop = transforms.Compose([transforms.Resize(256), transforms.CenterCrop(224), *live.transforms[1:]])

    def prepare(item):
        with Image.open(full_path(item[3])) as im:
            rgb = ImageOps.exif_transpose(im).convert("RGB")
        if part == "train":  # these files are already the 224 x 224 training copies
            return [live(rgb)], [0.0, 0.0], None
        buffer = io.BytesIO()
        rgb.resize((224, 224), Image.Resampling.LANCZOS).save(buffer, format="JPEG", quality=95)
        q = compute_224_quality_metrics_numpy(rgb)
        return [live(rgb), live(Image.open(buffer).convert("RGB")), crop(rgb)], [q["laplacian_var"], q["mean_luma"]], gate.gate_tf(rgb)

    items, found = photos(part), {"logits_cotton": [], "logits_groundnut": [], "emb_cotton": [], "emb_groundnut": [], "quality": [], "gate": []}
    with ThreadPoolExecutor(3) as pool, torch.no_grad():
        for at in range(0, len(items), 24):
            ready = list(pool.map(prepare, items[at:at + 24]))
            ways = len(ready[0][0])
            x = torch.stack([t for r in ready for t in r[0]]).to(device)
            for c, m in models.items():
                emb = m.model.avgpool(m.model.features(x)).flatten(1)
                found[f"logits_{c}"].append(m.model.classifier(emb).cpu().numpy().reshape(len(ready), ways, -1))
                found[f"emb_{c}"].append(emb.cpu().numpy().reshape(len(ready), ways, -1)[:, 0].astype(np.float16))
            found["quality"].append(np.array([r[1] for r in ready]))
            if part != "train":
                z = gate.gate_model(torch.stack([r[2] for r in ready]).to(device)).cpu()
                found["gate"].append(torch.softmax(z / float(gate.gate_cfg["temperature"]), 1).numpy())
    os.makedirs(out, exist_ok=True)
    np.savez_compressed(os.path.join(out, f"{part}.npz"), **{k: np.concatenate(v) for k, v in found.items() if v})
    with open(os.path.join(out, f"{part}.json"), "w", encoding="utf-8") as f:
        json.dump({"items": items, "gate_classes": gate.gate_cfg["class_names"], "tau": [gate.tau_conf, gate.tau_margin],
                   "classes": {c: m.class_names for c, m in models.items()}, "temperature": {c: m.temperature for c, m in models.items()}}, f)
    print(part, len(items), "photos,", round(time.time() - start), "s", device)


if __name__ == "__main__":
    main(*sys.argv[1:])

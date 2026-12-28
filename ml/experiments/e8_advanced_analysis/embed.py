"""Step 1: V1's inner description (1,280 numbers) and answer for each photo. Read-only, no training. Result goes to a cache file.

    ml\\.venv\\Scripts\\python.exe ml\\experiments\\e8_advanced_analysis\\embed.py <cache.npz>
"""

import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import torch
from PIL import Image, ImageOps

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from ml.experiments.e8_advanced_analysis.photos import CROPS, ROOT, fitting_photos, full_path, photo_sets  # noqa: E402
from ml.inference import CropDiseasePredictor  # noqa: E402


@torch.no_grad()
def main(cache):
    models = os.path.join(ROOT, "ml", "models")
    nets = {c: CropDiseasePredictor(*(os.path.join(models, f"{c}_efficientnet_b0_{x}") for x in ("best.pt", "config.json"))) for c in CROPS}
    todo = [(split, crop, label, path) for split in ("train", "val") for crop, label, path in fitting_photos(split)]
    todo += [(group, crop, label or "", path) for group, crop, label, path in photo_sets()]
    todo.sort(key=lambda t: t[1])

    def read(item):
        with Image.open(full_path(item[3])) as im:
            im.draft("RGB", (512, 512))  # faster decoding. Still larger than what the model sees
            return nets[item[1]].transform(ImageOps.exif_transpose(im).convert("RGB"))

    found = {k: [] for k in ("embedding", "logits")}
    with ThreadPoolExecutor(5) as pool:
        for crop in CROPS:
            items, net = [t for t in todo if t[1] == crop], nets[crop]
            for i in range(0, len(items), 32):
                x = torch.stack(list(pool.map(read, items[i:i + 32]))).to(net.device)
                e = torch.flatten(net.model.avgpool(net.model.features(x)), 1)
                z = net.model.classifier(e)
                found["embedding"].append(e.cpu().numpy().astype(np.float32))
                found["logits"].append(torch.nn.functional.pad(z, (0, 10 - z.shape[1]), value=-1e9).cpu().numpy())
    group, crop, label, _ = (np.array(x) for x in zip(*todo))
    np.savez(cache, group=group, crop=crop, label=label, **{k: np.concatenate(v) for k, v in found.items()})
    print("photos", len(todo))


if __name__ == "__main__":
    main(sys.argv[1])

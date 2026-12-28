"""Would a second existing model catch V1's confident mistakes? Read-only: no training, no changed limit.

    ml\\.venv\\Scripts\\python.exe docs\\advanced-ai\\calculations\\model_independence.py

Compares V1 (EfficientNet-B0) with two models that already exist: the V1-era ResNet18 and V2's disease model, without
V2's checks. All three were trained on photos from the same public datasets, so this measures how far they fail together.
Needs the local photos. Labels are those of the publishers. No expert has checked them.
"""

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import torch
from PIL import Image, ImageOps
from torch.torch_version import TorchVersion
from torchvision import models
from torchvision import transforms as T

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from ml.experiments.e8_advanced_analysis.photos import CROPS, ROOT, full_path, photo_sets  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model_independence.json")
E5B2 = os.path.join(ROOT, "ml", "experiments", "e5b2", "inference_artifacts")
SURE = 0.70  # the limit that V1 already uses
NORM = T.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
SQUEEZE = T.Compose([T.Resize((224, 224)), T.ToTensor(), NORM])  # V1 and ResNet18
CENTRE = T.Compose([T.Resize(256), T.CenterCrop(224), T.ToTensor(), NORM])  # V2


def load(arch, checkpoint, config, device):
    with open(config, encoding="utf-8") as f:
        cfg = json.load(f)
    with torch.serialization.safe_globals([TorchVersion]):  # the only extra type in these files
        saved = torch.load(checkpoint, map_location="cpu", weights_only=True)
    assert saved["class_names"] == cfg["class_names"]
    n = len(cfg["class_names"])
    if arch == "resnet18":
        net = models.resnet18(weights=None)
        net.fc = torch.nn.Linear(net.fc.in_features, n)
    else:
        net = models.efficientnet_b0(weights=None)
        net.classifier[1] = torch.nn.Linear(net.classifier[1].in_features, n)
    net.load_state_dict(saved["model_state_dict"])
    return net.eval().to(device), cfg["class_names"], float(cfg.get("temperature", 1.0))


def tensors(sample):
    with Image.open(full_path(sample[3])) as im:
        im.draft("RGB", (512, 512))  # JPEG decoder shortcut: at least this size, so both preparations still shrink
        rgb = ImageOps.exif_transpose(im).convert("RGB")
    return SQUEEZE(rgb), CENTRE(rgb)


@torch.no_grad()
def main():
    device = "cuda" if torch.cuda.is_available() else "cpu"
    nets = {}
    for crop in CROPS:
        base = os.path.join(ROOT, "ml", "models", crop)
        v2 = os.path.join(E5B2, "configs", "cotton_e3a_config.json" if crop == "cotton" else "groundnut_e4_config.json")
        with open(v2, encoding="utf-8") as f:
            v2_file = os.path.join(E5B2, json.load(f)["checkpoint_relpath"])
        nets[crop] = {
            "v1": load("efficientnet_b0", f"{base}_efficientnet_b0_best.pt", f"{base}_efficientnet_b0_config.json", device),
            "resnet18": load("resnet18", f"{base}_resnet18_best.pt", f"{base}_resnet18_config.json", device),
            "v2_disease": load("efficientnet_b0", v2_file, v2, device),
        }
    samples = sorted(photo_sets(), key=lambda s: s[1])
    answers = []
    with ThreadPoolExecutor(4) as pool:
        for start in range(0, len(samples), 32):
            part = samples[start:start + 32]
            squeezed, centred = (torch.stack(x) for x in zip(*pool.map(tensors, part)))
            for crop in CROPS:
                idx = [i for i, s in enumerate(part) if s[1] == crop]
                if not idx:
                    continue
                found = [{} for _ in idx]
                for name, (net, classes, temperature) in nets[crop].items():
                    x = (centred if name == "v2_disease" else squeezed)[idx].to(device)
                    p, c = torch.softmax(net(x) / temperature, 1).max(1)
                    for f, pi, ci in zip(found, p.tolist(), c.tolist()):
                        f[name] = (classes[ci], pi)
                answers += [(part[i], f) for i, f in zip(idx, found)]
            del squeezed, centred

    table = {}
    for (group, crop, label, _), a in answers:
        for key in ((group, crop), (group, "both")):
            row = table.setdefault(key, {"photos": 0, "v1_sure_right": 0, "v1_sure_wrong": 0, **{
                m: {"wrong_stopped": 0, "same_wrong_answer_and_sure": 0, "right_withheld": 0} for m in ("resnet18", "v2_disease")}})
            row["photos"] += 1
            name, p = a["v1"]
            if p < SURE:
                continue
            right = name == label
            row["v1_sure_right" if right else "v1_sure_wrong"] += 1
            for m in ("resnet18", "v2_disease"):
                agrees = a[m][0] == name and a[m][1] >= SURE
                row[m]["right_withheld" if right else "wrong_stopped"] += not agrees
                row[m]["same_wrong_answer_and_sure"] += agrees and not right
    result = {"device": device, "sure_from": SURE, "rule": "V1's answer counts only if the second model gives the same class, also sure",
              "sets": [{"set": g, "crop": c, **v} for (g, c), v in sorted(table.items())]}
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=1)
        f.write("\n")
    for r in result["sets"]:
        print(f"{r['set']:42}{r['crop']:10} n={r['photos']:4} right={r['v1_sure_right']:4} wrong={r['v1_sure_wrong']:4} | "
              + " | ".join(f"{m}: stops {r[m]['wrong_stopped']} loses {r[m]['right_withheld']}" for m in ("resnet18", "v2_disease")))


if __name__ == "__main__":
    sys.exit(main())

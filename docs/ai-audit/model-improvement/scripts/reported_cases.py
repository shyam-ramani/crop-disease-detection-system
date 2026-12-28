"""Repeat the reported failures: the same photos, V1, V3 X2 and the V2 crop check, whole and after a small crop.

    ml/.venv/Scripts/python.exe docs/ai-audit/model-improvement/scripts/reported_cases.py <folder with the reported photos>

The photos are not part of the project. The result names them R1 to R6. The disease comes from the file name of the website, no expert has confirmed it.
"""

import csv
import os
import sys

import numpy as np
import torch
from PIL import Image, ImageOps

from analyse import METRICS, v1_answers, v3_answers
from run_models import DEVICE, Settings, middle, models, quality, tensor, v1_step, v3_step

CASES = [("R1", "Alternaria-leaf-spot-disease-cotton-plant-leaf_wide.webp", "cotton", "alternaria leaf spot", "cotton"), ("R2", "early-blight-of-tomato-6.webp", "tomato", "early blight of tomato", "cotton"),
         ("R2", "early-blight-of-tomato-6.webp", "tomato", "early blight of tomato", "groundnut"), ("R3", "Bacterial-Blight-angular-shape-400x347.jpg", "cotton", "bacterial blight", "cotton"),
         ("R4", "cotton-leaf-diseases-target-spot.jpg", "cotton", "target spot (unknown to all models)", "cotton"), ("R5", "Groundnut_Early-leaf-spot_1.jpg", "groundnut", "early leaf spot", "groundnut"),
         ("R6", "tikka-late-leaf-spot-groundnut-leaf.webp", "groundnut", "late leaf spot", "groundnut")]


def main(folder):
    from app.services.reliability_manager import ReliabilityManager
    settings, nets, lines = Settings(), models(False), []
    gate = ReliabilityManager(settings.reliability_artifacts_dir, settings.reliability_gate_config_relpath, DEVICE)
    gate.load_all()
    with torch.no_grad():
        for number, file, shown, condition, crop in CASES:
            if not os.path.exists(os.path.join(folder, file)):
                lines.append([number, shown, condition, crop, *[""] * 11, "PHOTO NOT FOUND"])
                continue
            with Image.open(os.path.join(folder, file)) as im:
                whole = ImageOps.exif_transpose(im).convert("RGB")
            for part in (1.0, 0.95, 0.9, 0.8):
                im = whole if part == 1.0 else middle(whole, part)
                q, g = np.array([quality(im)]), gate._gate_probs(im)
                for model in ("V1", "V3 X2"):
                    z = nets[f"v1_{crop}" if model == "V1" else "v3_x2"](tensor([v1_step(im) if model == "V1" else v3_step(im)])).cpu().numpy()
                    names, p, status = v1_answers(z, crop, q) if model == "V1" else v3_answers(z, crop, "X2")
                    top = np.argsort(-p[0])[:3]
                    lines.append([number, shown, condition, crop, model, "whole photo" if part == 1.0 else f"middle {part:.0%}", *(x for k in top for x in (names[k], round(float(p[0, k]), 3))),
                                  status[0], round(float(q[0, 0]), 1), round(float(q[0, 1]), 1), f"{gate.gate_cfg['class_names'][int(np.argmax(g))]} {float(np.max(g)):.3f}"])
    with open(os.path.join(METRICS, "reported_cases.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["photo", "shows, by file name", "condition, by file name", "chosen_crop", "model", "part", "top1", "c1", "top2", "c2", "top3", "c3", "status", "sharpness", "light", "v2_crop_check"])
        w.writerows(lines)
    print(len(lines), "answers")


if __name__ == "__main__":
    main(sys.argv[1])

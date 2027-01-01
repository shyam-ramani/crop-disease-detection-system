"""Step 3: write the limits of the advanced analysis. All are proposals: "unusual among V1's tuning photos", nothing more.

    ai-service\\venv\\Scripts\\python.exe ml\\experiments\\e8_advanced_analysis\\set_limits.py

Needs the result of compare_familiarity.py. V1's and V2's own limits are not touched.
"""

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageOps

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.abspath(os.path.join(_HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(_ROOT, "ai-service"), _ROOT]
from ml.experiments.e8_advanced_analysis.photos import fitting_photos, full_path  # noqa: E402

TARGET = os.path.join(_ROOT, "ai-service", "app", "services", "image_analysis", "limits.json")
LOW, HIGH = 1, 99
SIDES = {"resolution": (), "blur_whole_photo": ("min",), "contrast": ("min",), "noise": ("max",), "lost_shadows": ("max",),
         "lost_highlights": ("max",), "leaf_coloured_share": ("min",)}


def main():
    if not os.path.exists(TARGET):  # quality.py reads this file when it is imported
        with open(TARGET, "w", encoding="utf-8") as f:
            json.dump({"notes": {}}, f)
    from app.services.image_analysis.quality import measure

    def one(item):
        with Image.open(full_path(item[2])) as im:
            return measure(ImageOps.exif_transpose(im).convert("RGB"))

    photos = fitting_photos("val")[::2]
    with ThreadPoolExecutor(5) as pool:
        values = list(pool.map(one, photos))
    notes = {"resolution": {"min": 224}}
    for name, sides in SIDES.items():
        column = [v[name] for v in values]
        for side in sides:
            notes.setdefault(name, {})[side] = float(f"{np.percentile(column, LOW if side == 'min' else HIGH):.4g}")
    with open(os.path.join(_HERE, "familiarity_results.json"), encoding="utf-8") as f:
        energy = {r["crop"]: round(r["limit"], 4) for r in json.load(f)["results"] if r["score"] == "energy (used)"}
    result = {
        "status": "NOT_APPROVED",
        "about": f"Made by ml/experiments/e8_advanced_analysis/set_limits.py from {len(photos)} tuning photos of V1. Notes: lowest or highest "
                 "1 percent. Familiarity: lowest 5 percent of the energy score. Resolution: the input size of the model.",
        "notes": notes, "familiarity": {"score": "energy", "min": energy}}
    with open(TARGET, "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()

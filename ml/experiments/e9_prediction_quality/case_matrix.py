"""The 15 test cases and the three photos from the reported failures, through the real /predict/{crop} address of V1.

    ai-service\\venv\\Scripts\\python.exe -m ml.experiments.e9_prediction_quality.case_matrix <folder of collect.py> <result file> [folder with the reported photos]

Photos are drawn by a fixed random rule. Only "several leaves" and "busy background" were picked by eye, before their results were read.
"Expected" is the publisher's label or the file name, never an expert's opinion.
"""

import io
import json
import os
import sys

import numpy as np
import torch
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

from ml.experiments.e8_advanced_analysis.photos import ROOT, full_path

sys.path.insert(0, os.path.join(ROOT, "ai-service"))
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.core.config import Settings  # noqa: E402
from app.services.quality import compute_224_quality_metrics_numpy, load_quality_config  # noqa: E402
from app.services.reliability_manager import ReliabilityManager  # noqa: E402

REPORTED = [("reported case 1", "cotton", "Alternaria-leaf-spot-disease-cotton-plant-leaf_wide.webp"), ("reported case 2", "cotton", "early-blight-of-tomato-6.webp"),
            ("reported case 2, groundnut chosen", "groundnut", "early-blight-of-tomato-6.webp"), ("reported case 3", "cotton", "Bacterial-Blight-angular-shape-400x347.jpg"),
            ("extra photo", "cotton", "cotton-leaf-diseases-target-spot.jpg"), ("extra photo", "groundnut", "Groundnut_Early-leaf-spot_1.jpg"),
            ("extra photo", "groundnut", "tikka-late-leaf-spot-groundnut-leaf.webp")]


def png(image):
    out = io.BytesIO()
    image.save(out, format="PNG")
    return out.getvalue()


def draw(folder):
    """(case, shown crop, chosen crop, expected label, name, bytes)"""
    parts = {}
    for n in ("test", "new", "strange"):
        with open(os.path.join(folder, f"{n}.json"), encoding="utf-8") as f:
            parts[n] = (json.load(f)["items"], np.load(os.path.join(folder, f"{n}.npz"))["quality"])
    cfg = load_quality_config(Settings().reliability_artifacts_dir)
    rng = np.random.default_rng(2026)

    def clear(part, i, crop):
        sharp, light = parts[part][1][i]
        return sharp >= cfg["blur_min_by_crop"][crop] and cfg["luma_min"] <= light <= cfg["luma_max"]

    def pick(part, keep, crop, n=2):
        items = parts[part][0]
        ok = [i for i, x in enumerate(items) if keep(x) and clear(part, i, crop)]
        return [items[i] for i in sorted(rng.choice(ok, n, replace=False))]

    out = []

    def add(case, shown, chosen, items, change=None):
        for _, _, label, path in items:
            with open(full_path(path), "rb") as f:
                raw = f.read()
            if change:
                raw = png(change(ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB").resize((800, 800))))
            out.append((case, shown, chosen, label, path.replace("\\", "/"), raw))

    of = lambda c: lambda x: x[1] == c  # noqa: E731
    ill = lambda c: lambda x: x[1] == c and x[2] not in (None, "healthy")  # noqa: E731
    cotton, nut = pick("test", ill("cotton"), "cotton"), pick("test", ill("groundnut"), "groundnut")
    cotton_new, nut_new = pick("new", ill("cotton"), "cotton"), pick("new", ill("groundnut"), "groundnut")
    add("1 clear cotton", "cotton", "cotton", cotton + cotton_new)
    add("2 clear groundnut", "groundnut", "groundnut", nut + nut_new)
    add("3 tomato as groundnut", "tomato", "groundnut", pick("strange", lambda x: x[0] == "tomato", "groundnut", 4))
    add("3b tomato as cotton", "tomato", "cotton", pick("strange", lambda x: x[0] == "tomato", "cotton", 4))
    add("4 and 6 groundnut as cotton", "groundnut", "cotton", pick("test", of("groundnut"), "cotton") + pick("new", of("groundnut"), "cotton"))
    add("5 cotton as groundnut", "cotton", "groundnut", pick("test", of("cotton"), "groundnut") + pick("new", of("cotton"), "groundnut"))
    for c in ("cotton", "groundnut"):
        add("7 healthy leaf", c, c, pick("test", lambda x, c=c: x[1] == c and x[2] == "healthy", c) + pick("new", lambda x, c=c: x[1] == c and x[2] == "healthy", c))
        add("8 known disease", c, c, pick("test", ill(c), c) + pick("new", ill(c), c))
        add("9 unknown disease", c, c, pick("new", lambda x, c=c: x[1] == c and x[0].endswith("unknown disease"), c))
    for c, item in (("cotton", cotton), ("groundnut", nut)):
        add("10 blurry (software-made)", c, c, item[:1], lambda im: im.filter(ImageFilter.GaussianBlur(9)))
        add("11 dark (software-made)", c, c, item[:1], lambda im: ImageEnhance.Brightness(im).enhance(0.12))
        add("12 overexposed (software-made)", c, c, item[:1], lambda im: im.point(lambda v: min(255, int(v * 1.6 + 130))))
    new, strange = parts["new"][0], parts["strange"][0]
    add("13 several leaves", "cotton", "cotton", [new[120], new[59]])
    add("14 busy background", "cotton", "cotton", [new[31], new[6]])
    add("14 busy background, tomato", "tomato", "cotton", [strange[36]])
    things = lambda x: x[0] == "no crop leaf"  # noqa: E731
    add("15 no crop leaf", "no crop leaf", "cotton", pick("strange", things, "cotton"))
    add("15 no crop leaf", "no crop leaf", "groundnut", pick("strange", things, "groundnut"))
    return out


def looks(rgb):
    """Small harmless changes that a second photo of the same leaf could also bring."""
    w, h = rgb.size
    yield "mirrored", ImageOps.mirror(rgb)
    for share in (.95, .9, .8):
        yield f"middle {share:.0%}", rgb.crop((int(w * (1 - share) / 2), int(h * (1 - share) / 2), int(w * (1 + share) / 2), int(h * (1 + share) / 2)))
    yield "10 % brighter", ImageEnhance.Brightness(rgb).enhance(1.1)
    yield "10 % darker", ImageEnhance.Brightness(rgb).enhance(0.9)
    yield "training resize", rgb.resize((224, 224), Image.Resampling.LANCZOS)


def main(folder, out, reported=None):
    torch.set_num_threads(4)
    settings = Settings()
    assert not settings.enable_v2_reliability_pipeline
    gate = ReliabilityManager(settings.reliability_artifacts_dir, settings.reliability_gate_config_relpath, "cpu")
    gate.load_all()
    assert gate.ready
    table, stability = [], {}
    with TestClient(app) as client:
        def ask(crop, raw):
            r = client.post(f"/predict/{crop}", files={"file": ("photo", raw, "image/png")})
            return r.status_code, r.json()

        def row(case, shown, chosen, label, name, raw):
            code, body = ask(chosen, raw)
            rgb = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
            model = app.state.model_manager.get_predictor(chosen)
            with torch.no_grad():
                z = model.model(model.transform(rgb).unsqueeze(0))[0].numpy()
            g = gate._gate_probs(rgb)
            q = compute_224_quality_metrics_numpy(rgb)
            table.append({"case": case, "photo": name, "shown": shown, "chosen": chosen, "expected": label, "http": code,
                          "logits": {n: round(float(v), 3) for n, v in sorted(zip(model.class_names, z), key=lambda t: -t[1])},
                          "sharpness": round(q["laplacian_var"], 1), "light": round(q["mean_luma"], 1),
                          "old_crop_check": {n: round(float(v), 4) for n, v in zip(gate.gate_cfg["class_names"], g)}, "answer": body})

        for job in draw(folder):
            row(*job)
        for case, chosen, name in REPORTED if reported else ():
            with open(os.path.join(reported, name), "rb") as f:
                raw = f.read()
            row(case, "see file name", chosen, None, name, raw)
            if case.startswith("reported"):
                rgb = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
                stability[case] = [{"change": n, **{k: a[k] for k in ("predicted_class", "confidence", "prediction_status")}} for n, im in looks(rgb) for a in [ask(chosen, png(im))[1]]]
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"status": "MEASUREMENT_ONLY_NOTHING_CHANGED", "rows": table, "small_changes": stability}, f, indent=1)
        f.write("\n")
    for r in table:
        a = r["answer"]
        print(r["case"], "|", r["photo"].split("/")[-1][:40], "|", r["expected"], "|", a.get("prediction_status"), a.get("decision_reasons"),
              " ".join(f"{t['class']} {t['confidence']}" for t in a.get("top_3", [])), "raw", a.get("raw_confidence"), "| q", r["sharpness"], r["light"], "| gate", max(r["old_crop_check"].items(), key=lambda t: t[1]))
    for k, v in stability.items():
        print(k, [(s["change"], s["predicted_class"], s["confidence"], s["prediction_status"]) for s in v])


if __name__ == "__main__":
    main(*sys.argv[1:])

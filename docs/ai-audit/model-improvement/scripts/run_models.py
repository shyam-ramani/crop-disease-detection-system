"""Read-only measurement: run the existing models on existing local photos and keep the raw scores.

    ml/.venv/Scripts/python.exe docs/ai-audit/model-improvement/scripts/run_models.py base
    ml/.venv/Scripts/python.exe docs/ai-audit/model-improvement/scripts/run_models.py variants

base:     every test photo once, prepared as each model family expects it (V1, V1's unused ResNet18, V3 X0/X1/X2, V2 crop check).
variants: a fixed random part of the photos, prepared in other ways (preprocessing) or damaged by software (photo quality).
It writes only to ../metrics. It trains nothing and changes no photo, model or limit. Photos are named by the manifest number only.
"""

import io
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import torch
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
METRICS = os.path.join(HERE, "..", "metrics")
sys.path[:0] = [ROOT, os.path.join(ROOT, "ai-service")]
from app.core.config import Settings  # noqa: E402
from app.services.quality import compute_224_quality_metrics_numpy  # noqa: E402
from ml.pipeline.evaluation import load_model  # noqa: E402
from ml.v3_candidate import data_sources as ds  # noqa: E402
from ml.v3_candidate.prepare_tests import small_copy  # noqa: E402

BI, SIZE = Image.Resampling.BILINEAR, (224, 224)
MEAN, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)
NEW = ("groundnut_zenodo_17053222", "cotton_cosev")  # V1 never saw these, so all their photos are a test for V1
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


def manifest():
    return ds.rows("ml/v3_candidate/data/dataset_manifest.csv")


def base_rows():
    skip = ("train", "val", "not_used", "review")
    return [r for r in manifest() if r["split"] not in skip or r["old_split"] == "test" or r["source"] in NEW]


def variant_rows():
    """200 photos per crop from known sources, all labelled test photos from new sources, and the 100 tomato test photos."""
    rows, rng = manifest(), np.random.default_rng(2026)
    out = []
    for crop in ("cotton", "groundnut"):
        known = [r for r in rows if r["split"] == "test_seen_source" and r["crop"] == crop]
        out += [known[i] for i in sorted(rng.choice(len(known), 200, replace=False))]
    out += [r for r in rows if r["split"] == "holdout_new_source" or (r["split"] == "external_test" and "6hm6" in r["source"])]
    return out + [r for r in rows if r["split"] == "other_crop_test" and r["crop"] == "tomato"]


def jpeg(im, quality):
    data = io.BytesIO()
    im.save(data, "JPEG", quality=quality)
    return Image.open(data).convert("RGB")


def shrink(im, side):
    scale = side / min(im.size)
    return im if scale >= 1 else im.resize((round(im.width * scale), round(im.height * scale)), BI)


def middle(im, share):
    w, h = im.width * share, im.height * share
    x, y = (im.width - w) / 2, (im.height - h) / 2
    return im.crop((round(x), round(y), round(x + w), round(y + h)))


def letterbox(im):
    side = max(im.size)
    out = Image.new("RGB", (side, side), (124, 116, 104))
    out.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
    return out


def light(im, factor):
    return Image.fromarray(np.clip(np.asarray(im, np.float32) * factor, 0, 255).astype(np.uint8))


def shadow(im):
    ramp = np.where(np.arange(im.width) < im.width / 2, 0.35, 1.0)[None, :, None]
    return Image.fromarray((np.asarray(im, np.float32) * ramp).astype(np.uint8))


def cover(im, share, inside=True):
    """A grey rectangle over the middle (inside) that hides `share` of the area, or everything except the middle."""
    a, s = np.array(im), share ** 0.5 if inside else (1 - share) ** 0.5
    h, w = a.shape[:2]
    box = slice(round(h * (1 - s) / 2), round(h * (1 + s) / 2)), slice(round(w * (1 - s) / 2), round(w * (1 + s) / 2))
    out = a.copy() if inside else np.full_like(a, 116)
    out[box] = 116 if inside else a[box]
    return Image.fromarray(out)


def small_on_background(im, background):
    out = background.resize(im.size, BI)
    part = im.resize((round(im.width * 0.45), round(im.height * 0.45)), BI)
    out.paste(part, (round(im.width * 0.3), round(im.height * 0.3)))
    return out


def four(im):
    out, half = Image.new("RGB", im.size), im.resize((im.width // 2, im.height // 2), BI)
    for k, turn in enumerate((0, 180, 0, 180)):
        out.paste(half.rotate(turn), ((k % 2) * half.width, (k // 2) * half.height))
    return out


def v1_step(im, how=BI):
    return np.asarray(im.resize(SIZE, how))


def v3_step(im):
    return v1_step(small_copy(im))


# name: change of the photo before the model's own input step
PHOTO_CHANGES = {
    "own step": lambda im: im, "middle 95 %": lambda im: middle(im, 0.95), "middle 90 %": lambda im: middle(im, 0.9), "middle 80 %": lambda im: middle(im, 0.8),
    "photo first reduced to 1024": lambda im: shrink(im, 1024), "photo first reduced to 512": lambda im: shrink(im, 512),
    "reduced to 1024, JPEG 85": lambda im: jpeg(shrink(im, 1024), 85), "reduced to 1024, JPEG 40": lambda im: jpeg(shrink(im, 1024), 40),
    "aspect ratio kept, grey border": letterbox, "turned 90 degrees (EXIF ignored)": lambda im: im.transpose(Image.Transpose.ROTATE_90),
    "mirrored": lambda im: im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)}
# only the model's own input step differs
STEP_CHANGES = {
    "step: Lanczos": lambda im: v1_step(im, Image.Resampling.LANCZOS), "step: bicubic": lambda im: v1_step(im, Image.Resampling.BICUBIC),
    "step: nearest": lambda im: v1_step(im, Image.Resampling.NEAREST), "step: V1 training (Lanczos, JPEG 95)": lambda im: np.asarray(jpeg(im.resize(SIZE, Image.Resampling.LANCZOS), 95)),
    "step: V1 live": v1_step, "step: V3": v3_step, "step: 256 then middle 224": lambda im: np.asarray(middle_224(im))}
# software damage on a copy with shorter side 512; compare with "photo first reduced to 512"
DAMAGE = {
    "blur, light": lambda im, b: im.filter(ImageFilter.GaussianBlur(3)), "blur, strong": lambda im, b: im.filter(ImageFilter.GaussianBlur(8)),
    "low resolution, 112 px": lambda im, b: shrink(im, 112), "low resolution, 56 px": lambda im, b: shrink(im, 56),
    "dark, half light": lambda im, b: light(im, 0.5), "dark, quarter light": lambda im, b: light(im, 0.25), "overexposed, light x 1.8": lambda im, b: light(im, 1.8),
    "shadow on half": lambda im, b: shadow(im), "part of the leaf, middle 50 %": lambda im, b: middle(im, 0.5),
    "covered, 25 % of the middle": lambda im, b: cover(im, 0.25), "four copies in one photo": lambda im, b: four(im),
    "small leaf on a busy background": small_on_background, "only the outer 36 % visible": lambda im, b: cover(im, 0.64), "only the middle 36 % visible": lambda im, b: cover(im, 0.64, False)}


def middle_224(im):
    scale = 256 / min(im.size)
    im = im.resize((round(im.width * scale), round(im.height * scale)), BI)
    x, y = (im.width - 224) // 2, (im.height - 224) // 2
    return im.crop((x, y, x + 224, y + 224))


def tensor(batch, order=(0, 1, 2), normalise=True):
    x = torch.from_numpy(np.ascontiguousarray(np.stack(batch)[..., list(order)])).to(DEVICE).permute(0, 3, 1, 2).contiguous().float() / 255
    m, s = (torch.tensor(v, device=DEVICE).view(1, 3, 1, 1) for v in (MEAN, STD))
    return (x - m) / s if normalise else x


def quality(im):
    q = compute_224_quality_metrics_numpy(im)
    return q["laplacian_var"], q["mean_luma"]


def models(every):
    import json
    with open(os.path.join(ROOT, "ai-service", "model_registry.json"), encoding="utf-8") as f:
        reg = json.load(f)["models"]
    m = {f"v1_{c}": load_model(os.path.join(ROOT, "ml", "models", reg[c]["checkpoint"]), DEVICE)[0] for c in ds_crops()}
    if every:
        m |= {f"resnet18_{c}": load_model(os.path.join(ROOT, "ml", "models", f"{c}_resnet18_best.pt"), DEVICE)[0] for c in ds_crops()}
    for x in ("x0", "x1", "x2") if every else ("x2",):
        m[f"v3_{x}"] = load_model(os.path.join(ds.HERE, "checkpoints", f"v3_{x}_best.pt"), DEVICE)[0]
    return m


def ds_crops():
    return ("cotton", "groundnut")


def base():
    from app.services.reliability_manager import ReliabilityManager
    settings, rows, nets = Settings(), base_rows(), models(True)
    gate = ReliabilityManager(settings.reliability_artifacts_dir, settings.reliability_gate_config_relpath, DEVICE)
    gate.load_all()
    assert gate.ready, gate.error
    found = {k: [] for k in (*nets, "gate", "quality")}

    def one(r):
        im = ds.open_photo(r["original_path"])
        return v1_step(im), v3_step(im), quality(im), gate.gate_tf(im)

    with ThreadPoolExecutor(4) as pool, torch.no_grad():
        for s in range(0, len(rows), 32):
            a, b, q, g = zip(*pool.map(one, rows[s:s + 32]))
            xa, xb = tensor(a), tensor(b)
            for k, m in nets.items():
                found[k].append(m(xb if k.startswith("v3") else xa).cpu().numpy())
            found["gate"].append(torch.softmax(gate.gate_model(torch.stack(g).to(DEVICE)) / float(gate.gate_cfg["temperature"]), 1).cpu().numpy())
            found["quality"].append(np.array(q))
    np.savez_compressed(os.path.join(METRICS, "raw_base.npz"), ids=np.array([r["image_id"] for r in rows]), gate_classes=np.array(gate.gate_cfg["class_names"]),
                        gate_margin=np.array([gate.tau_conf, gate.tau_margin]), **{k: np.concatenate(v).astype(np.float32) for k, v in found.items()})
    return len(rows)


def variants():
    rows, nets = variant_rows(), models(False)
    grounds = [shrink(ds.open_photo(r["original_path"]), 512) for r in manifest() if r["split"] == "non_leaf_test"][:12]
    names = [*PHOTO_CHANGES, *STEP_CHANGES, *DAMAGE]
    extra = ["colours swapped (BGR)", "no normalisation"]

    def one(job):
        i, r = job
        im = ds.open_photo(r["original_path"])
        half, a, b, q = shrink(im, 512), [], [], []
        for n in names:
            if n in STEP_CHANGES:
                x = STEP_CHANGES[n](im)
                a.append(x), b.append(x), q.append((np.nan, np.nan))
                continue
            new = PHOTO_CHANGES[n](im) if n in PHOTO_CHANGES else DAMAGE[n](half, grounds[i % len(grounds)])
            a.append(v1_step(new)), b.append(v3_step(new)), q.append(quality(new))
        return a, b, q

    found = {k: [] for k in (*nets, "quality")}
    with ThreadPoolExecutor(4) as pool, torch.no_grad():
        for s in range(0, len(rows), 8):
            done = list(pool.map(one, enumerate(rows[s:s + 8], s)))
            for k, m in nets.items():
                step = 1 if k.startswith("v3") else 0
                flat = [x for d in done for x in d[step]]
                z = np.concatenate([m(tensor(flat[j:j + 64])).cpu().numpy() for j in range(0, len(flat), 64)]).reshape(len(done), len(names), -1)
                own = [d[step][0] for d in done]
                more = [m(tensor(own, (2, 1, 0))).cpu().numpy(), m(tensor(own, normalise=False)).cpu().numpy()]
                found[k].append(np.concatenate([z, np.stack(more, 1)], 1))
            found["quality"].append(np.array([d[2] for d in done]))
    np.savez_compressed(os.path.join(METRICS, "raw_variants.npz"), ids=np.array([r["image_id"] for r in rows]), names=np.array(names + extra),
                        **{k: np.concatenate(v).astype(np.float32) for k, v in found.items()})
    return len(rows)


if __name__ == "__main__":
    start = time.time()
    print({"base": base, "variants": variants}[sys.argv[1]](), "photos,", round(time.time() - start), "s,", DEVICE)

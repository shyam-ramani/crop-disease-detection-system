"""Phase A, step 1: read every listed photo again, and describe it with a general picture network. No photo is changed, nothing is trained.

    ml/.venv/Scripts/python.exe -m ml.experiments.v3_shared_x3.audit_files files      exists? same checksum? camera series?
    ml/.venv/Scripts/python.exe -m ml.experiments.v3_shared_x3.audit_files features   picture features from ImageNet weights already on this computer
    ml/.venv/Scripts/python.exe -m ml.experiments.v3_shared_x3.audit_files turned     copies that were mirrored or turned

Results: data/files.csv (series codes only, never a time or a camera name) and cache/features.npy (not in Git).
"""

import csv
import hashlib
import io
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import numpy as np
from PIL import Image

from ml.v3_candidate import data_sources as ds

HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = "ml/v3_candidate/data/dataset_manifest.csv"
BREAK = 600  # seconds without a photo that start a new shooting series


def write(name, rows):
    with open(os.path.join(HERE, "data", name), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def check(r):
    try:
        data = ds.read_bytes(r["original_path"])
    except (OSError, KeyError):
        return "missing", None, None
    state = "ok" if hashlib.sha256(data).hexdigest() == r["sha256"] else "changed"
    when = camera = None
    try:
        with Image.open(io.BytesIO(data)) as im:
            e = im.getexif()
            text = e.get_ifd(0x8769).get(0x9003)
            when = datetime.strptime(str(text)[:19], "%Y:%m:%d %H:%M:%S").timestamp() if text else None
            camera = str(e.get(0x0110))
    except (OSError, ValueError, SyntaxError):
        state = state if state != "ok" else "ok, header not readable"
    return state, when, camera


def files():
    rows = ds.rows(MANIFEST)
    with ThreadPoolExecutor(6) as pool:
        found = list(pool.map(check, rows))
    series, names = {}, {}
    groups = {}
    for i, (r, (_, when, camera)) in enumerate(zip(rows, found)):
        if when:
            groups.setdefault((r["source"], camera), []).append((when, i))
    for (source, _), photos in sorted(groups.items(), key=lambda g: (g[0][0], min(g[1]))):
        last = None
        for when, i in sorted(photos):
            if last is None or when - last > BREAK:
                names[source] = names.get(source, 0) + 1
            series[i], last = names[source], when
    out = []
    for i, r in enumerate(rows):
        number = re.findall(r"\d+", os.path.splitext(os.path.basename(r["original_path"]))[0])
        out.append({"image_id": r["image_id"], "file": found[i][0], "series": f"{r['source']}#{series[i]:02d}" if i in series else "",
                    "number_in_name": number[-1] if number and len(number[-1]) < 9 else ""})
    write("files.csv", out)
    print({s: sum(f[0] == s for f in found) for s in {f[0] for f in found}}, len(series), "with a series")


def features():
    import torch

    from ml.pipeline.training import build_model
    from ml.v3_candidate.train import cached
    folder = os.path.join(torch.hub.get_dir(), "checkpoints")
    if not any(f.startswith("efficientnet_b0") for f in os.listdir(folder)):
        sys.exit("STOP: the ImageNet weights are not on this computer, and nothing may be downloaded")
    rows, device = ds.rows(MANIFEST), "cuda" if torch.cuda.is_available() else "cpu"
    net = build_model("efficientnet_b0", 2, "imagenet")[0].to(device).eval()
    mean, std = (torch.tensor(v, device=device).view(1, 3, 1, 1) for v in ((0.485, 0.456, 0.406), (0.229, 0.224, 0.225)))

    def read(r):
        with Image.open(cached(r)) as im:
            return np.asarray(im.convert("RGB").resize((224, 224), Image.Resampling.BILINEAR))
    out = np.zeros((len(rows), 1280), np.float16)
    with ThreadPoolExecutor(4) as pool, torch.no_grad():
        for s in range(0, len(rows), 64):
            x = torch.from_numpy(np.stack(list(pool.map(read, rows[s:s + 64])))).to(device).permute(0, 3, 1, 2).contiguous().float() / 255
            z = net.avgpool(net.features((x - mean) / std)).flatten(1)
            out[s:s + 64] = torch.nn.functional.normalize(z).cpu().numpy()
    np.save(os.path.join(HERE, "cache", "features.npy"), out)
    print(out.shape)


def turned(limit=0.97):
    """Pairs whose small grey pictures agree after a mirroring or a turn. Photos without contrast are skipped."""
    import torch

    from ml.v3_candidate.train import cached
    rows, device = ds.rows(MANIFEST), "cuda" if torch.cuda.is_available() else "cpu"

    def read(r):
        with Image.open(cached(r)) as im:
            return np.asarray(im.convert("L").resize((32, 32), Image.Resampling.BOX), np.float32)
    with ThreadPoolExecutor(6) as pool:
        x = torch.from_numpy(np.stack(list(pool.map(read, rows)))).to(device)
    x = x - x.mean((1, 2), keepdim=True)
    usable = x.std((1, 2)) > 8
    x = x / x.flatten(1).norm(dim=1).clamp(min=1e-6).view(-1, 1, 1)
    flat, out = x.flatten(1), []
    for mirror in (False, True):
        for quarter in range(4):
            y = torch.rot90(x.flip(2) if mirror else x, quarter, (1, 2)).flatten(1)
            for s in range(0, len(rows), 1024):
                like = y[s:s + 1024] @ flat.T
                for a, b in (like >= limit).nonzero().tolist():
                    if s + a < b and usable[s + a] and usable[b]:
                        out.append({"image_id": rows[s + a]["image_id"], "other": rows[b]["image_id"], "mirrored": int(mirror), "quarter_turns": quarter, "likeness": round(float(like[a, b]), 4)})
    write("turned_copies.csv", out)
    print({k: sum((o["mirrored"], o["quarter_turns"]) == k for o in out) for k in {(o["mirrored"], o["quarter_turns"]) for o in out}})


if __name__ == "__main__":
    start = time.time()
    {"files": files, "features": features, "turned": turned}[sys.argv[1]]()
    print(round(time.time() - start), "s")

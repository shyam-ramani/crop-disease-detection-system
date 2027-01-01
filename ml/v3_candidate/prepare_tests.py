"""Read the tuning and test photos into two temporary files, each in the way that one model family was trained with:

V1: from the original, upright, squashed to 224 x 224 in one step, as the service does.
V3: as in V3's training: shorter side reduced to 256, saved as JPEG (quality 92), then squashed to 224 x 224 (`v3_input`).

    ml/.venv/Scripts/python.exe -m ml.v3_candidate.prepare_tests
"""

import csv
import io
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image

from ml.v3_candidate import data_sources as ds
from ml.v3_candidate.train import cached

FILE = os.path.join(ds.HERE, "data", "cache", "tests_224.npy")
FILE_V3 = os.path.join(ds.HERE, "data", "cache", "tests_224_v3.npy")


def test_rows():
    with open(os.path.join(ds.HERE, "data", "dataset_manifest.csv"), encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r["split"] not in ("train", "not_used", "review")]


def small_copy(photo):
    """The step that made the training copies in scan.py. A V3 model must get its photos through this step."""
    scale = 256 / min(photo.size)
    if scale < 1:
        photo = photo.resize((max(256, round(photo.width * scale)), max(256, round(photo.height * scale))), Image.Resampling.BILINEAR)
    data = io.BytesIO()
    photo.save(data, "JPEG", quality=92)
    return Image.open(data).convert("RGB")


def v3_input(photo):
    return small_copy(photo).resize((224, 224), Image.Resampling.BILINEAR)


def v1_photo(row):
    return ds.open_photo(row["original_path"]).resize((224, 224), Image.Resampling.BILINEAR)


def v3_photo(row):  # the stored copy is the result of small_copy(); a test compares the two
    with Image.open(cached(row)) as im:
        return im.convert("RGB").resize((224, 224), Image.Resampling.BILINEAR)


def main():
    rows = test_rows()
    for target, read in ((FILE, v1_photo), (FILE_V3, v3_photo)):
        if os.path.exists(target):
            continue
        out = np.lib.format.open_memmap(target + ".tmp.npy", "w+", np.uint8, (len(rows), 224, 224, 3))

        def one(i):
            out[i] = np.asarray(read(rows[i]))
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(one, range(len(rows))))
        out.flush()
        del out
        os.replace(target + ".tmp.npy", target)
    print(len(rows), "photos ready")


if __name__ == "__main__":
    main()

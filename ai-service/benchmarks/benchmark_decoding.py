"""Time and peak memory for reading one large photo as JPEG, MPO and PNG, up to the model input.

    .\\venv\\Scripts\\python.exe benchmarks\\benchmark_decoding.py [CAMERA_PHOTO.jpg]

With a real MPO photo, the JPEG is the first picture cut out of the same file, so both hold the same pixels.
Without one, a 24-megapixel photo is generated. Each format runs in its own process, one after another.
"""

import io
import json
import struct
import subprocess
import sys

import benchmark_inference as base  # also puts the service on the import path

from PIL import Image


def build(kind, path):
    if path:
        with open(path, "rb") as f:
            data = f.read()
    else:
        with Image.open(io.BytesIO(base.small_photo("cotton"))) as im:
            large = im.convert("RGB").resize((6000, 4000), Image.Resampling.BICUBIC)
        buf = io.BytesIO()
        large.save(buf, "MPO", quality=90, save_all=True, append_images=[large.resize((640, 424)), large.resize((1620, 1080))])
        data = buf.getvalue()
    if kind == "mpo":
        return data
    with Image.open(io.BytesIO(data)) as im:
        first = data[:im.mpinfo[0xB002][0]["Size"]]
    if kind == "jpeg":
        # Remove the picture list, so that the file really is a plain JPEG.
        at = first.index(b"\xff\xe2", 0, 200_000)
        while first[at + 4:at + 8] != b"MPF\x00":
            at = first.index(b"\xff\xe2", at + 2)
        return first[:at] + first[at + 2 + struct.unpack(">H", first[at + 2:at + 4])[0]:]
    with Image.open(io.BytesIO(first)) as im:
        buf = io.BytesIO()
        im.convert("RGB").save(buf, "PNG", compress_level=1)
    return buf.getvalue()


def child(kind, path):
    from app.services.model_manager import ModelManager
    from app.utils.image_validation import decode_rgb

    transform = ModelManager("cpu")
    transform.load_all()
    transform = transform.get_predictor("cotton").transform
    if kind == "none":
        print(json.dumps({"peak_mb": base.peak_rss_mb()}))
        return
    data = sys.stdin.buffer.read()
    image, fmt = decode_rgb(data)
    out = {"format": fmt, "size": image.size, "file_mb": round(len(data) / 2**20, 2)}
    out["read_and_check"] = base.measure(lambda: decode_rgb(data), 2, 15, lambda: None)
    out["model_input"] = base.measure(lambda: transform(image), 2, 15, lambda: None)
    out["both"] = base.measure(lambda: transform(decode_rgb(data)[0]), 2, 15, lambda: None)
    print(json.dumps({**out, "peak_mb": base.peak_rss_mb()}))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        child(sys.argv[2], None)
    else:
        photo = sys.argv[1] if len(sys.argv) > 1 else None
        for kind in ("none", "jpeg", "mpo", "png"):
            raw = b"" if kind == "none" else build(kind, photo)
            done = subprocess.run([sys.executable, __file__, "--child", kind], input=raw, capture_output=True, check=True)
            print(kind, done.stdout.decode().strip().splitlines()[-1])

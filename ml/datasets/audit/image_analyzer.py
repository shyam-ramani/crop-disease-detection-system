"""Non-destructive image integrity, hashing, perceptual dHash, and blur analysis."""

import hashlib
import os
from dataclasses import dataclass
from typing import Optional
from PIL import Image, ImageFilter

BLUR_LAPLACIAN_THRESHOLD = 35.0
EXTREMELY_SMALL_MIN_SIDE = 64
UNUSUAL_ASPECT_RATIO = 4.0

FORMAT_TO_EXTS = {
    "JPEG": {".jpg", ".jpeg"},
    "PNG": {".png"},
    "BMP": {".bmp"},
    "GIF": {".gif"},
    "WEBP": {".webp"},
    "TIFF": {".tif", ".tiff"},
}


@dataclass
class ImageRecord:
    dataset_id: str
    sub_dataset: str
    split: str
    class_name: str
    file_path: str
    rel_path: str
    extension: str
    file_size: int
    width: int
    height: int
    mode: str
    actual_format: str
    sha256: str
    dhash: Optional[int]
    blur_score: Optional[float]
    corrupted: bool
    error_message: str
    flags: str


def compute_dhash(img: Image.Image, hash_size: int = 8) -> int:
    """Compute 64-bit difference hash (dHash) from a Pillow Image."""
    gray = img.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
    pixels = list(gray.getdata())
    bits = 0
    for row in range(hash_size):
        row_start = row * (hash_size + 1)
        for col in range(hash_size):
            bits = (bits << 1) | (1 if pixels[row_start + col] > pixels[row_start + col + 1] else 0)
    return bits


def compute_blur_score(img: Image.Image) -> float:
    """Compute Laplacian variance on a standardized max-256px grayscale thumbnail."""
    thumb = img.convert("L")
    thumb.thumbnail((256, 256), Image.Resampling.BILINEAR)
    lap = thumb.filter(ImageFilter.Kernel((3, 3), [0, 1, 0, 1, -4, 1, 0, 1, 0], scale=1, offset=128))
    vals = [v - 128 for v in lap.getdata()]
    if not vals:
        return 0.0
    mean = sum(vals) / len(vals)
    return sum((v - mean) ** 2 for v in vals) / len(vals)


def analyze_image(args: tuple) -> ImageRecord:
    """Analyze a single image file without modifying it."""
    dataset_id, sub_dataset, split, class_name, file_path, rel_path = args
    ext = os.path.splitext(file_path)[1].lower()
    try:
        file_size = os.path.getsize(file_path)
    except OSError as e:
        return ImageRecord(
            dataset_id, sub_dataset, split, class_name, file_path, rel_path,
            ext, 0, 0, 0, "", "", "", None, None, True, str(e), "unreadable"
        )

    h = hashlib.sha256()
    try:
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        sha256 = h.hexdigest()
    except OSError as e:
        return ImageRecord(
            dataset_id, sub_dataset, split, class_name, file_path, rel_path,
            ext, file_size, 0, 0, "", "", "", None, None, True, str(e), "unreadable"
        )

    flags = []
    try:
        with Image.open(file_path) as im:
            im.verify()
        with Image.open(file_path) as im:
            im.load()
            w, h_px = im.size
            mode = im.mode
            fmt = im.format or ""
            dhash = compute_dhash(im)
            blur = compute_blur_score(im)
    except Exception as e:
        return ImageRecord(
            dataset_id, sub_dataset, split, class_name, file_path, rel_path,
            ext, file_size, 0, 0, "", "", sha256, None, None, True, str(e), "corrupted"
        )

    if min(w, h_px) < EXTREMELY_SMALL_MIN_SIDE:
        flags.append("extremely_small")
    aspect = max(w, h_px) / max(1, min(w, h_px))
    if aspect > UNUSUAL_ASPECT_RATIO:
        flags.append("unusual_aspect_ratio")
    if mode in ("L", "1", "LA"):
        flags.append("grayscale")
    elif mode != "RGB":
        flags.append(f"non_rgb_mode:{mode}")
    if blur < BLUR_LAPLACIAN_THRESHOLD:
        flags.append("blurry_candidate")
    expected_exts = FORMAT_TO_EXTS.get(fmt.upper())
    if expected_exts and ext not in expected_exts:
        flags.append(f"incorrect_extension:{fmt}")

    return ImageRecord(
        dataset_id, sub_dataset, split, class_name, file_path, rel_path,
        ext, file_size, w, h_px, mode, fmt, sha256, dhash, round(blur, 2),
        False, "", ";".join(flags)
    )

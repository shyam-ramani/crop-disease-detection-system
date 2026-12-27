"""In-memory image upload validation without permanent disk storage."""

import io
import warnings
from typing import Tuple

import anyio
from fastapi import UploadFile, status
from PIL import Image, ImageOps

from app.core.errors import ServiceError

# MPO is a JPEG photo with more pictures (usually previews) behind it. Many cameras save it as ".jpg".
# Like every JPEG viewer, we decode only the first picture and never touch the others.
ALLOWED_FORMATS = {"JPEG", "MPO", "PNG", "WEBP"}
# Guard against decompression bombs (~50 MP max)
Image.MAX_IMAGE_PIXELS = 50_000_000
# Below this there is no usable leaf detail: the models would upscale 7x or more.
MIN_IMAGE_SIDE = 32
# Preprocessing scales the short side to 256 px, so a long thin image within the pixel limit
# (e.g. 32 x 1,500,000) would grow to gigabytes.
MAX_ASPECT_RATIO = 20


def _bad_request(code: str, detail: str) -> ServiceError:
    return ServiceError(status.HTTP_400_BAD_REQUEST, code, detail)


def decode_rgb(raw_bytes: bytes) -> Tuple[Image.Image, str]:
    """Verify format and integrity, then return an EXIF-corrected RGB image."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(raw_bytes)) as im:
                fmt = (im.format or "").upper()
                if fmt not in ALLOWED_FORMATS:
                    raise ServiceError(
                        status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                        "UNSUPPORTED_FORMAT",
                        f"Unsupported image format '{fmt or 'unknown'}'. Allowed: JPEG, PNG, WebP.",
                    )
                if min(im.size) < MIN_IMAGE_SIDE:
                    raise _bad_request(
                        "IMAGE_TOO_SMALL",
                        f"Image is too small. Each side must be at least {MIN_IMAGE_SIDE} pixels.",
                    )
                if max(im.size) > MAX_ASPECT_RATIO * min(im.size):
                    raise _bad_request(
                        "INVALID_DIMENSIONS",
                        f"Image is too long and thin. The sides may differ by at most {MAX_ASPECT_RATIO} times.",
                    )
                im.verify()

            with Image.open(io.BytesIO(raw_bytes)) as im:
                im.load()
                return ImageOps.exif_transpose(im).convert("RGB"), fmt
    except (ServiceError, MemoryError):  # running out of memory is our failure, not a bad photo
        raise
    except (Image.DecompressionBombWarning, Image.DecompressionBombError):
        raise _bad_request("IMAGE_TOO_LARGE", "Image resolution exceeds safe processing limits.")
    except Exception:
        raise _bad_request("INVALID_IMAGE", "Invalid or corrupted image file.")


async def validate_and_load_rgb(file: UploadFile, max_bytes: int) -> Tuple[Image.Image, str]:
    """Read uploaded bytes in memory, validate format & integrity, and return an RGB PIL Image."""
    if file is None or not file.filename:
        raise _bad_request("NO_IMAGE", "No image file provided.")

    chunks = []
    total = 0
    try:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                raise ServiceError(
                    status.HTTP_413_CONTENT_TOO_LARGE,
                    "FILE_TOO_LARGE",
                    f"Uploaded file exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB.",
                )
            chunks.append(chunk)
    finally:
        await file.close()

    if total == 0:
        raise _bad_request("EMPTY_FILE", "Uploaded file is empty.")

    # Decoding a large photo takes long enough to stall other requests, so keep it off the event loop.
    try:
        return await anyio.to_thread.run_sync(decode_rgb, b"".join(chunks))
    except MemoryError:
        raise ServiceError(
            status.HTTP_503_SERVICE_UNAVAILABLE, "INSUFFICIENT_MEMORY",
            "The service is temporarily out of memory. Please try again later.") from None

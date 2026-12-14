"""In-memory image upload validation without permanent disk storage."""

import io
import warnings
from typing import Tuple

from fastapi import HTTPException, UploadFile, status
from PIL import Image, ImageOps

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
# Guard against decompression bombs (~50 MP max)
Image.MAX_IMAGE_PIXELS = 50_000_000


async def validate_and_load_rgb(file: UploadFile, max_bytes: int) -> Tuple[Image.Image, str]:
    """Read uploaded bytes in memory, validate format & integrity, and return an RGB PIL Image."""
    if file is None or not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No image file provided.")

    chunks = []
    total = 0
    try:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                raise HTTPException(
                    status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                    detail=f"Uploaded file exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB.",
                )
            chunks.append(chunk)
    finally:
        await file.close()

    if total == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")

    raw_bytes = b"".join(chunks)
    buf = io.BytesIO(raw_bytes)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(buf) as im:
                fmt = (im.format or "").upper()
                if fmt not in ALLOWED_FORMATS:
                    raise HTTPException(
                        status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                        detail=f"Unsupported image format '{fmt or 'unknown'}'. Allowed: JPEG, PNG, WebP.",
                    )
                im.verify()

            buf.seek(0)
            with Image.open(buf) as im:
                im.load()
                rgb = ImageOps.exif_transpose(im).convert("RGB")
                return rgb, fmt
    except HTTPException:
        raise
    except (Image.DecompressionBombWarning, Image.DecompressionBombError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Image resolution exceeds safe processing limits.",
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or corrupted image file.",
        )
    finally:
        buf.close()

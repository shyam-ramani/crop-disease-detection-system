"""A corrected COPY of a photo with difficult light. The original is never changed, and the copy never decides alone.

Left out on purpose: white balance, because the colour of a leaf is the evidence, and sharpening, because it invents details.
"""

from typing import List, Tuple

import numpy as np
from PIL import Image, ImageFilter

MAX_GAIN = 2.5  # more would mostly amplify noise
MAX_SIDE = 1024
_LOW, _HIGH = 1, 99  # percent of the pixels that stay inside the new range


def enhance(rgb: Image.Image, noisy: bool) -> Tuple[Image.Image, List[str]]:
    """Return a new picture and the steps used. Only the brightness changes, never the colour channels."""
    copy = rgb.copy()
    copy.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.BILINEAR)
    steps = []
    if noisy:
        copy = copy.filter(ImageFilter.MedianFilter(3))
        steps.append("NOISE_REDUCED")
    y, cb, cr = copy.convert("YCbCr").split()
    light = np.asarray(y, dtype=np.float32)
    low, high = np.percentile(light, (_LOW, _HIGH))
    gain = min(MAX_GAIN, 235.0 / max(high - low, 1.0))
    if gain > 1.02 or gain < 0.98:
        centre = 128.0 if gain == MAX_GAIN else 10.0 + gain * (light.mean() - low)
        light = np.clip((light - light.mean()) * gain + centre, 0, 255)
        steps.append("LIGHT_AND_CONTRAST_CORRECTED")
        copy = Image.merge("YCbCr", (Image.fromarray(light.round().astype(np.uint8)), cb, cr)).convert("RGB")
    return copy, steps

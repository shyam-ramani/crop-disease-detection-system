"""Simple colour measurements shared by the steps. A colour is not a plant: a green car also has green pixels."""

from typing import Tuple

import numpy as np
from PIL import Image


def small(rgb: Image.Image, long_side: int = 256) -> Image.Image:
    scale = long_side / max(rgb.size)
    if scale == 1:
        return rgb
    return rgb.resize(tuple(max(1, round(s * scale)) for s in rgb.size), Image.Resampling.BILINEAR, reducing_gap=2.0)


def leaf_colours(rgb: Image.Image) -> Tuple[np.ndarray, np.ndarray]:
    """Two masks: pixels with a colour that leaves can have (yellow-brown to green), and the green ones among them."""
    hue, saturation, value = (np.asarray(c, dtype=np.float32) for c in rgb.convert("HSV").split())
    degrees = hue * (360 / 255)
    coloured = (saturation >= 40) & (value >= 25)
    return coloured & (degrees >= 15) & (degrees <= 170), coloured & (degrees >= 65) & (degrees <= 170)

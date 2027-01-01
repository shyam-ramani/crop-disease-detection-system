"""Grad-CAM: which part of the photo the model used for a class. It is no outline and no size of a symptom."""

import base64
import io
from typing import List

import numpy as np
import torch
from PIL import Image

from app.schemas.image_analysis import Region
from app.services.execution import InvalidModelOutput

SHOWN_FROM = 0.5  # half of the highest value: the usual choice for such maps, not a medical or farming limit
PICTURE_SIDE = 448


class Look:
    """One pass of the disease model, kept so that several steps can use it. The weights are only read."""

    def __init__(self, predictor, rgb: Image.Image):
        x = predictor.transform(rgb).unsqueeze(0).to(predictor.device)
        with torch.no_grad():
            features = predictor.model.features(x)
        self._features = features.detach().requires_grad_(True)
        with torch.enable_grad():
            pooled = torch.flatten(predictor.model.avgpool(self._features), 1)
            self._logits = predictor.model.classifier(pooled)[0]
        self.energy = float(torch.logsumexp(self._logits.detach().double(), 0))  # low if no class fits well
        self.class_names = predictor.class_names

    def heat_map(self, class_name: str) -> np.ndarray:
        """Values from 0 to 1 for the whole photo. All zero if nothing spoke for the class."""
        index = self.class_names.index(class_name)
        gradient, = torch.autograd.grad(self._logits[index], self._features, retain_graph=True)
        heat = torch.relu((gradient.mean((2, 3), keepdim=True) * self._features).sum(1))[0].detach().cpu().numpy().astype(np.float64)
        if not np.isfinite(heat).all():
            raise InvalidModelOutput("The heat map is not finite.")
        return heat / heat.max() if heat.max() > 0 else np.zeros_like(heat)


def regions(heat: np.ndarray) -> List[Region]:
    """Boxes around connected fields that reach half of the highest value, strongest first."""
    rows, cols = heat.shape
    open_fields = {(int(r), int(c)) for r, c in np.argwhere(heat >= SHOWN_FROM)}
    found = []
    while open_fields:
        group, todo = [], [open_fields.pop()]
        while todo:
            r, c = todo.pop()
            group.append((r, c))
            for near in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                if near in open_fields:
                    open_fields.remove(near)
                    todo.append(near)
        rs, cs = zip(*group)
        box = Region(left=round(min(cs) / cols, 4), top=round(min(rs) / rows, 4),
                     right=round((max(cs) + 1) / cols, 4), bottom=round((max(rs) + 1) / rows, 4))
        found.append((-max(heat[r, c] for r, c in group), min(group), box))
    return [box for _, _, box in sorted(found, key=lambda f: f[:2])]


def overlap(first: np.ndarray, second: np.ndarray) -> float:
    a, b = first >= SHOWN_FROM, second >= SHOWN_FROM
    union = int((a | b).sum())
    return round(int((a & b).sum()) / union, 4) if union else 0.0


def picture(rgb: Image.Image) -> str:
    """Small JPEG as base64 text. A new file, so no camera data and no place can be in it."""
    copy = Image.fromarray(np.asarray(rgb.convert("RGB")))
    copy.thumbnail((PICTURE_SIDE, PICTURE_SIDE), Image.Resampling.BILINEAR)
    out = io.BytesIO()
    copy.save(out, format="JPEG", quality=85)
    return base64.b64encode(out.getvalue()).decode("ascii")


def overlay(rgb: Image.Image, heat: np.ndarray) -> Image.Image:
    """The fields are drawn with hard edges on purpose: a smooth map would look more exact than it is."""
    base = rgb.copy()
    base.thumbnail((PICTURE_SIDE, PICTURE_SIDE), Image.Resampling.BILINEAR)
    mask = Image.fromarray((heat * 150).round().astype(np.uint8)).resize(base.size, Image.Resampling.NEAREST)
    return Image.composite(Image.new("RGB", base.size, (255, 60, 0)), base, mask)

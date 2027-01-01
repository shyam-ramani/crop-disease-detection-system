"""Tools for a future model that can find several diseases on one leaf. No such model exists, because no trustworthy labels exist.

Labels are tables with one column per disease: 1 seen, 0 looked for and not seen, NaN nobody looked. NaN is never treated as "not there".
"""

import numpy as np
import torch
from torch import nn


class SeparateScores(nn.Module):
    """One yes-or-no score per disease on top of image features. Unlike softmax, the scores do not compete. Never trained so far."""

    def __init__(self, features: int, diseases: int):
        super().__init__()
        self.score = nn.Linear(features, diseases)

    def forward(self, x):
        return self.score(x)


def loss(logits: torch.Tensor, labels: torch.Tensor) -> torch.Tensor:
    known = ~torch.isnan(labels)
    if not known.any():
        raise ValueError("No label is known in this group of photos.")
    return nn.functional.binary_cross_entropy_with_logits(logits[known], labels[known])


def check_labels(labels, names, healthy="healthy"):
    """Problems that must be solved by a person before training. Returns a list of texts."""
    y, problems = np.asarray(labels, dtype=float), []
    if y.ndim != 2 or y.shape[1] != len(names):
        raise ValueError("One column per name is needed.")
    if not np.isin(y[~np.isnan(y)], (0, 1)).all():
        raise ValueError("Labels are 1, 0 or NaN.")
    if healthy in names:
        h = names.index(healthy)
        both = np.flatnonzero((y[:, h] == 1) & (np.nansum(np.delete(y, h, 1), axis=1) > 0))
        problems += [f"photo {i}: healthy and diseased at the same time" for i in both]
    problems += [f"photo {i}: no label at all" for i in np.flatnonzero(np.isnan(y).all(1))]
    if not ((y == 1).sum(1) > 1).any():
        problems.append("no photo has two diseases, so finding several diseases cannot be learned or measured")
    return problems


def together(labels):
    """How often two diseases were seen on the same photo."""
    seen = (np.asarray(labels, dtype=float) == 1).astype(int)
    return seen.T @ seen


def measure(labels, scores, names, limits):
    """Precision and recall for each disease alone, only on photos where somebody looked for it. None if it cannot be computed."""
    y, s = np.asarray(labels, dtype=float), np.asarray(scores, dtype=float)
    if y.shape != s.shape or y.shape[1] != len(names) or len(limits) != len(names):
        raise ValueError("Labels, scores, names and limits do not fit together.")
    found = s >= np.asarray(limits)
    out, f1s = {}, []
    for i, name in enumerate(names):
        known = ~np.isnan(y[:, i])
        real, said = y[known, i] == 1, found[known, i]
        hit = int((real & said).sum())
        precision, recall = (hit / int(n) if n else None for n in (said.sum(), real.sum()))
        f1 = None if real.sum() == 0 else 2 * hit / (int(real.sum()) + int(said.sum()))
        out[name] = {"photos": int(known.sum()), "seen": int(real.sum()), "precision": precision, "recall": recall, "f1": f1}
        f1s += [] if f1 is None else [f1]
    complete = ~np.isnan(y).any(1)
    exact = (found[complete] == (y[complete] == 1)).all(1)
    several = (y[complete] == 1).sum(1) > 1
    return {"per_disease": out, "macro_f1": float(np.mean(f1s)) if f1s else None,
            "all_right": float(exact.mean()) if len(exact) else None, "photos_with_several": int(several.sum()),
            "all_right_with_several": float(exact[several].mean()) if several.any() else None}

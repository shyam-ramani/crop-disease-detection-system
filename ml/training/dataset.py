"""PyTorch Dataset loader backed by verified processed metadata.csv."""

import csv
import os
from typing import Dict, List, Tuple

from PIL import Image
from torch.utils.data import Dataset
from torchvision import transforms

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


def get_eval_transform() -> transforms.Compose:
    return transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
    ])


def load_metadata_splits(repo_root: str, crop: str) -> Tuple[List[str], Dict[str, List[Tuple[str, int]]]]:
    """Read class names and split samples from ml/datasets/processed/{crop}/metadata.csv."""
    meta_path = os.path.join(repo_root, "ml", "datasets", "processed", crop, "metadata.csv")
    if not os.path.isfile(meta_path):
        raise FileNotFoundError(f"Missing metadata.csv: {meta_path}")

    rows = []
    with open(meta_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append(r)

    # Verify zero augmented images in val/test
    for r in rows:
        is_aug = str(r["is_augmented"]).strip().lower() == "true"
        if r["split"] in ("val", "test") and is_aug:
            raise AssertionError(f"Leakage detected: augmented image in {r['split']}: {r['processed_image_path']}")

    class_names = sorted({r["unified_class"] for r in rows})
    cls_to_idx = {c: i for i, c in enumerate(class_names)}

    splits: Dict[str, List[Tuple[str, int]]] = {"train": [], "val": [], "test": []}
    for r in rows:
        sp = r["split"]
        if sp not in splits:
            continue
        abs_img = os.path.join(repo_root, r["processed_image_path"])
        if not os.path.isfile(abs_img):
            raise FileNotFoundError(f"Missing processed image: {abs_img}")
        splits[sp].append((abs_img, cls_to_idx[r["unified_class"]]))

    return class_names, splits


class MetadataImageDataset(Dataset):
    """Dataset reading (path, label) pairs from verified metadata.csv."""

    def __init__(self, samples: List[Tuple[str, int]], transform=None):
        self.samples = samples
        self.transform = transform

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int):
        path, label = self.samples[idx]
        with Image.open(path) as im:
            img = im.convert("RGB")
        if self.transform is not None:
            img = self.transform(img)
        return img, label

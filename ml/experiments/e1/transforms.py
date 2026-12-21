"""Single source of truth for Experiment E1 preprocessing and online augmentation.

Design goals:
1. Exact orientation parity with ai-service/app/utils/image_validation.py
   via ImageOps.exif_transpose() applied exactly once before tensor conversion.
2. Aspect-ratio-preserving Resize(256, BILINEAR) -> CenterCrop(224) for
   training, validation, testing, and E1 inference.
3. Online training-only augmentation with reflect padding to avoid black
   rotation corner artifacts baked into the baseline static _aug1.jpg copies.
4. No E2/E3/E4 transforms (no RandomResizedCrop, no ColorJitter, no RandAugment,
   no MixUp/CutMix, no label smoothing).
"""

import random
from typing import Tuple

from PIL import Image, ImageOps
from torchvision import transforms
from torchvision.transforms import InterpolationMode
from torchvision.transforms import functional as TF

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]
RESIZE_SHORT_SIDE = 256
CROP_SIZE = 224
MAX_ROTATION_DEG = 10.0


def load_rgb_exif(path: str) -> Image.Image:
    """Open image from disk, apply EXIF orientation exactly once, convert to RGB."""
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im)
        return im.convert("RGB")


class ReflectRotate:
    """Rotate a PIL image mildly using reflect padding so corners are never black."""

    def __init__(self, max_degrees: float = MAX_ROTATION_DEG) -> None:
        self.max_degrees = float(max_degrees)

    def __call__(self, img: Image.Image) -> Image.Image:
        angle = random.uniform(-self.max_degrees, self.max_degrees)
        if abs(angle) < 1e-3:
            return img
        w, h = img.size
        # Pad with reflection, rotate with bilinear interpolation, then center-crop back.
        pad_x = max(8, int(w * 0.12))
        pad_y = max(8, int(h * 0.12))
        padded = TF.pad(img, padding=[pad_x, pad_y, pad_x, pad_y], padding_mode="reflect")
        rotated = TF.rotate(padded, angle=angle, interpolation=InterpolationMode.BILINEAR)
        return TF.center_crop(rotated, output_size=[h, w])


def get_e1_eval_transform() -> transforms.Compose:
    """Deterministic preprocessing shared by val, test, and E1 inference."""
    return transforms.Compose([
        transforms.Resize(RESIZE_SHORT_SIDE, interpolation=InterpolationMode.BILINEAR),
        transforms.CenterCrop(CROP_SIZE),
        transforms.ToTensor(),
        transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
    ])


def get_e1_train_transform() -> transforms.Compose:
    """Online training-only baseline augmentation (symptom-preserving, no black borders)."""
    return transforms.Compose([
        transforms.Resize(RESIZE_SHORT_SIDE, interpolation=InterpolationMode.BILINEAR),
        transforms.CenterCrop(CROP_SIZE),
        transforms.RandomHorizontalFlip(p=0.5),
        ReflectRotate(max_degrees=MAX_ROTATION_DEG),
        transforms.ToTensor(),
        transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
    ])


def get_preprocessing_config() -> dict:
    """Return serializable metadata describing the E1 preprocessing contract."""
    return {
        "exif_transpose": True,
        "exif_transpose_applied_once": True,
        "color_mode": "RGB",
        "resize_short_side": RESIZE_SHORT_SIDE,
        "resize_interpolation": "BILINEAR",
        "crop_strategy": "CenterCrop",
        "crop_size": CROP_SIZE,
        "normalization_mean": IMAGENET_MEAN,
        "normalization_std": IMAGENET_STD,
        "static_offline_augmentation": False,
        "train_online_augmentation": [
            "RandomHorizontalFlip(p=0.5)",
            f"ReflectRotate(max_degrees={MAX_ROTATION_DEG}, padding_mode='reflect', interpolation='BILINEAR')",
        ],
        "val_test_augmentation": [],
    }


def verify_eval_parity(image_size: Tuple[int, int] = (400, 300)) -> bool:
    """Quick self-check confirming eval transform outputs a (3, 224, 224) float tensor."""
    dummy = Image.new("RGB", image_size, color=(100, 140, 80))
    tensor = get_e1_eval_transform()(dummy)
    return tuple(tensor.shape) == (3, CROP_SIZE, CROP_SIZE)

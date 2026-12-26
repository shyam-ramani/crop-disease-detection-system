"""Experiment E2 transforms: stronger medically reasonable online augmentation.

Only training-time augmentation differs from E1:
1. RandomResizedCrop(224, scale=(0.75, 1.0), ratio=(0.85, 1.15), BILINEAR)
2. Mild ColorJitter(brightness=0.15, contrast=0.15, saturation=0.10, hue=0.015)
3. RandomHorizontalFlip(p=0.5)
4. ReflectRotate(max_degrees=10.0)
5. ToTensor() + ImageNet Normalize

Validation and test use the exact E1 eval transform (Resize(256, BILINEAR) -> CenterCrop(224)).
"""

from torchvision import transforms
from torchvision.transforms import InterpolationMode

from ml.experiments.e1.transforms import (
    CROP_SIZE,
    IMAGENET_MEAN,
    IMAGENET_STD,
    MAX_ROTATION_DEG,
    ReflectRotate,
    get_e1_eval_transform,
    load_rgb_exif,
)

E2_RRC_SCALE = (0.75, 1.0)
E2_RRC_RATIO = (0.85, 1.15)
E2_JITTER = {"brightness": 0.15, "contrast": 0.15, "saturation": 0.10, "hue": 0.015}


def get_e2_train_transform() -> transforms.Compose:
    return transforms.Compose([
        transforms.RandomResizedCrop(
            size=CROP_SIZE,
            scale=E2_RRC_SCALE,
            ratio=E2_RRC_RATIO,
            interpolation=InterpolationMode.BILINEAR,
        ),
        transforms.ColorJitter(**E2_JITTER),
        transforms.RandomHorizontalFlip(p=0.5),
        ReflectRotate(max_degrees=MAX_ROTATION_DEG),
        transforms.ToTensor(),
        transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
    ])


def get_e2_eval_transform() -> transforms.Compose:
    return get_e1_eval_transform()


def get_e2_preprocessing_config() -> dict:
    return {
        "exif_transpose": True,
        "exif_transpose_applied_once": True,
        "color_mode": "RGB",
        "eval_resize_short_side": 256,
        "eval_resize_interpolation": "BILINEAR",
        "eval_crop_strategy": "CenterCrop",
        "crop_size": CROP_SIZE,
        "normalization_mean": IMAGENET_MEAN,
        "normalization_std": IMAGENET_STD,
        "static_offline_augmentation": False,
        "train_online_augmentation": [
            f"RandomResizedCrop(size={CROP_SIZE}, scale={E2_RRC_SCALE}, ratio={E2_RRC_RATIO}, interpolation='BILINEAR')",
            f"ColorJitter(brightness={E2_JITTER['brightness']}, contrast={E2_JITTER['contrast']}, saturation={E2_JITTER['saturation']}, hue={E2_JITTER['hue']})",
            "RandomHorizontalFlip(p=0.5)",
            f"ReflectRotate(max_degrees={MAX_ROTATION_DEG}, padding_mode='reflect', interpolation='BILINEAR')",
        ],
        "val_test_augmentation": [],
    }

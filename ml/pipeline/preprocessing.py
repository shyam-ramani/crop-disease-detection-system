"""How a photo becomes model input. The same settings must be used in training, evaluation and the service.

Order: decode, turn by EXIF, RGB, resize, (training only: augmentation), tensor, normalise.
"""

from torchvision import transforms
from torchvision.transforms import InterpolationMode

from ml.experiments.e1.transforms import IMAGENET_MEAN, IMAGENET_STD, MAX_ROTATION_DEG, ReflectRotate, load_rgb_exif  # noqa: F401
from ml.pipeline.common import PipelineError, check_keys

SQUASH = {"method": "squash", "size": 224}  # V1
CENTER_CROP = {"method": "center_crop", "resize_short_side": 256, "crop_size": 224}  # V2
AUGMENTATIONS = {
    "none": [],
    "flip_rotate": ["RandomHorizontalFlip(p=0.5)", f"ReflectRotate(max_degrees={MAX_ROTATION_DEG})"],  # the V2 recipe
}


def config(given: dict = None) -> dict:
    given = dict(CENTER_CROP) if given is None else given
    if not isinstance(given, dict) or given.get("method") not in ("squash", "center_crop"):
        raise PipelineError("invalid_config", "preprocessing.method must be 'squash' or 'center_crop'.")
    sizes = {"size"} if given["method"] == "squash" else {"resize_short_side", "crop_size"}
    check_keys(given, {"method"} | sizes, set(), "preprocessing")
    if any(type(given[k]) is not int or not 32 <= given[k] <= 1024 for k in sizes) or given.get("crop_size", 0) > given.get("resize_short_side", 0):
        raise PipelineError("invalid_config", "Image sizes must be 32 to 1024, and the cut may not be larger than the resized photo.")
    return dict(given)


def describe(cfg: dict, augmentation: str) -> dict:
    """Full written form, saved with each run and each model."""
    return {**cfg, "decode": "Pillow", "exif_transpose": True, "color_mode": "RGB", "interpolation": "BILINEAR",
            "normalization_mean": IMAGENET_MEAN, "normalization_std": IMAGENET_STD,
            "training_only_augmentation": AUGMENTATIONS[augmentation], "val_test_augmentation": []}


def service_value(cfg: dict):
    """The `preprocessing` value that the present V1 loader understands. It can only squash to 224, or cut the centre."""
    if cfg["method"] == "squash":
        if cfg["size"] != 224:
            raise PipelineError("not_servable", "The service can only squash photos to 224 x 224.")
        return None
    return {"exif_transpose": True, "color_mode": "RGB", "crop_strategy": "CenterCrop", "resize_short_side": cfg["resize_short_side"],
            "interpolation": "BILINEAR", "crop_size": cfg["crop_size"], "normalize_mean": IMAGENET_MEAN, "normalize_std": IMAGENET_STD}


def transform(cfg: dict, augmentation: str = "none") -> transforms.Compose:
    """Without augmentation the result is always the same for the same photo."""
    if augmentation not in AUGMENTATIONS:
        raise PipelineError("invalid_config", f"augmentation must be one of {sorted(AUGMENTATIONS)}.")
    if cfg["method"] == "squash":
        steps = [transforms.Resize((cfg["size"], cfg["size"]))]
    else:
        steps = [transforms.Resize(cfg["resize_short_side"], interpolation=InterpolationMode.BILINEAR), transforms.CenterCrop(cfg["crop_size"])]
    if augmentation == "flip_rotate":
        steps += [transforms.RandomHorizontalFlip(p=0.5), ReflectRotate(max_degrees=MAX_ROTATION_DEG)]
    return transforms.Compose([*steps, transforms.ToTensor(), transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD)])

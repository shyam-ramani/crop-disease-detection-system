"""Shared settings for E7: experimental models for diseases V1/V2 do not cover.

E7 is isolated. It reads raw images, and writes only below this folder and to
ml/models/experimental/. It never touches the V1 or V2 weights or registries.
"""

import hashlib
import os
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, "data")
OUT_DIR = os.path.join(HERE, "outputs")
CKPT_DIR = os.path.join(REPO_ROOT, "ml", "models", "experimental")
SEED = 42
N_FOLDS = 4
HOLDOUT_FRACTION = 0.20

# Fixed before any E7 model was trained. These are project rules of thumb that
# keep every class measurable; they are not published standards.
MIN_NEW_CLASS_IMAGES = 100       # a class V1/V2 does not have
MIN_NEW_CLASS_GROUPS = 60        # independent leaf groups in that class
MIN_SUPPORT_CLASS_IMAGES = 60    # classes included for contrast
MIN_HOLDOUT_IMAGES = 15

# Photos this similar were the same leaf, re-shot, when pairs were viewed.
SAME_LEAF_COSINE = 0.92
CONFLICT_COSINE = 0.96

KENYA_CLASSES = {
    "ARHHY_healthy leaves": "healthy",
    "ARHHY_MYCOAR_passalora arachidicola": "early_leaf_spot",
    "ARHHY_MYCOBE_nothapassalora personata": "late_leaf_spot",
    "ARHHY_PUCCAR_puccinia arachidis": "rust",
    "ARHHY_PHOMAR_phoma arachidicola": "web_blotch",
    "ARHHY_GRV000_groundnut rosette virus": "rosette_virus",
}
COTTON_CLASSES = {
    "Alternaria": "alternaria_leaf_spot",
    "Bacterial_Blight": "bacterial_blight",
    "Cercospora": "cercospora_leaf_spot",
    "Grey_Mildew": "grey_mildew",
    "Healthy": "healthy",
}
DATASETS = {
    "groundnut_zenodo_17053222": {
        "crop": "groundnut",
        "root": "ml/datasets/raw/groundnut/zenodo_17053222/extracted",
        "classes": KENYA_CLASSES,
        "new_classes": ["web_blotch"],
        "license": "CC BY 4.0",
        "source": "https://doi.org/10.5281/zenodo.17053222",
        "geography": "Kenya",
    },
    "cotton_agml_6hm6pc3y43": {
        "crop": "cotton",
        "root": "ml/datasets/raw/cotton/hf_agml_6hm6pc3y43/extracted",
        "classes": COTTON_CLASSES,
        "new_classes": ["cercospora_leaf_spot", "grey_mildew"],
        "license": "CC BY 4.0",
        "source": "https://doi.org/10.17632/6hm6pc3y43.2 (Hugging Face mirror Project-AgML/cotton_disease_classification)",
        "geography": "Not documented; the only photo with usable GPS is in central India (about 20.7 N, 78.9 E)",
    },
}


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def manifest_path(dataset: str) -> str:
    return os.path.join(DATA_DIR, f"{dataset}_manifest.csv")

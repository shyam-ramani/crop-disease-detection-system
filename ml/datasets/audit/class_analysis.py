"""Class distribution and biological/stress category classification."""

from typing import Tuple


def classify_condition(dataset_id: str, class_name: str) -> Tuple[str, str]:
    """Return (condition_category, review_note) without guessing from filenames.

    Categories: healthy, fungal_disease, bacterial_disease, viral_disease,
    pest_or_mite, abiotic_stress, mixed_or_uncertain.
    """
    c = class_name.strip().lower()

    if "healthy" in c or c == "control":
        return "healthy", ""

    # Abiotic stress (nutrient deficiency, herbicide damage, physiological disorder)
    if (
        "nutrition" in c or "nutritional" in c or "deficien" in c
        or "herbicide" in c or "physiological" in c
    ):
        return "abiotic_stress", "Abiotic stress (nutrient deficiency / herbicide / physiological disorder, not fungal)"

    # Viral
    if "virus" in c or "mosaic" in c or "rosette" in c:
        return "viral_disease", ""

    # Bacterial
    if "bacterial" in c:
        return "bacterial_disease", ""

    # Pest / Mite / Complex
    if (
        "whitefly" in c or "mite" in c or "trips" in c or "thrips" in c
        or "murda" in c or "jassid" in c or "leaf miner" in c
        or "leafminer" in c or "insect" in c
    ):
        return "pest_or_mite", "Pest/mite or complex (manual review if co-infection)"

    # Fungal
    fungal_keywords = (
        "rust", "septoria", "cercospora", "cerocospora", "powdery mildew",
        "anthracnos", "damping_off", "leaf spot", "leaf_spot", "blight",
        "scab", "mold", "black rot", "alternaria", "wilt",
    )
    if any(k in c for k in fungal_keywords):
        if "leaf spot" in c or "leaf_spot" in c:
            if "bell_pepper" in c:
                return "mixed_or_uncertain", "Bell pepper leaf spot can be bacterial or fungal; needs manual review"
        return "fungal_disease", ""

    # Uncertain / generic symptoms (e.g. Yellowish, diseased)
    if "yellowish" in c or c == "diseased":
        if dataset_id == "wheat_mendeley_nitrogen_leaf_rust":
            return "fungal_disease", "Folder 'diseased' in WheatLeafRust sub-dataset (leaf rust)"
        return "mixed_or_uncertain", "Generic label; needs manual review"

    return "mixed_or_uncertain", "Unmapped label; needs manual review"

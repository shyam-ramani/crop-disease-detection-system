"""Dataset discovery utilities for ml/datasets/raw/."""

import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".gif", ".webp", ".tif", ".tiff"}
ARCHIVE_EXTENSIONS = {".zip", ".rar", ".7z", ".tar", ".gz"}


@dataclass
class DatasetSpec:
    dataset_id: str
    crop: str
    root_path: str
    scan_roots: List[str]
    archive_paths: List[str] = field(default_factory=list)
    notes: str = ""


def _dir_size(path: str) -> int:
    total = 0
    if not os.path.exists(path):
        return 0
    for dp, _, fn in os.walk(path):
        for f in fn:
            try:
                total += os.path.getsize(os.path.join(dp, f))
            except OSError:
                pass
    return total


def _find_archives(path: str) -> List[str]:
    archives = []
    if not os.path.exists(path):
        return archives
    for dp, _, fn in os.walk(path):
        for f in fn:
            if os.path.splitext(f)[1].lower() in ARCHIVE_EXTENSIONS:
                archives.append(os.path.join(dp, f))
    return sorted(archives)


def discover_datasets(raw_root: str) -> List[DatasetSpec]:
    """Discover all downloaded datasets under ml/datasets/raw/ without modifying anything."""
    raw_root = os.path.abspath(raw_root)
    specs: List[DatasetSpec] = []

    # 1. Chilli Kaggle
    ck_root = os.path.join(raw_root, "chilli", "kaggle")
    if os.path.isdir(ck_root):
        specs.append(DatasetSpec(
            dataset_id="chilli_kaggle",
            crop="chilli",
            root_path=ck_root,
            scan_roots=[ck_root],
            notes="KaggleHub download (ravindubandara3002/chilli-plant-diseases-dataset)",
        ))

    # 2. Chilli Mendeley
    cm_root = os.path.join(raw_root, "chilli", "mendeley")
    if os.path.isdir(cm_root):
        scan_roots = [
            os.path.join(cm_root, sub)
            for sub in ("cropped", "cropped_resized", "resized_raw_images")
            if os.path.isdir(os.path.join(cm_root, sub))
        ]
        specs.append(DatasetSpec(
            dataset_id="chilli_mendeley",
            crop="chilli",
            root_path=cm_root,
            scan_roots=scan_roots,
            archive_paths=_find_archives(os.path.join(cm_root, "archives")),
            notes="Mendeley tf9dtfz9m6/2 (cropped, cropped_resized, resized_raw_images)",
        ))

    # 3. Chilli pre-existing loose folders directly under chilli/
    chilli_dir = os.path.join(raw_root, "chilli")
    loose_roots = [
        os.path.join(chilli_dir, sub)
        for sub in ("cropped", "cropped_resized", "resized_raw images")
        if os.path.isdir(os.path.join(chilli_dir, sub))
    ]
    if loose_roots:
        specs.append(DatasetSpec(
            dataset_id="chilli_preexisting_loose",
            crop="chilli",
            root_path=chilli_dir,
            scan_roots=loose_roots,
            notes="Pre-existing extracted Mendeley folders directly under ml/datasets/raw/chilli/",
        ))

    # 4. Groundnut Mendeley 10,361
    g1_root = os.path.join(raw_root, "groundnut", "mendeley_10361")
    if os.path.isdir(g1_root):
        g1_ext = os.path.join(g1_root, "extracted")
        specs.append(DatasetSpec(
            dataset_id="groundnut_mendeley_10361",
            crop="groundnut",
            root_path=g1_root,
            scan_roots=[g1_ext] if os.path.isdir(g1_ext) else [],
            archive_paths=_find_archives(g1_root),
            notes="Mendeley 22p2vcbxfk/3 (includes Raw_Data and Groundnut_Leaf_dataset)",
        ))

    # 5. Groundnut Mendeley 1,720
    g2_root = os.path.join(raw_root, "groundnut", "mendeley_1720")
    if os.path.isdir(g2_root):
        g2_ext = os.path.join(g2_root, "extracted")
        specs.append(DatasetSpec(
            dataset_id="groundnut_mendeley_1720",
            crop="groundnut",
            root_path=g2_root,
            scan_roots=[g2_ext] if os.path.isdir(g2_ext) else [],
            archive_paths=_find_archives(os.path.join(g2_root, "archives")),
            notes="Mendeley x6x5jkk873/1 (field dataset from West Bengal, India)",
        ))

    # 6. Wheat Leaf Dataset
    w1_root = os.path.join(raw_root, "wheat", "mendeley_wheat_leaf")
    if os.path.isdir(w1_root):
        w1_ext = os.path.join(w1_root, "extracted")
        specs.append(DatasetSpec(
            dataset_id="wheat_mendeley_leaf",
            crop="wheat",
            root_path=w1_root,
            scan_roots=[w1_ext] if os.path.isdir(w1_ext) else [],
            archive_paths=_find_archives(os.path.join(w1_root, "archives")),
            notes="Mendeley wgd66f8n6h/1 (Holeta wheat farm, Ethiopia)",
        ))

    # 7. Wheat Nitrogen Deficiency and Leaf Rust
    w2_root = os.path.join(raw_root, "wheat", "mendeley_nitrogen_leaf_rust")
    if os.path.isdir(w2_root):
        w2_ext = os.path.join(w2_root, "extracted")
        specs.append(DatasetSpec(
            dataset_id="wheat_mendeley_nitrogen_leaf_rust",
            crop="wheat",
            root_path=w2_root,
            scan_roots=[w2_ext] if os.path.isdir(w2_ext) else [],
            archive_paths=_find_archives(os.path.join(w2_root, "archives")),
            notes="Mendeley th422bg4yd/1 (IARI India; WheatLeafRust and Ndeficient)",
        ))

    # 8. Tomato Mendeley Real-World (YOLO detection)
    t1_root = os.path.join(raw_root, "tomato", "mendeley_tomato_real_world")
    if os.path.isdir(t1_root):
        t1_ext = os.path.join(t1_root, "extracted")
        specs.append(DatasetSpec(
            dataset_id="tomato_mendeley_real_world",
            crop="tomato",
            root_path=t1_root,
            scan_roots=[t1_ext] if os.path.isdir(t1_ext) else [],
            archive_paths=_find_archives(os.path.join(t1_root, "archives")),
            notes="Mendeley rnbsw72zb5/1 (real-world field YOLO detection: train=870, val=160)",
        ))

    # 9. Tomato Mendeley Khan
    t2_root = os.path.join(raw_root, "tomato", "mendeley_tomato_khan")
    if os.path.isdir(t2_root):
        t2_ext = os.path.join(t2_root, "extracted")
        specs.append(DatasetSpec(
            dataset_id="tomato_mendeley_khan",
            crop="tomato",
            root_path=t2_root,
            scan_roots=[t2_ext] if os.path.isdir(t2_ext) else [],
            archive_paths=_find_archives(os.path.join(t2_root, "archives")),
            notes="Mendeley rv3kxfv47y/1 (field dataset, 5 classes)",
        ))

    # 10. Cotton Mendeley SAR-CLD-2024
    c1_root = os.path.join(raw_root, "cotton", "mendeley_sar_cld_2024")
    if os.path.isdir(c1_root):
        c1_ext = os.path.join(c1_root, "extracted")
        specs.append(DatasetSpec(
            dataset_id="cotton_mendeley_sar_cld_2024",
            crop="cotton",
            root_path=c1_root,
            scan_roots=[c1_ext] if os.path.isdir(c1_ext) else [],
            archive_paths=_find_archives(os.path.join(c1_root, "archives")),
            notes="Mendeley b3jy2p6k8w/2 (2,137 Original + 7,000 Augmented)",
        ))

    # 11. Cotton Mendeley Ripon
    c2_root = os.path.join(raw_root, "cotton", "mendeley_cotton_ripon")
    if os.path.isdir(c2_root):
        c2_ext = os.path.join(c2_root, "extracted")
        specs.append(DatasetSpec(
            dataset_id="cotton_mendeley_ripon",
            crop="cotton",
            root_path=c2_root,
            scan_roots=[c2_ext] if os.path.isdir(c2_ext) else [],
            archive_paths=_find_archives(os.path.join(c2_root, "archives")),
            notes="Mendeley t9hgvk2h9p/1 (1,373 Original + 4,963 Augmented)",
        ))

    # 12. PlantDoc
    pd_root = os.path.join(raw_root, "plantdoc")
    if os.path.isdir(pd_root):
        pd_scans = [
            os.path.join(pd_root, sub)
            for sub in ("train", "test")
            if os.path.isdir(os.path.join(pd_root, sub))
        ]
        specs.append(DatasetSpec(
            dataset_id="plantdoc",
            crop="multi_crop",
            root_path=pd_root,
            scan_roots=pd_scans,
            notes="GitHub pratikkayal/PlantDoc-Dataset (train and test splits)",
        ))

    return specs


def infer_split_and_class(dataset_id: str, rel_dir: str) -> tuple[str, str, str]:
    """Return (sub_dataset, split, class_name) from relative directory path."""
    parts = [p for p in rel_dir.replace("\\", "/").split("/") if p and p != "."]
    split = "unspecified"
    sub_dataset = dataset_id

    for p in parts:
        pl = p.lower()
        if pl in ("train", "test", "val", "valid", "validation"):
            split = "val" if pl in ("val", "valid", "validation") else pl

    if dataset_id in ("chilli_mendeley", "chilli_preexisting_loose"):
        if parts:
            sub_dataset = parts[0]
        if len(parts) >= 2 and parts[0] == "cropped_resized":
            sub_dataset = f"{parts[0]}/{parts[1]}"
    elif dataset_id == "groundnut_mendeley_10361":
        if "Raw_Data" in parts:
            sub_dataset = "Raw_Data"
        elif "Groundnut_Leaf_dataset" in parts:
            sub_dataset = "Groundnut_Leaf_dataset"
    elif dataset_id == "wheat_mendeley_nitrogen_leaf_rust":
        if "WheatLeafRust" in parts:
            sub_dataset = "WheatLeafRust"
        elif "Ndeficient" in parts:
            sub_dataset = "Ndeficient"
    elif dataset_id == "tomato_mendeley_real_world":
        sub_dataset = "Tomato_Leaves_YOLO"
        class_name = f"yolo_{split}_unsplit_classes"
        return sub_dataset, split, class_name
    elif dataset_id == "cotton_mendeley_sar_cld_2024":
        if "Original_Dataset" in parts:
            sub_dataset = "Original_Dataset"
        elif "Augmented_Dataset" in parts:
            sub_dataset = "Augmented_Dataset"
    elif dataset_id == "cotton_mendeley_ripon":
        if "Cotton_Original_Dataset" in parts:
            sub_dataset = "Cotton_Original_Dataset"
        elif "Cotton_Augmented_Dataset" in parts:
            sub_dataset = "Cotton_Augmented_Dataset"

    class_name = parts[-1] if parts else "unknown"
    return sub_dataset, split, class_name

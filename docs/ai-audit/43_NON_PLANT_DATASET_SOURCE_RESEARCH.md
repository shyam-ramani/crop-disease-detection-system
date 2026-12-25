# E5-B2 Non-Plant Dataset Source Research

**Date:** 2026-12-21  
**Target Class:** `non_plant` (4 subcategories: `soil_ground`, `hands_tools`, `environment`, `other_objects`)  
**Scope:** Research & License Audit Only — No datasets downloaded or modified.

---

## 1. Approved & Conditionally Approved Sources (Verified Licenses)

| Source / Dataset | Official URL / DOI | Verified License | Commercial Use | Redistribution | Relevant Categories & Volume | Quality, Resolution & Notes | Suitability |
| :--- | :--- | :--- | :---: | :---: | :--- | :--- | :--- |
| **SoilClass** (Mendeley Data) | [doi:10.17632/6mx34nshm4.1](https://dx.doi.org/10.17632/6mx34nshm4.1) | **CC BY 4.0** | Yes | Yes (with attribution) | `soil_ground`: **552** RGB mobile-captured soil images (5 soil types) | Smartphone RGB, natural soil texture; pre-split in source (must re-group by `dup_group_id`) | **APPROVED** |
| **Soil Moisture Dataset** (Mendeley Data) | [doi:10.17632/skcc44yvvg.2](https://dx.doi.org/10.17632/skcc44yvvg.2) | **CC BY 4.0** | Yes | Yes (with attribution) | `soil_ground`: **1,177** raw outdoor soil images (Wet, Moderate, Dry) | Natural outdoor lighting; watch for **same-session time-interval near-duplicates** | **APPROVED** (with session/dHash grouping) |
| **Wikimedia Commons** (MediaWiki Action API) | [commons.wikimedia.org/w/api.php](https://commons.wikimedia.org/w/api.php) | **CC0** / **CC BY 4.0** *(filtered via `extmetadata`)* | Yes | Yes (with attribution for CC BY 4.0) | `hands_tools`, `soil_ground`, `environment`, `other_objects` (`Category:Agricultural_machines`, `Agricultural_tools`, `Soil`, etc.) | High-res real photographs; per-file license & author metadata MUST be logged in manifest | **APPROVED** |
| **Open Images V7** (Google Research) | [storage.googleapis.com/openimages/web/index.html](https://storage.googleapis.com/openimages/web/index.html) | Annotations: **CC BY 4.0**; Images: per-image Flickr CC licenses | Conditional (must filter per-image license) | Conditional (link/attribute per image) | `hands_tools` (`Human hand`, `Tool`), `environment` (`Building`, `Sky`), `soil_ground`, `other_objects` (`Insect`, `Flower`, `Fruit`) | ~9M total images, high-res real photos; **must inspect per-image `Author` / `License` column** and exclude NC/ND Flickr images | **CONDITIONAL** (strict per-image license filter required) |
| **EgoHands** (IU Computer Vision Lab) | Mirror/papers (`ICCV 2015`) | Hosted as **CC BY 4.0** on mirrors | Verify original IU terms | Verify original IU terms | `hands_tools`: egocentric human hands | Video-frame sequences (**high near-duplicate risk** across consecutive frames) | **CONDITIONAL** (verify IU license & heavily subsample) |

---

## 2. Rejected & Uncertain Sources (Do NOT Use for Training)

| Candidate Source | Stated / Actual License | Reason for Rejection |
| :--- | :--- | :--- |
| **MIT Indoor Scenes (`indoorCVPR_09`)** | Official MIT terms: *"for research purposes only"* | Non-commercial / research-only restriction despite permissive tags on third-party Kaggle/GitHub mirrors. |
| **11k Hands** (York University) | Academic fair use / research & educational only | Non-commercial restriction; not cleared for production deployment. |
| **Oxford 102 Flowers** | Academic & non-commercial research use | Underlying VGG image data is non-commercial; framework wrappers (TFDS/Torchvision) do not grant commercial image rights. |
| **IP102 Insect Pest Dataset** | Academic/research terms on CVPR 2019 release | Original release is research-only despite some CC BY 4.0 third-party mirrors. |
| **Fruits 360** | **CC BY-SA 4.0** | ShareAlike copyleft requirement + artificial white-background studio fruit cutouts that do not match real farm uploads. |

---

## 3. Ambiguous Semantics: Plant Parts vs. Target Leaf Gate

- The Layer 2 gate is a **Cotton/Groundnut Leaf Gate**, not a generic "botanical vs. non-botanical" classifier.
- **What belongs in `non_plant/other_objects/`:** Insects/pests alone, tree bark, dry twigs, harvested pods/seeds/fruits (non-leaf), flowers without target leaves, farm sacks, paper, and tools.
- **What belongs in `other_crop_leaf/` (NOT `non_plant`):** Leaves of Chilli, Wheat, Tomato, Apple, Corn, Potato, etc.
- **Ambiguous boundary:** Images showing a **tiny leaf edge on soil**, **mixed canopy**, or **Cotton boll / flower without clear leaf symptoms** must NOT be labeled `non_plant` cleanly; instead, keep `non_plant` pure and evaluate borderline partial-leaf / mixed-scene uploads separately as **abstention (`uncertain`) stress tests**.

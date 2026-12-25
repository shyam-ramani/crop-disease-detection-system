"""Reproducible, license-verified non_plant dataset acquisition, deduplication & splitting.

Approved sources only:
  1. Mendeley SoilClass (DOI: 10.17632/6mx34nshm4.1, CC BY 4.0)
  2. Wikimedia Commons API (per-file verified CC0 / CC BY 4.0 only)

All outputs are isolated under ml/experiments/e5b2/data/.
"""

import csv
import hashlib
import json
import os
import random
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Dict, List, Optional, Set, Tuple

from PIL import Image, ImageOps

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ml.datasets.audit.image_analyzer import compute_blur_score, compute_dhash
from ml.experiments.e1.transforms import load_rgb_exif

SEED = 42
USER_AGENT = "SmartCropHealthResearch/1.0 (https://github.com/smart-crop-health; academic-dataset-audit)"
E5B2_DATA_DIR = os.path.join(_REPO_ROOT, "ml", "experiments", "e5b2", "data")
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

SUBCATEGORIES = ("soil_ground", "hands_tools", "environment", "other_objects")

WIKIMEDIA_CATEGORIES = {
    "soil_ground": [
        "Category:Soil",
        "Category:Agricultural_soil",
        "Category:Sand",
        "Category:Stones",
    ],
    "hands_tools": [
        "Category:Agricultural_tools",
        "Category:Agricultural_machines",
        "Category:Tractors",
        "Category:Hand_tools",
        "Category:Human_hands",
        "Category:Shovels",
    ],
    "environment": [
        "Category:Agricultural_buildings",
        "Category:Barns",
        "Category:Farmhouses",
        "Category:Sky",
        "Category:Rural_roads",
        "Category:Clouds",
        "Category:Sheds",
    ],
    "other_objects": [
        "Category:Insects",
        "Category:Bark",
        "Category:Seeds",
        "Category:Wild_flowers",
        "Category:Beetles",
        "Category:Butterflies",
    ],
}

SOILCLASS_API_URL = "https://data.mendeley.com/public-api/datasets/6mx34nshm4"
SOILCLASS_SOURCE_URL = "https://data.mendeley.com/datasets/6mx34nshm4/1"
SOILCLASS_DOI = "10.17632/6mx34nshm4.1"


def strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text or "").strip()


def is_approved_license(license_short: str, usage_terms: str = "") -> Tuple[bool, str]:
    """Strictly allow only CC0 or CC BY 4.0; reject SA, NC, ND, GFDL, or unclear."""
    combined = f"{license_short} {usage_terms}".lower().strip()
    if not combined:
        return False, "missing_license"
    if any(bad in combined for bad in ("nc", "non-commercial", "noncommercial", "nd", "noderiv", "sa", "sharealike", "gfdl", "fair use")):
        return False, "restrictive_license"
    if re.search(r"\bcc0\b", combined) or "creative commons zero" in combined:
        return True, "CC0"
    if "cc-by-4.0" in combined or "cc by 4.0" in combined or "attribution 4.0" in combined:
        return True, "CC BY 4.0"
    return False, "unverified_or_other_license"


def validate_metadata_record(rec: dict) -> Tuple[bool, str]:
    ok_lic, norm_lic = is_approved_license(rec.get("license", ""), rec.get("usage_terms", ""))
    if not ok_lic:
        return False, norm_lic
    if not rec.get("source_url") or not rec.get("author"):
        return False, "missing_attribution"
    return True, norm_lic


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _http_get_json(url: str, params: Optional[dict] = None, retries: int = 3) -> dict:
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(1.5 * (attempt + 1))
    return {}


def _download_file(url: str, dest_path: str, retries: int = 3) -> bool:
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=120) as resp, open(dest_path, "wb") as out:
                shutil.copyfileobj(resp, out, length=1024 * 1024)
            return True
        except Exception:
            if os.path.exists(dest_path):
                os.remove(dest_path)
            if attempt == retries - 1:
                return False
            time.sleep(2.0 * (attempt + 1))
    return False


def acquire_soilclass(raw_dir: str, max_images: int = 200) -> List[dict]:
    """Download & verify Mendeley SoilClass (CC BY 4.0) into raw_downloads."""
    meta = _http_get_json(SOILCLASS_API_URL)
    lic_name = meta.get("data_licence", {}).get("short_name", "")
    ok_lic, norm_lic = is_approved_license(lic_name)
    if not ok_lic:
        raise RuntimeError(f"SoilClass license check failed: {lic_name}")

    dl_url = "https://data.mendeley.com/public-api/zip/6mx34nshm4/download/1"
    sc_dir = os.path.join(raw_dir, "mendeley_soilclass")
    zip_path = os.path.join(sc_dir, "soilclass_bundle.zip")
    ext_dir = os.path.join(sc_dir, "extracted")

    if not (os.path.exists(zip_path) and zipfile.is_zipfile(zip_path) and os.path.getsize(zip_path) > 1_000_000_000):
        if not _download_file(dl_url, zip_path):
            raise RuntimeError("Failed to download Mendeley SoilClass zip.")
        if not zipfile.is_zipfile(zip_path):
            raise RuntimeError("SoilClass download is not a valid zip archive.")

    if not os.path.isdir(ext_dir) or not os.listdir(ext_dir):
        os.makedirs(ext_dir, exist_ok=True)
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(ext_dir)
        for dp, _, fns in os.walk(ext_dir):
            for fn in fns:
                if fn.lower().endswith(".zip"):
                    inner = os.path.join(dp, fn)
                    if zipfile.is_zipfile(inner):
                        with zipfile.ZipFile(inner, "r") as zf_in:
                            zf_in.extractall(dp)

    candidates = []
    for dp, _, fns in os.walk(ext_dir):
        for fn in sorted(fns):
            if os.path.splitext(fn)[1].lower() in IMAGE_EXTS:
                candidates.append(os.path.join(dp, fn))

    rng = random.Random(SEED)
    rng.shuffle(candidates)
    ts = datetime.now(timezone.utc).isoformat()
    records = []
    for p in candidates[:max_images]:
        records.append({
            "subcategory": "soil_ground",
            "source_name": "mendeley_soilclass",
            "source_url": SOILCLASS_SOURCE_URL,
            "download_url": dl_url,
            "original_filename": os.path.basename(p),
            "author": "Mendeley SoilClass Authors",
            "license": norm_lic,
            "attribution": f"SoilClass ({SOILCLASS_DOI}), {norm_lic}",
            "author_group": "mendeley_soilclass_collection",
            "download_timestamp": ts,
            "raw_path": p,
        })
    return records


def acquire_wikimedia_category(
    subcategory: str,
    categories: List[str],
    raw_dir: str,
    target_count: int = 200,
) -> Tuple[List[dict], List[dict]]:
    """Query Wikimedia Commons API and download only verified CC0 / CC BY 4.0 JPEGs/PNGs."""
    wm_url = "https://commons.wikimedia.org/w/api.php"
    out_dir = os.path.join(raw_dir, "wikimedia", subcategory)
    os.makedirs(out_dir, exist_ok=True)

    accepted_records: List[dict] = []
    rejected_records: List[dict] = []
    seen_titles: Set[str] = set()

    for cat in categories:
        if len(accepted_records) >= target_count:
            break
        cm_data = _http_get_json(
            wm_url,
            {
                "action": "query",
                "format": "json",
                "list": "categorymembers",
                "cmtitle": cat,
                "cmtype": "file",
                "cmlimit": "250",
            },
        )
        titles = [m["title"] for m in cm_data.get("query", {}).get("categorymembers", []) if m["title"] not in seen_titles]
        for t in titles:
            seen_titles.add(t)

        for i in range(0, len(titles), 40):
            if len(accepted_records) >= target_count:
                break
            batch = titles[i : i + 40]
            ii_data = _http_get_json(
                wm_url,
                {
                    "action": "query",
                    "format": "json",
                    "titles": "|".join(batch),
                    "prop": "imageinfo",
                    "iiprop": "url|size|mime|extmetadata",
                    "iiurlwidth": "1024",
                },
            )
            pages = ii_data.get("query", {}).get("pages", {})
            for _, pinfo in pages.items():
                if len(accepted_records) >= target_count:
                    break
                if "imageinfo" not in pinfo:
                    continue
                info = pinfo["imageinfo"][0]
                mime = (info.get("mime") or "").lower()
                if mime not in ("image/jpeg", "image/png", "image/webp"):
                    continue
                extmeta = info.get("extmetadata", {})
                lic_short = strip_html(extmeta.get("LicenseShortName", {}).get("value", ""))
                usage_terms = strip_html(extmeta.get("UsageTerms", {}).get("value", ""))
                author = strip_html(extmeta.get("Artist", {}).get("value", "")) or strip_html(extmeta.get("Credit", {}).get("value", ""))
                orig_url = info.get("descriptionurl") or info.get("url", "")
                dl_url = info.get("thumburl") or info.get("url", "")

                ok_meta, reason = validate_metadata_record({
                    "license": lic_short,
                    "usage_terms": usage_terms,
                    "source_url": orig_url,
                    "author": author,
                })
                if not ok_meta:
                    rejected_records.append({
                        "subcategory": subcategory,
                        "source_name": "wikimedia_commons",
                        "original_filename": pinfo.get("title", ""),
                        "source_url": orig_url,
                        "license": lic_short,
                        "reason": reason,
                    })
                    continue

                safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", pinfo["title"].replace("File:", ""))[:100]
                if not os.path.splitext(safe_name)[1]:
                    safe_name += ".jpg"
                dest = os.path.join(out_dir, safe_name)
                if not os.path.exists(dest):
                    if not _download_file(dl_url, dest):
                        rejected_records.append({
                            "subcategory": subcategory,
                            "source_name": "wikimedia_commons",
                            "original_filename": pinfo.get("title", ""),
                            "source_url": orig_url,
                            "license": reason,
                            "reason": "download_failed",
                        })
                        continue
                    time.sleep(0.1)

                accepted_records.append({
                    "subcategory": subcategory,
                    "source_name": "wikimedia_commons",
                    "source_url": orig_url,
                    "download_url": dl_url,
                    "original_filename": pinfo.get("title", ""),
                    "author": author[:120],
                    "license": reason,
                    "attribution": f"{author[:80]} via Wikimedia Commons ({reason})",
                    "author_group": f"wm_{hashlib.md5(author.lower().encode('utf-8')).hexdigest()[:10]}",
                    "download_timestamp": datetime.now(timezone.utc).isoformat(),
                    "raw_path": dest,
                })
    return accepted_records, rejected_records


def load_existing_project_hashes() -> Tuple[Set[str], List[int]]:
    """Load SHA-256 and dHash from E1 Cotton/Groundnut and E5 unsupported_crop to prevent overlap."""
    shas: Set[str] = set()
    dhs: List[int] = []
    for p in (
        os.path.join(_REPO_ROOT, "ml", "experiments", "e1", "data", "cotton", "metadata.csv"),
        os.path.join(_REPO_ROOT, "ml", "experiments", "e1", "data", "groundnut", "metadata.csv"),
        os.path.join(_REPO_ROOT, "ml", "experiments", "e5", "data", "unsupported_crop_manifest.csv"),
    ):
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    if r.get("sha256"):
                        shas.add(r["sha256"])
                    if r.get("dhash_hex"):
                        dhs.append(int(r["dhash_hex"], 16))
    return shas, dhs


def validate_and_deduplicate(
    candidates: List[dict],
    existing_shas: Set[str],
    existing_dhashes: List[int],
    quarantine_dir: str,
    rejected_dir: str,
    verified_dir: str,
) -> Tuple[List[dict], List[dict], List[dict]]:
    """Verify readability, dimensions, aspect ratio, blur flag, and SHA-256 + dHash <= 5."""
    verified: List[dict] = []
    rejected: List[dict] = []
    duplicates: List[dict] = []

    seen_shas: Dict[str, str] = {}
    seen_dhashes: List[Tuple[int, str]] = []
    group_counter = 0

    for idx, rec in enumerate(candidates):
        raw_path = rec["raw_path"]
        try:
            sha = sha256_file(raw_path)
            with Image.open(raw_path) as im:
                im.verify()
            rgb = load_rgb_exif(raw_path)
            w, h = rgb.size
            if min(w, h) < 64 or max(w, h) / max(1, min(w, h)) > 4.0:
                raise ValueError(f"invalid_dimensions_{w}x{h}")
            dh = compute_dhash(rgb)
            blur = compute_blur_score(rgb)
        except Exception as e:
            os.makedirs(rejected_dir, exist_ok=True)
            rej_dest = os.path.join(rejected_dir, os.path.basename(raw_path))
            if os.path.exists(raw_path) and not os.path.exists(rej_dest):
                shutil.copy2(raw_path, rej_dest)
            rejected.append({**rec, "reason": str(e)})
            continue

        # Exact or cross-dataset duplicate check
        if sha in existing_shas or sha in seen_shas:
            os.makedirs(quarantine_dir, exist_ok=True)
            q_dest = os.path.join(quarantine_dir, f"dup_exact_{idx:04d}_{os.path.basename(raw_path)}")
            shutil.copy2(raw_path, q_dest)
            duplicates.append({
                **rec,
                "sha256": sha,
                "dhash_hex": f"{dh:016x}",
                "dup_type": "exact_sha256",
                "matched_group": seen_shas.get(sha, "existing_project"),
            })
            continue

        # Perceptual dHash <= 5 check
        matched_grp = None
        for ref_dh, ref_grp in seen_dhashes:
            if (dh ^ ref_dh).bit_count() <= 5:
                matched_grp = ref_grp
                break
        if matched_grp is None:
            for ext_dh in existing_dhashes:
                if (dh ^ ext_dh).bit_count() <= 5:
                    matched_grp = "existing_project"
                    break

        if matched_grp is not None:
            os.makedirs(quarantine_dir, exist_ok=True)
            q_dest = os.path.join(quarantine_dir, f"dup_near_{idx:04d}_{os.path.basename(raw_path)}")
            shutil.copy2(raw_path, q_dest)
            duplicates.append({
                **rec,
                "sha256": sha,
                "dhash_hex": f"{dh:016x}",
                "dup_type": "near_dhash_le5",
                "matched_group": matched_grp,
            })
            continue

        group_counter += 1
        grp_id = f"np_grp_{group_counter:05d}"
        seen_shas[sha] = grp_id
        seen_dhashes.append((dh, grp_id))

        sub_dir = os.path.join(verified_dir, "non_plant", rec["subcategory"])
        os.makedirs(sub_dir, exist_ok=True)
        ver_name = f"{rec['subcategory']}_{group_counter:04d}_{sha[:8]}.jpg"
        ver_path = os.path.join(sub_dir, ver_name)
        rgb.save(ver_path, format="JPEG", quality=95)

        verified.append({
            **rec,
            "image_id": f"np_{group_counter:05d}",
            "sha256": sha,
            "dhash_hex": f"{dh:016x}",
            "dup_group_id": grp_id,
            "width": w,
            "height": h,
            "blur_score_raw": round(blur, 2),
            "quality_stress_flag": "blurry_candidate" if blur < 35.0 else "clean",
            "verified_path": os.path.relpath(ver_path, _REPO_ROOT),
        })

    return verified, rejected, duplicates


def assign_source_author_splits(
    verified: List[dict],
    train_ratio: float = 0.50,
    val_ratio: float = 0.25,
    seed: int = SEED,
) -> List[dict]:
    """Assign train/val/test keeping global source/author groups strictly isolated per split."""
    rng = random.Random(seed)
    by_author: Dict[str, List[dict]] = defaultdict(list)
    for r in verified:
        by_author[r["author_group"]].append(r)

    groups = list(by_author.items())
    rng.shuffle(groups)
    total_n = len(verified)
    target_tr = int(round(total_n * train_ratio))
    target_va = int(round(total_n * val_ratio))
    target_te = total_n - target_tr - target_va

    counts = {"train": 0, "val": 0, "test": 0}
    targets = {"train": target_tr, "val": target_va, "test": target_te}
    assigned = []

    # Largest groups first (keeping each author_group intact in a single split)
    groups.sort(key=lambda kv: (-len(kv[1]), kv[0]))
    for _, items in groups:
        # Pick split with largest remaining deficit relative to target
        best_sp = max(("train", "val", "test"), key=lambda sp: targets[sp] - counts[sp])
        counts[best_sp] += len(items)
        for it in items:
            assigned.append({**it, "split": best_sp})
    return assigned


def run_pipeline() -> dict:
    raw_dir = os.path.join(E5B2_DATA_DIR, "raw_downloads")
    verified_dir = os.path.join(E5B2_DATA_DIR, "verified")
    rejected_dir = os.path.join(E5B2_DATA_DIR, "rejected")
    quarantine_dir = os.path.join(E5B2_DATA_DIR, "duplicate_quarantine")
    splits_dir = os.path.join(E5B2_DATA_DIR, "splits")
    stress_dir = os.path.join(E5B2_DATA_DIR, "stress_test")
    os.makedirs(stress_dir, exist_ok=True)

    for clean_dir in (verified_dir, splits_dir):
        if os.path.isdir(clean_dir):
            shutil.rmtree(clean_dir)

    all_candidates: List[dict] = []
    all_rejected_meta: List[dict] = []

    print("Acquiring Mendeley SoilClass (CC BY 4.0)...", flush=True)
    all_candidates.extend(acquire_soilclass(raw_dir, max_images=180))

    for sub, cats in WIKIMEDIA_CATEGORIES.items():
        tgt = 150 if sub == "soil_ground" else 210
        print(f"Acquiring Wikimedia Commons ({sub}, target={tgt})...", flush=True)
        acc, rej = acquire_wikimedia_category(sub, cats, raw_dir, target_count=tgt)
        all_candidates.extend(acc)
        all_rejected_meta.extend(rej)

    existing_shas, existing_dhashes = load_existing_project_hashes()
    verified, rej_img, dups = validate_and_deduplicate(
        all_candidates, existing_shas, existing_dhashes, quarantine_dir, rejected_dir, verified_dir
    )
    all_rejected = all_rejected_meta + rej_img

    manifest = assign_source_author_splits(verified, train_ratio=0.50, val_ratio=0.25, seed=SEED)

    # Materialize split directories
    for r in manifest:
        dst = os.path.join(splits_dir, r["split"], "non_plant", r["subcategory"], os.path.basename(r["verified_path"]))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(_REPO_ROOT, r["verified_path"]), dst)
        r["split_path"] = os.path.relpath(dst, _REPO_ROOT)

    # Write CSVs & summary JSON
    manifest_fields = [
        "image_id", "subcategory", "split", "source_name", "license", "author", "author_group",
        "source_url", "download_url", "original_filename", "attribution", "download_timestamp",
        "sha256", "dhash_hex", "dup_group_id", "width", "height", "blur_score_raw",
        "quality_stress_flag", "verified_path", "split_path",
    ]
    with open(os.path.join(E5B2_DATA_DIR, "non_plant_manifest.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=manifest_fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(manifest)

    with open(os.path.join(E5B2_DATA_DIR, "non_plant_rejected.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["subcategory", "source_name", "original_filename", "source_url", "license", "reason"], extrasaction="ignore")
        w.writeheader()
        w.writerows(all_rejected)

    with open(os.path.join(E5B2_DATA_DIR, "non_plant_duplicates.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["subcategory", "source_name", "original_filename", "sha256", "dhash_hex", "dup_type", "matched_group"], extrasaction="ignore")
        w.writeheader()
        w.writerows(dups)

    # Leakage checks
    split_authors = {sp: {r["author_group"] for r in manifest if r["split"] == sp} for sp in ("train", "val", "test")}
    author_overlap = (
        len(split_authors["train"] & split_authors["val"])
        + len(split_authors["train"] & split_authors["test"])
        + len(split_authors["val"] & split_authors["test"])
    )

    summary = {
        "total_downloaded_candidates": len(all_candidates),
        "total_rejected_license_or_meta": len(all_rejected_meta),
        "total_rejected_image_quality": len(rej_img),
        "total_quarantined_duplicates": len(dups),
        "total_usable_verified": len(manifest),
        "by_subcategory": dict(Counter(r["subcategory"] for r in manifest)),
        "by_split": dict(Counter(r["split"] for r in manifest)),
        "by_source": dict(Counter(r["source_name"] for r in manifest)),
        "by_license": dict(Counter(r["license"] for r in manifest)),
        "quality_stress_counts": dict(Counter(r["quality_stress_flag"] for r in manifest)),
        "author_group_overlap_across_splits": author_overlap,
        "rejection_reasons": dict(Counter(r["reason"] for r in all_rejected)),
        "duplicate_types": dict(Counter(r["dup_type"] for r in dups)),
    }
    with open(os.path.join(E5B2_DATA_DIR, "non_plant_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print("NON_PLANT_PIPELINE_DONE:", json.dumps(summary), flush=True)
    return summary


if __name__ == "__main__":
    run_pipeline()

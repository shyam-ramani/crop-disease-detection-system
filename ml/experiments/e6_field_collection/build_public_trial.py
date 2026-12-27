"""Build the blinded practice package: 20 public photos for two experts.

    python build_public_trial.py --package-dir D:/trial/package --key-dir D:/trial_key

Only datasets whose published licence allows sharing, with no conflicting statement elsewhere, are used. The selection is random on
every run and is written only to the key folder, so nothing in this repository gives an answer away.
"""

import argparse
import csv
import html
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from expert_review import CROPS_SEEN, PREDICTIONS, blind_list  # noqa: E402
from field_dataset import SCHEMA, _INDEX, _sha256_file, read_table, refuse_git, write_table  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
PER_CROP = 10
LICENCE = "CC BY 4.0"
LICENCE_URL = "https://creativecommons.org/licenses/by/4.0/"
SOURCES = {  # licence pages read on 2026-12-26
    "mendeley_sar_cld_2024": ("SAR-CLD-2024: A Comprehensive Dataset for Cotton Leaf Disease Detection, version 2, Mendeley Data",
                              "https://doi.org/10.17632/b3jy2p6k8w.2"),
    "groundnut_mendeley_10361": ("Dataset of groundnut plant leaf images for classification and detection, version 3, Mendeley Data",
                                 "https://doi.org/10.17632/22p2vcbxfk.3"),
}
QUESTIONS = [
    "Which visible signs make you suspect bud necrosis?",
    "Which other groundnut problems can look the same in a photo?",
    "Can a photo ever be enough to confirm bud necrosis? Please explain.",
    "Which laboratory confirmation would you accept, and from which kind of laboratory?",
    "Which part of the plant is needed, and at what stage? How soon must it reach the laboratory?",
    "How should a sample be packed, labelled and handed over? What would make you reject it?",
    "Should a second sample be kept or tested? How should a negative result be read?",
    "Is this disease important in the districts you know? Which ones, and when does it appear?",
]


def choose(rng) -> list:
    """Every class once, then random photos, so the number of photos per class is not known in advance."""
    picked = []
    for crop in ("cotton", "groundnut"):
        _, rows = read_table(ROOT / "ml" / "datasets" / "processed" / crop / "metadata.csv")
        rows = [r for r in rows if r["source_dataset"] in SOURCES and r["license"].startswith(LICENCE)
                and r["split"] == "test" and r["is_augmented"] == "False"]
        rng.shuffle(rows)
        seen, groups, chosen = set(), set(), []
        for need_new_class in (True, False):
            for r in rows:
                if len(chosen) < PER_CROP and r["dup_group_id"] not in groups and not (need_new_class and r["unified_class"] in seen):
                    seen.add(r["unified_class"])
                    groups.add(r["dup_group_id"])
                    chosen.append(r)
        picked += chosen
    return picked


def _labels() -> dict:
    names = {}
    for crop, ids in _INDEX["entries"].items():
        for i in ids:
            entry = json.loads((ROOT / "ml" / "knowledge_base" / crop / f"{i.lower()}.json").read_text(encoding="utf-8"))
            names.setdefault(crop, []).append((i, entry["display_name"]))
    return names


def start_page(cases: list) -> str:
    e = html.escape
    labels = "".join(f"<h3>{crop.title()}</h3><table>" + "".join(
        f"<tr><td><code>{i}</code></td><td>{e(name)}{' <b>(laboratory needed to confirm)</b>' if i in SCHEMA['lab_required'] else ''}</td></tr>"
        for i, name in ids) + "</table>" for crop, ids in _labels().items())
    photos = "".join(f'<figure><img src="photos/{e(f)}" alt="Leaf photo {e(c)}"><figcaption>{e(c)}</figcaption></figure>' for c, f in cases)
    credits = "".join(f'<li>{e(title)}. <a href="{url}">{url}</a>. Licence: <a href="{LICENCE_URL}">{LICENCE}</a>.</li>' for title, url in SOURCES.values())
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Blinded photo review: start here</title><style>
body{{font:17px/1.5 system-ui,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem;color:#1b1b1b;background:#fff}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #bbb;padding:.35rem .6rem;text-align:left;vertical-align:top}}
figure{{margin:0 0 2rem;break-inside:avoid}}img{{max-width:100%;height:auto;display:block}}figcaption{{font-weight:600}}code{{font-size:.85em}}</style></head><body>
<h1>Blinded photo review: start here</h1>
<p>Thank you for helping. You will look at {len(cases)} leaf photos and give your own opinion. This is a <b>practice run</b> of our review process.
The photos are public. They are not from farms in Gujarat, and they do not test you.</p>
<p><b>About the project.</b> Smart Crop Health is a research project. It may become a commercial product in the future. That has not been decided or approved.
We use your answers in this trial for research only, unless you agree to more in writing.</p>
<h2>What to do</h2>
<ol><li>Look at each photo below. The files are also in the <code>photos</code> folder.</li>
<li>Open <code>review_sheet.csv</code> in Excel and fill in one row for each case.</li>
<li>Answer the questions in <code>bud_necrosis_questions.csv</code>.</li>
<li>Save both as CSV, and send them back to the person who gave you this folder.</li></ol>
<p>Please work alone. Do not search for the photos online, and do not ask what a computer model said. <b>"I cannot tell" is a useful answer.</b></p>
<h2>What to write</h2><table><tr><th>Column</th><th>Your answer</th></tr>
<tr><td><code>expert_id</code></td><td>The code we gave you, such as EXP_REV_01. Never your name</td></tr>
<tr><td><code>crop_seen</code></td><td>Which crop is this? {", ".join(f"<code>{c}</code>" for c in CROPS_SEEN)}</td></tr>
<tr><td><code>label</code></td><td>The most likely problem, as a code from the lists below; or <code>healthy</code>, <code>mixed</code>, <code>other</code>, <code>unknown_unresolved</code>, <code>unusable_photo</code></td></tr>
<tr><td><code>confidence</code></td><td><code>high</code>, <code>medium</code> or <code>low</code></td></tr>
<tr><td><code>other_possible_labels</code></td><td>Other codes it could be, separated by ; or empty</td></tr>
<tr><td><code>reasoning</code></td><td>A few words: what you saw that led you to this answer, and what makes you unsure</td></tr>
<tr><td><code>severity</code></td><td><code>none</code>, <code>mild</code>, <code>moderate</code>, <code>severe</code> or <code>unknown</code></td></tr>
<tr><td><code>lab_test_needed</code>, <code>photo_good_enough</code></td><td><code>yes</code> or <code>no</code></td></tr>
<tr><td><code>reviewed_on</code></td><td>Date as year-month-day, such as 2027-02-15</td></tr>
<tr><td><code>comments</code></td><td>Anything else. Name the problem here if you wrote <code>other</code> or <code>mixed</code></td></tr></table>
<p>The columns after <code>photos</code> for date, stage and variety are empty, because the public datasets do not give them.</p>
<h2>Some problems need a laboratory</h2>
<p>For a code marked "laboratory needed", your label means <b>suspected from the photo</b>. We never record it as confirmed without a laboratory report. This includes groundnut bud necrosis.</p>
<h2>Codes</h2>{labels}
<h2>Photos</h2>{photos}
<h2>Photo credits</h2><ul>{credits}</ul>
<p>Changes made: we picked {len(cases)} photos, gave them new names, removed camera data and saved them again as JPEG. The authors have not endorsed this project.
Please do not copy the photos elsewhere until the review is finished.</p></body></html>
"""


def build(package_dir: Path, key_dir: Path, rng=None) -> dict:
    refuse_git(key_dir)  # before anything is written
    refuse_git(package_dir)
    rng = rng or random.SystemRandom()
    rows = choose(rng)
    rng.shuffle(rows)
    cases = [{"case_id": f"TRIAL_{n:02d}", "crop": r["crop"], "image_path": r["original_image_path"]} for n, r in enumerate(rows, 1)]
    listing = key_dir.with_name(key_dir.name + "_selection.csv")
    if listing.exists():
        raise SystemExit(f"{listing} already exists. Nothing was changed.")
    listing.parent.mkdir(parents=True, exist_ok=True)
    write_table(listing, ["case_id", "crop", "image_path"], cases)
    try:
        result = blind_list(listing, ROOT, package_dir, key_dir, rng)
    finally:
        listing.unlink()
    manifest = []
    for c, r in zip(cases, rows):
        title, url = SOURCES[r["source_dataset"]]
        manifest.append({"trial_id": c["case_id"], "crop": r["crop"], "published_label": r["original_class"], "project_class": r["unified_class"],
                         "original_file": r["original_image_path"].replace("\\", "/"), "original_sha256": _sha256_file(str(ROOT / r["original_image_path"].replace("\\", "/"))),
                         "dataset_title": title, "dataset_url": url, "licence": LICENCE, "licence_url": LICENCE_URL, "licence_checked_on": "2026-12-26",
                         "changes_made": "renamed; camera data removed; saved again as JPEG"})
    write_table(key_dir / "licence_and_source_manifest.csv", manifest[0], manifest)
    # Same layout as model predictions, so `compare --predictions` can set the published labels beside the experts' labels afterwards.
    write_table(key_dir / "published_labels.csv", PREDICTIONS, [
        {"image_id": m["trial_id"], "model_version": "PUBLISHED_LABEL_NOT_A_MODEL", "predicted_class": m["project_class"]} for m in manifest])
    for reviewer in ("reviewer_1", "reviewer_2"):
        folder = package_dir / reviewer
        _, sheet = read_table(folder / "review_sheet.csv")
        (folder / "START_HERE.html").write_text(start_page([(s["case_id"], s["photos"]) for s in sheet]), encoding="utf-8")
        with open(folder / "bud_necrosis_questions.csv", "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["question_no", "question", "answer", "reason_or_source", "confidence", "expert_id", "answered_on"])
            writer.writerows([n, q, "", "", "", "", ""] for n, q in enumerate(QUESTIONS, 1))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--package-dir", type=Path, required=True)
    parser.add_argument("--key-dir", type=Path, required=True)
    a = parser.parse_args()
    print(json.dumps(build(a.package_dir, a.key_dir), indent=2))

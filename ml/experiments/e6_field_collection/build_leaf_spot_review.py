"""Build a blinded review of doubtful groundnut "early leaf spot" labels for two experts, and join their answers later.

    python build_leaf_spot_review.py build   --package-dir D:/leaf_spot/package --key-dir D:/leaf_spot_key
    python build_leaf_spot_review.py results --package-dir D:/leaf_spot/package --key-dir D:/leaf_spot_key --report-dir D:/leaf_spot_results

The doubtful photos are mixed with random others from the same dataset, so the experts cannot guess which ones we doubt. The
page names no published label, no model result and no reason for the choice; all of that goes to the key folder.
Nothing here changes a label. An expert's answer is a proposal until the project lead accepts it.
"""

import argparse
import html
import json
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from build_public_trial import LICENCE, LICENCE_URL, SOURCES, _labels  # noqa: E402
from expert_review import CROPS_SEEN, PREDICTIONS, blind_list, compare  # noqa: E402
from field_dataset import SCHEMA, _INDEX, _sha256_file, read_table, refuse_git, write_table  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
SOURCE = "groundnut_mendeley_10361"
V1_ANSWERS = Path("ml/evaluation/staging_runs/v1-20261226T124929Z-68629c2f/predictions.csv")  # not in Git
DOUBTFUL = "early_leaf_spot"
# Named in docs/ai-reliability/v2-staging-trial/02 (no clear spots seen), and one photo of a wooden post.
NAMED = {"IMG_4401.JPG": "no_clear_spots_seen", "IMG_1732.JPG": "no_clear_spots_seen", "IMG_4290.JPG": "no_clear_spots_seen",
         "IMG_3704.JPG": "no_clear_spots_seen", "IMG_4293.JPG": "shows_a_wooden_post"}
OTHERS = {DOUBTFUL: 12, "healthy": 6, "late_leaf_spot": 6}  # random photos on which V1 agrees with the publisher
LIKELY = ("likely", "possible", "unlikely", "cannot_tell")
QUESTIONS = {  # column -> (allowed answers, explanation). The same for every photo, so nothing gives a case away.
    "marks_visible": (("yes", "no", "unsure"), "Do you see spots, lesions or other damage on the main leaf?"),
    "early_leaf_spot": (LIKELY, "How well do the visible signs fit early leaf spot?"),
    "late_leaf_spot": (LIKELY, "How well do they fit late leaf spot?"),
    "other_cause": (LIKELY, "Another disease, insect damage, spray damage, lack of nutrients, or something else?"),
    "which_other_cause": (None, "If likely or possible: what?"),
    "no_problem": (LIKELY, "Could this be a healthy leaf?"),
    "call_it_uncertain": (("yes", "no"), "Should this photo be kept as uncertain instead of getting one label?"),
    "confirmation_needed": (("none", "field", "laboratory", "both"), "What would you need to be sure?"),
}
ANSWER_COLUMNS = ["case_id", *QUESTIONS, "expert_id", "answered_on", "comments"]
KEY_COLUMNS = ["review_id", "why_chosen", "published_label", "original_file", "original_sha256", "near_copy_group", "v1_split", "v2_split",
               "dataset_title", "dataset_url", "licence", "licence_url", "changes_made"]


def _name(path: str) -> str:
    return path.replace("\\", "/").rsplit("/", 1)[-1]


def choose(rng) -> list:
    """Doubtful photos first, then the random others. One photo for each group of near copies."""
    _, rows = read_table(ROOT / "ml" / "datasets" / "processed" / "groundnut" / "metadata.csv")
    rows = [r for r in rows if r["source_dataset"] == SOURCE and r["license"].startswith(LICENCE) and r["is_augmented"] == "False"]
    _, second = read_table(ROOT / "ml" / "experiments" / "e1" / "data" / "groundnut" / "metadata.csv")
    v2_split = {r["sha256"]: r["split"] for r in second}
    if not (ROOT / V1_ANSWERS).is_file():
        raise SystemExit("BLOCKED: V1's stored answers are not on this computer. Run ml/evaluation/staging_trial.py --version v1 first.")
    _, answers = read_table(ROOT / V1_ANSWERS)
    v1 = {a["photo_path"]: a for a in answers if a["photo_set"] == "labelled" and a["photo_crop"] == "groundnut"}
    chosen, groups = [], set()

    def take(r, why):
        if r["dup_group_id"] in groups:
            return False
        groups.add(r["dup_group_id"])
        chosen.append({**r, "why_chosen": why, "v2_split": v2_split.get(r["sha256"], "none"), "v1": v1.get(r["original_image_path"], {})})
        return True

    doubtful = {_name(r["original_image_path"]): r for r in rows if r["unified_class"] == DOUBTFUL}
    for name, why in NAMED.items():
        if name in doubtful:
            take(doubtful[name], why)
    test = [r for r in rows if r["split"] == "test" and r["original_image_path"] in v1]
    for r in test:
        if r["unified_class"] == DOUBTFUL and v1[r["original_image_path"]]["label"] == "healthy":
            take(r, "v1_called_it_healthy")
    rng.shuffle(test)
    for label, wanted in OTHERS.items():
        for r in test:
            if wanted and r["unified_class"] == label == v1[r["original_image_path"]]["label"] and take(r, "random_comparison"):
                wanted -= 1
    return chosen


def start_page(cases: list) -> str:
    e = html.escape
    codes = "".join(f"<tr><td><code>{i}</code></td><td>{e(name)}{' <b>(laboratory needed to confirm)</b>' if i in SCHEMA['lab_required'] else ''}</td></tr>"
                    for i, name in _labels()["groundnut"])
    questions = "".join(f"<tr><td><code>{q}</code></td><td>{e(text)}</td><td>{', '.join(f'<code>{v}</code>' for v in allowed) if allowed else 'A few words'}</td></tr>"
                        for q, (allowed, text) in QUESTIONS.items())
    photos = "".join(f'<figure><img src="photos/{e(f)}" alt="Photo {e(c)}"><figcaption>{e(c)}</figcaption></figure>' for c, f in cases)
    title, url = SOURCES[SOURCE]
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Groundnut leaf review: start here</title><style>
body{{font:17px/1.5 system-ui,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem;color:#1b1b1b;background:#fff}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #bbb;padding:.35rem .6rem;text-align:left;vertical-align:top}}
figure{{margin:0 0 2rem;break-inside:avoid}}img{{max-width:100%;height:auto;display:block}}figcaption{{font-weight:600}}code{{font-size:.85em}}</style></head><body>
<h1>Groundnut leaf review: start here</h1>
<p>Thank you for helping. You will look at {len(cases)} photos from a public groundnut dataset and give your own opinion. They are not from farms in Gujarat.
Some may be healthy, some may be sick, and some may be unsuitable. This does not test you.</p>
<p><b>About the project.</b> Smart Crop Health is a research project. It may become a commercial product in the future. That has not been decided or approved.
We use your answers for research only, unless you agree to more in writing.</p>
<h2>What to do</h2>
<ol><li>Look at each photo below, or in the <code>photos</code> folder, where you can enlarge it.</li>
<li>Fill in one row for each photo in <code>review_sheet.csv</code> and in <code>leaf_questions.csv</code>. Excel can open both.</li>
<li>Save both as CSV, and send them back to the person who gave you this folder.</li></ol>
<p>Please work alone. Do not search for the photos online, and do not ask what a computer model said. <b>"I cannot tell" is a useful answer.</b>
You may stop at any time and send back what you have.</p>
<h2>review_sheet.csv</h2><table><tr><th>Column</th><th>Your answer</th></tr>
<tr><td><code>expert_id</code></td><td>The code we gave you, such as EXP_REV_01. Never your name</td></tr>
<tr><td><code>crop_seen</code></td><td>{", ".join(f"<code>{c}</code>" for c in CROPS_SEEN)}</td></tr>
<tr><td><code>label</code></td><td>The most likely problem, as a code from the list below; or <code>healthy</code>, <code>mixed</code>, <code>other</code>, <code>unknown_unresolved</code>, <code>unusable_photo</code></td></tr>
<tr><td><code>confidence</code></td><td><code>high</code>, <code>medium</code> or <code>low</code></td></tr>
<tr><td><code>other_possible_labels</code></td><td>Other codes it could be, separated by ; or empty</td></tr>
<tr><td><code>reasoning</code></td><td>A few words: what you saw, and what makes you unsure</td></tr>
<tr><td><code>severity</code></td><td><code>none</code>, <code>mild</code>, <code>moderate</code>, <code>severe</code> or <code>unknown</code></td></tr>
<tr><td><code>lab_test_needed</code>, <code>photo_good_enough</code></td><td><code>yes</code> or <code>no</code>. The second one means: good enough for a diagnosis</td></tr>
<tr><td><code>reviewed_on</code></td><td>Date as year-month-day, such as 2027-02-15</td></tr>
<tr><td><code>comments</code></td><td>Anything else</td></tr></table>
<p>The columns for date, stage and variety are empty, because the dataset does not give them.</p>
<h2>leaf_questions.csv</h2><table><tr><th>Column</th><th>Question</th><th>Answers</th></tr>{questions}</table>
<h2>Codes</h2><table>{codes}</table>
<h2>Photos</h2>{photos}
<h2>Photo credits</h2><p>{e(title)}. <a href="{url}">{url}</a>. Licence: <a href="{LICENCE_URL}">{LICENCE}</a>. Changes made: we picked {len(cases)} photos,
gave them new names, removed camera data and saved them again as JPEG. The authors have not endorsed this project.
Please do not copy the photos elsewhere until the review is finished.</p></body></html>
"""


def build(package_dir: Path, key_dir: Path, rng=None) -> dict:
    refuse_git(key_dir)  # before anything is written
    refuse_git(package_dir)
    rng = rng or random.SystemRandom()
    chosen = choose(rng)
    rng.shuffle(chosen)
    cases = [{"case_id": f"LEAF_{n:02d}", "crop": "groundnut", "image_path": r["original_image_path"]} for n, r in enumerate(chosen, 1)]
    listing = key_dir.with_name(key_dir.name + "_selection.csv")
    if listing.exists():
        raise SystemExit(f"{listing} already exists. Nothing was changed.")
    listing.parent.mkdir(parents=True, exist_ok=True)
    write_table(listing, cases[0], cases)
    try:
        result = blind_list(listing, ROOT, package_dir, key_dir, rng)
    finally:
        listing.unlink()
    title, url = SOURCES[SOURCE]
    write_table(key_dir / "why_chosen_and_source.csv", KEY_COLUMNS, [{
        "review_id": c["case_id"], "why_chosen": r["why_chosen"], "published_label": r["unified_class"],
        "original_file": r["original_image_path"].replace("\\", "/"), "original_sha256": _sha256_file(str(ROOT / r["original_image_path"].replace("\\", "/"))),
        "near_copy_group": r["dup_group_id"], "v1_split": r["split"], "v2_split": r["v2_split"], "dataset_title": title, "dataset_url": url,
        "licence": LICENCE, "licence_url": LICENCE_URL, "changes_made": "renamed; camera data removed; saved again as JPEG"} for c, r in zip(cases, chosen)])
    # `results` shows these only for photos on which the experts are done.
    write_table(key_dir / "v1_answers_open_after_review.csv", PREDICTIONS, [
        {"image_id": c["case_id"], "model_version": r["v1"].get("model", ""), "predicted_class": r["v1"].get("label", ""),
         "confidence": r["v1"].get("confidence", ""), "gate_status": r["v1"].get("status", "not_run_v1_was_trained_on_it")} for c, r in zip(cases, chosen)])
    for reviewer in ("reviewer_1", "reviewer_2"):
        folder = package_dir / reviewer
        _, sheet = read_table(folder / "review_sheet.csv")
        (folder / "START_HERE.html").write_text(start_page([(s["case_id"], s["photos"]) for s in sheet]), encoding="utf-8")
        write_table(folder / "leaf_questions.csv", ANSWER_COLUMNS, [{"case_id": s["case_id"]} for s in sheet])
    return {**result, "photos_by_reason": dict(Counter(r["why_chosen"] for r in chosen))}


def results(package_dir: Path, key_dir: Path, report_dir: Path) -> dict:
    """Join both experts' answers. Reports agreement with the published label; never writes a new label anywhere."""
    refuse_git(report_dir)
    summary = compare(package_dir, key_dir, report_dir, key_dir / "v1_answers_open_after_review.csv")
    _, key = read_table(key_dir / "case_key.csv")
    subject = {(k["reviewer"], k["case_id"]): k["subject"] for k in key}
    details, problems = {}, []
    for reviewer in ("reviewer_1", "reviewer_2"):
        _, rows = read_table(package_dir / reviewer / "leaf_questions.csv")
        for r in rows:
            name = subject.get((reviewer, r["case_id"]))
            bad = [q for q, (allowed, _) in QUESTIONS.items() if allowed and r[q] and r[q] not in allowed]
            if name is None or bad:
                problems.append({"case": f"{reviewer}:{r['case_id']}", "problem": f"not an allowed answer: {', '.join(bad)}" if bad else "unknown case code"})
            details[name, reviewer] = r
    _, status = read_table(report_dir / "review_status.csv")
    _, proposed = read_table(report_dir / "proposed_labels.csv")
    _, chosen = read_table(key_dir / "why_chosen_and_source.csv")
    states, labels = {s["subject"]: s["review_status"] for s in status}, {p["image_id"]: p for p in proposed}
    rows, table = [], {}
    for c in chosen:
        i, label = c["review_id"], labels.get(c["review_id"], {})
        ids = _INDEX["model_class_map"]["groundnut"][c["published_label"]]["disease_ids"] or [c["published_label"]]
        given = [label.get("first_label", ""), label.get("second_expert_label", "")]
        outcome = "review_not_finished" if not all(given) else "experts_disagree" if given[0] != given[1] else \
            "both_support_the_published_label" if given[0] in ids else "both_say_something_else"
        rows.append({"review_id": i, "why_chosen": c["why_chosen"], "published_label": c["published_label"], "expert_1": given[0], "expert_2": given[1],
                     "review_status": states.get(i, ""), "outcome": outcome,
                     **{f"{q}_{n}": details.get((i, f"reviewer_{n}"), {}).get(q, "") for q in QUESTIONS for n in (1, 2)},
                     "label_changed_by_this_tool": "no"})
        table.setdefault(f"{c['why_chosen']}/{c['published_label']}", Counter())[outcome] += 1
    write_table(report_dir / "leaf_spot_outcomes.csv", rows[0], rows)
    write_table(report_dir / "leaf_question_problems.csv", ["case", "problem"], problems)
    out = {**summary, "outcomes": {k: dict(v) for k, v in sorted(table.items())}, "leaf_question_problems": len(problems), "labels_changed": 0}
    (report_dir / "leaf_spot_summary.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("build", "results"))
    parser.add_argument("--package-dir", type=Path, required=True)
    parser.add_argument("--key-dir", type=Path, required=True)
    parser.add_argument("--report-dir", type=Path)
    a = parser.parse_args()
    if a.command == "results" and not a.report_dir:
        parser.error("--report-dir is needed")
    print(json.dumps(build(a.package_dir, a.key_dir) if a.command == "build" else results(a.package_dir, a.key_dir, a.report_dir), indent=2))

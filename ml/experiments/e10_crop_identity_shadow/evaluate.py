"""Run the crop identity shadow of the AI service over labelled photos and count how often it is right.

    ai-service\\venv\\Scripts\\python.exe -m ml.experiments.e10_crop_identity_shadow.evaluate list   <folder>
    ai-service\\venv\\Scripts\\python.exe -m ml.experiments.e10_crop_identity_shadow.evaluate run    <folder> <part> <parts>
    ai-service\\venv\\Scripts\\python.exe -m ml.experiments.e10_crop_identity_shadow.evaluate report <folder> <parts>

It uses the service's own photo reader and shadow component, so a result here is what the shadow would write down. It trains nothing and
changes no model, limit or setting. A later crop identity model can be measured in the same way: `run_photo` takes any check with a
`look(photo, selected_crop)`.

Familiar and unseen collections are never mixed into one number. Every share comes with its number of photos and a 95 % interval. The
photos of one collection are alike, so the true uncertainty is larger than the interval.
"""

import hashlib
import json
import math
import os
import sys
from collections import Counter

from PIL import ImageEnhance, ImageFilter

from ml.experiments.e10_crop_identity_shadow.photos import FAMILIAR, NOT_EVALUABLE, TRUTHS, UNSEEN, draw, familiar, unseen
from ml.v3_candidate.data_sources import ROOT, read_bytes

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "results.json")
CROPS = ("cotton", "groundnut")
ANSWERS = (*TRUTHS, "UNCERTAIN")
MIN_PHOTOS = 30
SURE = 0.9
MADE_POOR = {  # by software, on the small copy. Not real poor photos.
    "blurred": lambda im: im.filter(ImageFilter.GaussianBlur(4)),
    "dark": lambda im: ImageEnhance.Brightness(im).enhance(0.15),
    "overexposed": lambda im: ImageEnhance.Brightness(im).enhance(4),
}


# Counting

def share(hits, photos):
    """A share with its 95 % Wilson interval in percent, or the reason why none is given."""
    if photos < MIN_PHOTOS:
        return {"photos": photos, "not_reported": f"fewer than {MIN_PHOTOS} photos"}
    p, z = hits / photos, 1.959964
    middle, width = p + z * z / (2 * photos), z * math.sqrt(p * (1 - p) / photos + z * z / (4 * photos * photos))
    low, high = ((middle + side * width) / (1 + z * z / photos) for side in (-1, 1))
    return {"photos": photos, "count": hits, "percent": round(100 * p, 1), "from": round(100 * max(0.0, low), 1), "to": round(100 * min(1.0, high), 1)}


def identity(cases):
    """Does the check name what the photo shows? UNCERTAIN counts as not right. The photo quality step plays no part here."""
    table = {t: Counter(c["answer"] for c in cases if c["truth"] == t) for t in TRUTHS}
    size = {t: sum(table[t].values()) for t in TRUTHS}
    said = {t: sum(table[other][t] for other in TRUTHS) for t in TRUTHS}
    enough = [t for t in TRUTHS if size[t] >= MIN_PHOTOS]
    f1 = {t: 2 * table[t][t] / (size[t] + said[t]) for t in enough}
    wrong = [c for c in cases if c["answer"] not in (c["truth"], "UNCERTAIN")]
    return {
        "confusion": {t: {a: table[t][a] for a in ANSWERS} for t in TRUTHS if size[t]},
        "accuracy": share(sum(table[t][t] for t in TRUTHS), len(cases)),
        "per_class": {t: {"recall": share(table[t][t], size[t]), "precision": share(table[t][t], said[t]), "f1": round(f1[t], 4)} for t in enough},
        "not_reported": {t: f"{size[t]} photos" for t in TRUTHS if t not in enough},
        "macro_f1": {"classes": enough, "value": round(sum(f1.values()) / len(f1), 4)} if f1 else None,
        "sure_but_wrong": {"meaning": f"wrong answer with a confidence of {SURE} or more", **share(sum(c["confidence"] >= SURE for c in wrong), len(cases))},
    }


def expected(selected, truth):
    """What a perfect check would write down. None: nobody reliable says what the photo shows."""
    if truth is None:
        return None
    if truth == "NON_LEAF":
        return "NON_LEAF"
    if truth == "OTHER_CROP":
        return "UNSUPPORTED_CROP"
    return "MATCH" if truth == selected.upper() else "MISMATCH"


def outcome(record):
    return "NON_LEAF" if record["status"] == "NON_LEAF" else record["match"]


def judge(selected, truth, record):
    wanted = expected(selected, truth)
    return "NOT_EVALUABLE" if wanted is None else "AS_EXPECTED" if outcome(record) == wanted else "NOT_AS_EXPECTED"


def pairs(cases, selected, keep):
    return [c["records"][selected] for c in cases if keep(c)]


def safety(cases):
    out = {}
    for crop in CROPS:
        mine = pairs(cases, crop, lambda c: c["truth"] == crop.upper())
        no_statement = sum(r["match"] != "MATCH" and r["status"] in ("UNCERTAIN", "POOR_IMAGE", "ERROR") for r in mine)
        refused = sum(r["match"] != "MATCH" for r in mine)
        out[f"{crop} selected"] = {
            "right crop not confirmed (false rejection)": share(refused, len(mine)),
            "of these: something false is said": share(refused - no_statement, len(mine)),
            "of these: uncertain or poor photo": share(no_statement, len(mine)),
            "other supported crop accepted": accepted(pairs(cases, crop, lambda c: c["truth"] in ("COTTON", "GROUNDNUT") and c["truth"] != crop.upper())),
            "unsupported crop accepted": accepted(pairs(cases, crop, lambda c: c["truth"] == "OTHER_CROP")),
            "photo without a leaf accepted": accepted(pairs(cases, crop, lambda c: c["truth"] == "NON_LEAF")),
        }
        for name, status in (("uncertain", "UNCERTAIN"), ("poor photo", "POOR_IMAGE")):
            out[f"{crop} selected"][name] = {t: share(sum(r["status"] == status for r in rs), len(rs)) for t in TRUTHS
                                             if (rs := pairs(cases, crop, lambda c: c["truth"] == t))}
        out[f"{crop} selected"]["unsupported crop recognised"] = recognised(pairs(cases, crop, lambda c: c["truth"] == "OTHER_CROP"), "OTHER_CROP")
        out[f"{crop} selected"]["photo without a leaf recognised"] = recognised(pairs(cases, crop, lambda c: c["truth"] == "NON_LEAF"), "NON_LEAF")
    return out


def accepted(records):
    return share(sum(r["match"] == "MATCH" for r in records), len(records))


def recognised(records, status):
    return share(sum(r["status"] == status for r in records), len(records))


def mismatch_table(cases):
    """Selected crop against real content. Tomato is named here by its dataset; the check itself only knows `other crop`."""
    shows = {"Cotton": lambda c: c["truth"] == "COTTON", "Groundnut": lambda c: c["truth"] == "GROUNDNUT", "Tomato": lambda c: c["kind"] == "tomato",
             "Other plants": lambda c: c["truth"] == "OTHER_CROP" and c["kind"] != "tomato", "No leaf": lambda c: c["truth"] == "NON_LEAF"}
    out = []
    for crop in CROPS:
        for name, keep in shows.items():
            hits = [c for c in cases if keep(c)]
            if hits:
                got = Counter(outcome(c["records"][crop]) for c in hits)
                out.append({"selected": crop, "photo_shows": name, "expected": expected(crop, hits[0]["truth"]),
                            "as_expected": share(sum(judge(crop, c["truth"], c["records"][crop]) == "AS_EXPECTED" for c in hits), len(hits)),
                            "outcomes": dict(got.most_common())})
    return out


def report(cases, poor):
    known = [c for c in cases if c["truth"] is not None]
    out = {"photos": len(known), "not_evaluable_photos": len(cases) - len(known), "errors": sum(r["status"] == "ERROR" for c in cases for r in c["records"].values()),
           "not_evaluable": NOT_EVALUABLE}
    for name in (FAMILIAR, UNSEEN):
        part = [c for c in known if c["set"] == name]
        pooled = [c for c in part if c["pooled"]]
        out[name] = {
            "collections": {f"{s} | {k}": {"counted_in_pooled_numbers": any(c["pooled"] for c in g), "answers": dict(Counter(c["answer"] for c in g).most_common()),
                                           "right": share(sum(c["answer"] == c["truth"] for c in g), len(g))}
                            for s, k in sorted({(c["source"], c["kind"]) for c in part}) if (g := [c for c in part if (c["source"], c["kind"]) == (s, k)])},
            "identity": identity(pooled), "safety": safety(pooled), "selected_crop_against_photo": mismatch_table(pooled)}
    out["made_poor_by_software"] = {
        f"{kind} | {truth.lower()}": {"called a poor photo": share(sum(r["status"] == "POOR_IMAGE" for r in g), len(g)),
                                      "answers of the check without the quality step": dict(Counter(r["answer"] for r in g).most_common())}
        for kind in MADE_POOR for truth in ("COTTON", "GROUNDNUT") if (g := [r for r in poor if (r["kind"], r["truth"]) == (kind, truth)])}
    return out


# Running

def run_photo(check, photo, selected_crop):
    from app.services.crop_identity_shadow import evaluate
    r = evaluate(check, photo, selected_crop)
    return {"status": r.shadow_status, "match": r.crop_match, "answer": r.shadow_model_answer or "ERROR", "confidence": r.shadow_confidence, "error": r.error}


def make_list(folder):
    os.makedirs(folder, exist_ok=True)
    everything = familiar() + unseen()
    poor = [p for truth in ("COTTON", "GROUNDNUT") for p in draw([p for p in everything if p["set"] == FAMILIAR and p["truth"] == truth], 100, seed=7)]
    text = json.dumps({"photos": everything, "poor": poor})
    with open(os.path.join(folder, "list.json"), "w", encoding="utf-8") as f:
        f.write(text)
    for key, count in sorted(Counter((p["set"], p["truth"], p["source"], p["kind"]) for p in everything).items()):
        print(*key, count)
    print(len(everything), "photos,", len(poor), "of them also made poor")


def load_check():
    from app.core.config import Settings
    from app.services.crop_identity_shadow import CropIdentityCheck
    settings = Settings()
    return CropIdentityCheck(settings.reliability_artifacts_dir, settings.reliability_gate_config_relpath)


def run(folder, part, parts):
    import torch
    from app.services.crop_identity_shadow import small_copy
    from app.utils.image_validation import decode_rgb
    torch.set_num_threads(2)  # several parts run at the same time
    check = load_check()
    with open(os.path.join(folder, "list.json"), encoding="utf-8") as f:
        todo = json.load(f)
    cases, poor = [], []
    for p in todo["photos"][part::parts]:
        photo = small_copy(decode_rgb(read_bytes(p["path"]))[0])
        records = {crop: run_photo(check, photo, crop) for crop in CROPS}
        answers = {(r["answer"], r["confidence"]) for r in records.values()}
        assert len(answers) == 1, "the answer must not depend on the selected crop"
        cases.append({**p, "records": records, "answer": records["cotton"]["answer"], "confidence": records["cotton"]["confidence"]})
    for p in todo["poor"][part::parts]:
        photo = small_copy(decode_rgb(read_bytes(p["path"]))[0])
        for kind, change in MADE_POOR.items():
            poor.append({"kind": kind, "truth": p["truth"], **run_photo(check, change(photo), p["truth"].lower())})
    with open(os.path.join(folder, f"part{part}.json"), "w", encoding="utf-8") as f:
        json.dump({"cases": cases, "poor": poor}, f)
    print("part", part, len(cases), "photos", len(poor), "poor copies")


def write_report(folder, parts):
    cases, poor = [], []
    for part in range(parts):
        with open(os.path.join(folder, f"part{part}.json"), encoding="utf-8") as f:
            found = json.load(f)
        cases, poor = cases + found["cases"], poor + found["poor"]
    with open(os.path.join(folder, "list.json"), "rb") as f:
        raw = f.read()
    assert len(cases) == len(json.loads(raw)["photos"]), "a part is missing"
    check = load_check()
    out = {
        "what": "Crop identity shadow, measured offline. Labels are those of the publishers. No expert label, no photo from Gujarat.",
        "check": {"model": check.model_version, "preprocessing": check.preprocessing_version, "limits": "unchanged"},
        "photo_list_sha256": hashlib.sha256(raw).hexdigest(), "smallest_group_reported": MIN_PHOTOS, **report(cases, poor)}
    with open(RESULTS, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print("written", RESULTS)


def main(step, folder, *numbers):
    sys.path.insert(0, os.path.join(ROOT, "ai-service"))
    {"list": make_list, "run": run, "report": write_report}[step](folder, *map(int, numbers))


if __name__ == "__main__":
    main(*sys.argv[1:])

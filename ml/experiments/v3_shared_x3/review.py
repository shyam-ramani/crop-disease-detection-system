"""Phase B: a blinded check of doubtful labels by Member 1 and Member 2. No label is changed here, and nothing is sent anywhere.

    ml/.venv/Scripts/python.exe -m ml.experiments.v3_shared_x3.review build   <package folder> <key folder>
    ml/.venv/Scripts/python.exe -m ml.experiments.v3_shared_x3.review results <package folder> <key folder> <report folder>

All folders must be outside Git, because the repository is public. Each member gets a folder of their own, with their own codes and order.
The page shows no published label, no model answer, no source and no reason. These are in the key folder only.
"""

import csv
import hashlib
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

from ml.experiments.v3_shared_x3.audit_files import MANIFEST
from ml.v3_candidate import data_sources as ds

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "e6_field_collection"))
from field_dataset import refuse_git  # noqa: E402

MEMBERS, MOST, SIDE = ("member_1", "member_2"), 96, 1600
CROPS = ("cotton", "groundnut", "other_crop", "not_a_leaf", "cannot_determine")
STATUS = ("healthy", "diseased_or_damaged", "cannot_determine")
QUALITY, CONFIDENCE = ("good_enough", "not_good_enough"), ("high", "medium", "low")
DISEASES = {"cotton": ["alternaria_leaf_spot", "bacterial_blight", "cercospora_leaf_spot", "curl_virus", "fusarium_wilt", "grey_mildew", "herbicide_growth_damage", "leaf_enation",
                       "leaf_hopper_jassids", "leaf_reddening", "leaf_variegation", "verticillium_wilt"],
            "groundnut": ["alternaria_leaf_spot", "early_leaf_spot", "late_leaf_spot", "nutrition_deficiency", "rosette_virus", "rust", "web_blotch"]}
ANSWERS = ["none_healthy", *sorted({d for v in DISEASES.values() for d in v}), "early_or_late_leaf_spot_not_sure_which", "more_than_one", "something_else", "cannot_determine"]
FIELDS = ["case_id", "crop", "status", "disease", "confidence", "photo_quality", "note"]
ALLOWED = {"crop": CROPS, "status": STATUS, "disease": ANSWERS, "confidence": CONFIDENCE, "photo_quality": QUALITY}


def table(path, rows=None, columns=None):
    if rows is None:
        with open(path, encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, columns or list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def choose(rng):
    """(row, reason). One photo for each group of copies."""
    metrics = Path(ds.ROOT) / "docs/ai-audit/model-improvement/metrics"
    rows = {r["image_id"]: r for r in ds.rows(MANIFEST)}
    groups, taken, out = defaultdict(list), set(), []
    for r in rows.values():
        if r["reason"] in ("same_photo_has_two_labels", "label_conflict"):
            groups[r["source_group"]].append(r)

    def take(r, why):
        if len(out) < MOST and r["source_group"] not in taken:
            taken.add(r["source_group"])
            out.append((r, why))
            return True
        return False
    for g in groups.values():
        take(g[0], "same_photo_published_with_two_labels")
    for q in table(metrics / "labels_to_check.csv"):
        take(rows[q["sample_id"]], "two_models_agree_on_another_answer")
    called = [rows[p["sample_id"]] for p in table(metrics / "predictions.csv") if p["model"].startswith(("V1", "V3")) and p["publisher_label"] == "early_leaf_spot" and p["top1"] == "healthy"]
    called = list({r["image_id"]: r for r in called}.values())
    rng.shuffle(called)
    wanted = 12
    for r in called:
        wanted -= wanted > 0 and take(r, "early_leaf_spot_called_healthy_by_a_model")
    known = [r for r in rows.values() if r["split"] in ("train", "val", "test_seen_source", "holdout_new_source", "external_test") and r["crop"] in DISEASES and r["label"] in (*ANSWERS, "healthy")]
    rng.shuffle(known)
    for r in known:
        take(r, "random_comparison")
    return out


def page(member, cases):
    data = json.dumps({"member": member, "cases": cases, "allowed": ALLOWED, "diseases": DISEASES, "answers": ANSWERS, "fields": FIELDS})
    return """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Leaf label review</title><style>
body{font:16px/1.5 system-ui,sans-serif;max-width:62rem;margin:1.5rem auto;padding:0 1rem;color:#1b1b1b;background:#fff}
section{border-top:1px solid #bbb;padding:1rem 0}img{max-width:100%;max-height:80vh;display:block;margin-bottom:.6rem}
label{display:inline-block;margin:0 1rem .5rem 0}select,input{font:inherit;display:block}input{width:22rem;max-width:90vw}
#bar{position:sticky;top:0;background:#fff;padding:.5rem 0;border-bottom:1px solid #bbb}button{font:inherit}.open h2::after{content:" (not finished)";color:#a33;font-size:.8em}</style></head><body>
<h1>Leaf label review</h1>
<p>Please work alone. Do not discuss the photos with the other member before both of you are finished. Do not ask a model, and do not search for the photos.</p>
<ul><li><b>"Cannot determine" is a good answer.</b> Do not guess.</li>
<li>Some photos are ordinary, some are difficult. You are not told which.</li>
<li>If the leaf looks healthy, choose status "healthy" and disease "none healthy".</li>
<li>Your answers stay in this browser. Press the button to save them as a file, and put that file in this folder.</li></ul>
<div id="bar"><span id="count"></span> <button id="save">Save answers as a file</button></div><main></main><script>
const D=""" + data + """;const K="x3-review-"+D.member;let A=JSON.parse(localStorage.getItem(K)||"{}");
const nice=t=>t.replaceAll("_"," "),need=D.fields.filter(f=>f!="case_id"&&f!="note"),done=c=>need.every(f=>(A[c]||{})[f]);
function count(){const n=D.cases.filter(done).length;document.getElementById("count").textContent=n+" of "+D.cases.length+" finished.";
for(const s of document.querySelectorAll("section"))s.className=done(s.id)?"":"open"}
for(const c of D.cases){const s=document.createElement("section");s.id=c;const h=document.createElement("h2");h.textContent=c;const i=new Image();i.loading="lazy";i.src="photos/"+c+".jpg";i.alt="Photo "+c;s.append(h,i);
for(const f of [...need,"note"]){const l=document.createElement("label");l.textContent=nice(f);let e;
if(f=="note"){e=document.createElement("input")}else{e=document.createElement("select");
const fill=()=>{const crop=(A[c]||{}).crop,known=new Set(Object.values(D.diseases).flat());e.replaceChildren(new Option("",""),...D.allowed[f].filter(v=>f!="disease"||!D.diseases[crop]||!known.has(v)||D.diseases[crop].includes(v)).map(v=>new Option(nice(v),v)));e.value=(A[c]||{})[f]||""};
fill();if(f=="disease")s.addEventListener("crop",()=>{fill();if(!e.value&&A[c])A[c].disease=""})}
e.value=(A[c]||{})[f]||"";e.onchange=()=>{(A[c]=A[c]||{})[f]=e.value;if(f=="crop")s.dispatchEvent(new Event("crop"));localStorage.setItem(K,JSON.stringify(A));count()};l.append(e);s.append(l)}
document.querySelector("main").append(s)}
document.getElementById("save").onclick=()=>{const q=v=>'"'+String(v||"").replaceAll('"','""')+'"';const t=[D.fields.join(","),...D.cases.map(c=>D.fields.map(f=>q(f=="case_id"?c:(A[c]||{})[f])).join(","))].join("\\r\\n");
const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([t],{type:"text/csv"}));a.download="answers.csv";a.click()};count();
</script></body></html>
"""


def build(package, key, rng=None):
    package, key = Path(package), Path(key)
    for folder in (package, key):
        refuse_git(folder)
        if folder.exists():
            raise SystemExit(f"{folder} exists. Nothing was changed.")
    if key.resolve() == package.resolve() or package.resolve() in key.resolve().parents:
        raise SystemExit("The key must not be inside the package.")
    rng = rng or random.SystemRandom()
    chosen, book = choose(rng), []
    for member in MEMBERS:
        photos = package / member / "photos"
        photos.mkdir(parents=True)
        order = list(range(len(chosen)))
        rng.shuffle(order)
        codes = [f"{'AB'[MEMBERS.index(member)]}{n:03d}" for n in range(1, len(order) + 1)]
        for code, i in zip(codes, order):
            r, why = chosen[i]
            im = ds.open_photo(r["original_path"])
            im.thumbnail((SIDE, SIDE))
            im.info.clear()
            im.save(photos / f"{code}.jpg", quality=90)
            book.append({"member": member, "case_id": code, "image_id": r["image_id"], "why": why})
        (package / member / "START_HERE.html").write_text(page(member, codes), encoding="utf-8")
    key.mkdir(parents=True)
    table(key / "case_key.csv", book)
    return {"photos": len(chosen), "by_reason": dict(Counter(w for _, w in chosen)), "by_crop": dict(Counter(r["crop"] for r, _ in chosen)),
            "key_sha256": hashlib.sha256((key / "case_key.csv").read_bytes()).hexdigest()}


def outcome(a, b):
    """One word for two independent answers."""
    if a is None or b is None or any(not x[f] for x in (a, b) for f in ALLOWED):
        return "NOT_FINISHED"
    for x in (a, b):
        if x["photo_quality"] == "not_good_enough" or "cannot_determine" in (x["crop"], x["status"], x["disease"]):
            return "CANNOT_DETERMINE"
    return "TEAM_AGREED" if all(a[f] == b[f] for f in ("crop", "status", "disease")) else "UNRESOLVED"


def problem(x):
    bad = [f for f, allowed in ALLOWED.items() if x[f] and x[f] not in allowed]
    if x["status"] and x["disease"] and "cannot_determine" not in (x["status"], x["disease"]) and (x["status"] == "healthy") != (x["disease"] == "none_healthy"):
        bad.append("status and disease contradict each other")
    return ", ".join(bad)


def results(package, key, report):
    package, key, report = Path(package), Path(key), Path(report)
    refuse_git(report)
    if report.exists():
        raise SystemExit(f"{report} exists. Nothing was changed.")
    given, problems = defaultdict(dict), []
    code = {(k["member"], k["case_id"]): k for k in table(key / "case_key.csv")}
    why = {k["image_id"]: k["why"] for k in code.values()}
    for member in MEMBERS:
        path = package / member / "answers.csv"
        if not path.exists():
            raise SystemExit(f"{member} has not finished: answers.csv is missing. The key stays closed until both are done.")
        for x in table(path):
            k = code.get((member, x["case_id"]))
            bad = "unknown case" if k is None else "answered twice" if member in given[k["image_id"]] else problem(x)
            if bad:
                problems.append({"member": member, "case_id": x["case_id"], "problem": bad})
            else:
                given[k["image_id"]][member] = x
    if problems:
        raise SystemExit("Correct these answers first: " + "; ".join(f"{p['member']} {p['case_id']}: {p['problem']}" for p in problems))
    published = {r["image_id"]: r for r in ds.rows(MANIFEST)}
    out = []
    for i in sorted(why):
        a, b = (given[i].get(m) for m in MEMBERS)
        state = outcome(a, b)
        agreed = state == "TEAM_AGREED"
        out.append({"image_id": i, "why": why[i], "publisher_crop": published[i]["crop"], "publisher_label": published[i]["label"], "outcome": state,
                    "team_crop": a["crop"] if agreed else "", "team_label": ("healthy" if a["disease"] == "none_healthy" else a["disease"]) if agreed else "",
                    **{f"{m}_{f}": (x or {}).get(f, "") for m, x in zip(MEMBERS, (a, b)) for f in ALLOWED},
                    "expert_verified": "no", "approved_for_training": "no"})
    report.mkdir(parents=True)
    table(report / "team_review.csv", out)
    return {"outcomes": dict(Counter(o["outcome"] for o in out)), "by_reason": {w: dict(Counter(o["outcome"] for o in out if o["why"] == w)) for w in sorted(set(why.values()))},
            "agreed_and_same_as_publisher": sum(o["outcome"] == "TEAM_AGREED" and (o["team_crop"], o["team_label"]) == (o["publisher_crop"], o["publisher_label"]) for o in out),
            "labels_changed": 0}


if __name__ == "__main__":
    print(json.dumps({"build": build, "results": results}[sys.argv[1]](*sys.argv[2:]), indent=1))

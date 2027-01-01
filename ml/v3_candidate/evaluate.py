"""Compare V1 with the V3 experiments on the same photos. Limits come from tuning photos only; the test photos are measured once.

    ml/.venv/Scripts/python.exe -m ml.v3_candidate.evaluate

A result is "accepted" when the system gives a class name to the user. Otherwise it holds back (HOLD/UNKNOWN).
"""

import json
import os
import sys
from collections import Counter, defaultdict

import numpy as np
import torch
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support, roc_auc_score

from ml.pipeline.evaluation import fit_temperature, load_model, softmax
from ml.v3_candidate import data_sources as ds
from ml.v3_candidate.prepare_tests import FILE, FILE_V3, test_rows
from ml.v3_candidate.train import COTTON, GROUNDNUT, MEAN, STD

CROPS = ("cotton", "groundnut")
LEAF_SPOT = {"early_leaf_spot", "late_leaf_spot", "leaf_spot_combined"}
MAX_ERROR, KEEP, LOWEST_LIMIT, POOR = 0.05, 0.95, 0.50, 100
RESULTS = os.path.join(ds.HERE, "results")


def run(model, photos, device, damage=None):
    out = []
    mean, std = torch.tensor(MEAN, device=device).view(1, 3, 1, 1), torch.tensor(STD, device=device).view(1, 3, 1, 1)
    with torch.no_grad():
        for s in range(0, len(photos), 64):
            x = torch.from_numpy(np.array(photos[s:s + 64])).to(device).permute(0, 3, 1, 2).contiguous().float() / 255
            if damage == "dark":
                x = x * 0.25
            elif damage == "blur":
                x = torch.nn.functional.interpolate(torch.nn.functional.interpolate(x, size=28, mode="area"), size=224, mode="bilinear")
            out.append(model((x - mean) / std).float().cpu().numpy())
    return np.concatenate(out)


class V1:
    """The two released models, one per crop. The chosen crop decides which one answers."""
    def __init__(self, registry):
        self.info, self.names = registry, {c: registry[c]["class_names"] for c in CROPS}
        self.t = {c: registry[c]["temperature"] for c in CROPS}
        self.limits = {c: {"confidence": registry[c]["low_confidence_threshold"]} for c in CROPS}

    def scores(self, z, crop):
        p = softmax(z[crop], self.t[crop])
        return {"pred": p.argmax(1), "confidence": p.max(1), "rank": p.max(1), "p": p}

    def accept(self, s, crop):
        return s["confidence"] >= self.limits[crop]["confidence"]


class V3:
    names = {"cotton": COTTON, "groundnut": GROUNDNUT}
    part = {"cotton": slice(0, 10), "groundnut": slice(10, 17)}

    def __init__(self):
        self.t, self.limits = 1.0, {c: {"confidence": 0.5, "crop_share": 0.0, "energy": -1e9} for c in CROPS}

    def scores(self, z, crop):
        z = z["joint"]
        p, mine = softmax(z, self.t), z[:, self.part[crop]]
        share, inside = p[:, self.part[crop]].sum(1), softmax(mine, self.t)
        top = mine.max(1)
        energy = top + np.log(np.exp(mine - top[:, None]).sum(1))
        return {"pred": inside.argmax(1), "confidence": inside.max(1), "crop_share": share, "energy": energy, "rank": inside.max(1) * share, "p": inside}

    def accept(self, s, crop):
        lim = self.limits[crop]
        return (s["confidence"] >= lim["confidence"]) & (s["crop_share"] >= lim["crop_share"]) & (s["energy"] >= lim["energy"])


def lowest_safe_limit(confidence, right, weight):
    """Lowest limit from 0.50 up at which at most 5 percent of the accepted tuning photos are wrong."""
    for limit in (n / 100 for n in range(round(LOWEST_LIMIT * 100), 100)):
        ok = confidence >= limit
        if ok.any() and weight[ok & ~right].sum() / weight[ok].sum() <= MAX_ERROR:
            return limit
    return 0.99


def tune(system, z, rows, pick):
    """Set the limits from tuning photos of the crop, each source counted equally."""
    for crop in CROPS:
        k = np.array([i for i in pick if rows[i]["crop"] == crop and rows[i]["label"] in system.names[crop]])
        y = np.array([system.names[crop].index(rows[i]["label"]) for i in k])
        if isinstance(system, V1):
            system.t = {**system.t, crop: fit_temperature(z[crop][k], y)}
        s = {n: v[k] for n, v in system.scores(z, crop).items()}
        right, count = s["pred"] == y, Counter(rows[i]["source"] for i in k)
        weight = np.array([1 / count[rows[i]["source"]] for i in k])
        lim = dict(system.limits[crop])
        for name in ("crop_share", "energy"):
            if name in lim:
                lim[name] = round(float(np.quantile(s[name][right], 1 - KEEP)), 4)
        lim["confidence"] = lowest_safe_limit(s["confidence"], right, weight)
        system.limits[crop] = lim


def known_result(names, s, ok, y, rows):
    """Photos whose label the model knows."""
    pred, right, n = s["pred"], s["pred"] == y, len(y)
    present = sorted(set(y.tolist()))
    p, r, f, count = precision_recall_fscore_support(y, pred, labels=range(len(names)), average=None, zero_division=0)
    healthy = names.index("healthy")
    sick, group = y != healthy, np.array([c in LEAF_SPOT for c in names])
    bins = np.minimum((s["confidence"] * 10).astype(int), 9)
    share = lambda a, b: round(float(a.sum() / b.sum()), 4) if b.sum() else None  # noqa: E731
    return {
        "photos": n, "accuracy": round(float(right.mean()), 4), "macro_precision": round(float(p[present].mean()), 4),
        "macro_recall": round(float(r[present].mean()), 4), "macro_f1": round(float(f[present].mean()), 4),
        "accuracy_early_late_combined_as_one": round(float((right | (group[pred] & group[y])).mean()), 4),
        "accepted": int(ok.sum()), "coverage": round(float(ok.mean()), 4), "accepted_right": int((ok & right).sum()),
        "accepted_wrong": int((ok & ~right).sum()), "wrong_name_share_of_all": round(float((ok & ~right).mean()), 4),
        "selective_risk": share(ok & ~right, ok), "right_but_held_back": int((~ok & right).sum()),
        "healthy_named_as_disease_accepted": share(ok & ~sick & (pred != healthy), ~sick),
        "disease_named_as_healthy_accepted": share(ok & sick & (pred == healthy), sick),
        "healthy_named_as_disease_before_limits": share(~sick & (pred != healthy), ~sick),
        "disease_named_as_healthy_before_limits": share(sick & (pred == healthy), sick),
        "ece": round(float(sum((bins == b).mean() * abs(s["confidence"][bins == b].mean() - right[bins == b].mean()) for b in range(10) if (bins == b).any())), 4),
        "confidence_histogram": np.histogram(s["confidence"], 10, (0, 1))[0].tolist(),
        "per_class": {names[i]: {"photos": int(count[i]), "precision": round(float(p[i]), 4), "recall": round(float(r[i]), 4), "f1": round(float(f[i]), 4)}
                      for i in present},
        "confusion": {"classes": names, "counts": confusion_matrix(y, pred, labels=range(len(names))).tolist()},
        "by_source": split_view([r["source"] for r in rows], ok, right),
        "by_sharpness": split_view(["possibly blurred" if float(r["blur"]) < POOR else "sharp" for r in rows], ok, right)}


def split_view(keys, ok, right):
    keys = np.array(keys)
    return {k: {"photos": int((keys == k).sum()), "accuracy": round(float(right[keys == k].mean()), 4), "accepted": int((ok & (keys == k)).sum()),
                "accepted_wrong": int((ok & ~right & (keys == k)).sum())} for k in sorted(set(keys.tolist()))}


def stranger_result(names, s, ok):
    """Photos for which every class name is wrong."""
    return {"photos": len(ok), "accepted_wrong": int(ok.sum()), "false_acceptance": round(float(ok.mean()), 4), "held_back": round(float(1 - ok.mean()), 4),
            "names_given": dict(Counter(np.array(names)[s["pred"][ok]].tolist()).most_common(6)),
            "median_confidence": round(float(np.median(s["confidence"])), 4)}


def interval(a, b, groups):
    """95 percent interval of the difference in the share of wrong accepted names. Whole groups are drawn."""
    members = defaultdict(list)
    for i, g in enumerate(groups):
        members[g].append(i)
    sums = np.array([[(a[m].astype(float) - b[m]).sum(), len(m)] for m in members.values()])
    rng = np.random.default_rng(0)
    draws = [(lambda t: t[0] / t[1])(sums[rng.integers(0, len(sums), len(sums))].sum(0)) for _ in range(1000)]
    return [round(float(v), 4) for v in np.percentile(draws, [2.5, 97.5])]


def measure(system, z, rows, sets):
    out, flags = {}, {}
    for name, (kind, jobs) in sets.items():
        for crop in CROPS:
            k = np.array([i for i, c in jobs if c == crop])
            if not len(k):
                continue
            s = {n: v[k] for n, v in system.scores(z, crop).items()}
            ok, key = system.accept(s, crop), f"{name} | asked as {crop}"
            if kind == "known":
                y = np.array([system.names[crop].index(rows[i]["label"]) for i in k])
                out[key] = known_result(system.names[crop], s, ok, y, [rows[i] for i in k])
                flags[key] = ok & (s["pred"] != y)
            elif kind == "stranger":
                out[key], flags[key] = stranger_result(system.names[crop], s, ok), ok
            else:  # the label says only part of the truth: count the names
                out[key] = {"photos": len(k), "held_back": int((~ok).sum()),
                            "names_given": dict(Counter(np.array(system.names[crop])[s["pred"][ok]].tolist()).most_common())}
            flags[key + "#rank"] = s["rank"]
    return out, flags


def make_sets(rows):
    def jobs(test, crop=lambda r: [r["crop"]]):
        return [(i, c) for i, r in enumerate(rows) if test(r) for c in crop(r)]
    other = lambda r: ["groundnut" if r["crop"] == "cotton" else "cotton"]  # noqa: E731
    both = lambda r: CROPS  # noqa: E731
    six, zen = "cotton_agml_6hm6pc3y43", "cotton_zenodo_17011709"
    new = lambda r: r["split"] in ("holdout_new_source", "unknown_test") or (r["split"] == "external_test" and r["source"] == six)  # noqa: E731
    return {
        "familiar sources": ("known", jobs(lambda r: r["split"] == "test_seen_source")),
        "Kenya and Pakistan holdout": ("known", jobs(lambda r: r["split"] == "holdout_new_source")),
        "outside source 6hm6pc3y43": ("known", jobs(lambda r: r["split"] == "external_test" and r["source"] == six)),
        "outside healthy leaves (Zenodo 17011709)": ("known", jobs(lambda r: r["source"] == zen and r["label"] == "healthy")),
        "outside diseased leaves, disease not named (Zenodo 17011709)": ("names", jobs(lambda r: r["source"] == zen and r["label"] != "healthy")),
        "unknown disease, without rosette": ("stranger", jobs(lambda r: r["split"] == "unknown_test" and r["label"] != "rosette_virus")),
        "rosette": ("names", jobs(lambda r: r["label"] == "rosette_virus")),
        "two conditions on one leaf": ("names", jobs(lambda r: r["split"] == "two_condition_test")),
        "wrong crop chosen, familiar sources": ("stranger", jobs(lambda r: r["split"] == "test_seen_source", other)),
        "wrong crop chosen, new sources": ("stranger", jobs(new, other)),
        "leaf of another crop, species in V3 training": ("stranger", jobs(lambda r: r["split"] == "other_crop_test" and "wheat" not in r["source"], both)),
        "leaf of another crop, wheat (never trained)": ("stranger", jobs(lambda r: r["split"] == "other_crop_test" and "wheat" in r["source"], both)),
        "no crop leaf": ("stranger", jobs(lambda r: r["split"] == "non_leaf_test", both))}


def main(experiments):
    rows, photos, photos_v3 = test_rows(), np.load(FILE, mmap_mode="r"), np.load(FILE_V3, mmap_mode="r")  # each family gets its own input step
    assert len(rows) == len(photos) == len(photos_v3)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    with open(os.path.join(ds.ROOT, "ai-service", "model_registry.json"), encoding="utf-8") as f:
        registry = json.load(f)["models"]
    sets = make_sets(rows)
    old_val = [i for i, r in enumerate(rows) if r["split"] == "val" and r["in_x0_x1"] == "1"]
    all_val = [i for i, r in enumerate(rows) if r["split"] == "val"]
    z1 = {}
    for crop in CROPS:
        model, names, _ = load_model(os.path.join(ds.ROOT, "ml", "models", registry[crop]["checkpoint"]), device)
        assert names == registry[crop]["class_names"]
        z1[crop] = run(model, photos, device)
    systems = {"V1 as released": (V1(registry), z1, None)}
    fair = V1(registry)
    tune(fair, z1, rows, old_val)
    systems["V1 with limits set like V3"] = (fair, z1, None)
    models, tuning = {}, {}
    joint = [f"cotton/{c}" for c in COTTON] + [f"groundnut/{c}" for c in GROUNDNUT] + ["other_crop"]
    for x in experiments:
        model, names, _ = load_model(os.path.join(ds.HERE, "checkpoints", f"v3_{x.lower()}_best.pt"), device)
        assert names == joint
        z, system, pick = {"joint": run(model, photos_v3, device)}, V3(), all_val if x == "X2" else old_val
        y = np.array([17 if rows[i]["label"] == "other_crop" else joint.index(f"{rows[i]['crop']}/{rows[i]['label']}") for i in pick])
        system.t = fit_temperature(z["joint"][pick], y)
        tune(system, z, rows, pick)
        shared = np.array([joint.index(f"{rows[i]['crop']}/{rows[i]['label']}") if rows[i]["label"] != "other_crop" else 17 for i in old_val])
        f1 = precision_recall_fscore_support(shared, z["joint"][old_val].argmax(1), average="macro", zero_division=0)[2]
        tuning[x] = {"macro_f1_on_shared_tuning_photos": round(float(f1), 4), "temperature": system.t}
        systems[f"V3 {x}"], models[x] = (system, z, None), model
    report = {"limits": {n: {"temperature": s.t, "limits": s.limits} for n, (s, _, _) in systems.items()}, "tuning": tuning, "systems": {}, "same_coverage": {},
              "difference_to_v1_released": {}}
    flags = {}
    for n, (s, z, _) in systems.items():
        report["systems"][n], flags[n] = measure(s, z, rows, sets)
    base = flags["V1 as released"]
    index = {f"{name} | asked as {c}": [i for i, cc in jobs if cc == c] for name, (_, jobs) in sets.items() for c in CROPS}
    for n in list(systems)[1:]:
        report["difference_to_v1_released"][n] = {
            k: {"wrong_names_share_difference": round(float(v.mean() - base[k].mean()), 4),
                "interval_95": interval(v, base[k], [rows[i]["source_group"] for i in index[k]])}
            for k, v in flags[n].items() if "#" not in k}
    # Without any limit: does the model put right answers above strangers and above its own mistakes? Same share of answers for every model.
    for crop in CROPS:
        known = [i for name in ("Kenya and Pakistan holdout", "outside source 6hm6pc3y43") for i, c in sets[name][1] if c == crop]
        strange = [i for i, c in sets["unknown disease, without rosette"][1] + sets["wrong crop chosen, new sources"][1] if c == crop]
        for n, (s, z, _) in systems.items():
            q = s.scores(z, crop)
            y = np.array([s.names[crop].index(rows[i]["label"]) for i in known])
            right, rank = q["pred"][known] == y, q["rank"]
            order = np.argsort(-rank[known])
            report["same_coverage"][f"{n} | {crop}"] = {
                "known_photos": len(known), **{f"wrong_among_the_surest_{int(c * 100)}_percent": round(float((~right[order[:int(np.ceil(c * len(known)))]]).mean()), 4)
                                               for c in (0.25, 0.5, 0.75, 1.0)},
                "auroc_known_against_strangers": round(float(roc_auc_score([1] * len(known) + [0] * len(strange), np.r_[rank[known], rank[strange]])), 4)}
    # Damaged copies of new-source photos: dark, and strongly blurred
    pick = np.array([i for i, r in enumerate(rows) if r["split"] == "holdout_new_source" or (r["split"] == "external_test" and "6hm6" in r["source"])])
    part, part_v3, few = np.array(photos[pick]), np.array(photos_v3[pick]), [rows[i] for i in pick]
    v1_models = {c: load_model(os.path.join(ds.ROOT, "ml", "models", registry[c]["checkpoint"]), device)[0] for c in CROPS}
    report["damaged_photos"] = {}
    for damage in (None, "dark", "blur"):
        zs = {"V1": {c: run(m, part, device, damage) for c, m in v1_models.items()}, **{x: {"joint": run(m, part_v3, device, damage)} for x, m in models.items()}}
        for n, (s, _, _) in systems.items():
            total = Counter()
            for crop in CROPS:
                k = [i for i, r in enumerate(few) if r["crop"] == crop]
                q = {a: b[k] for a, b in s.scores(zs[n[3:]] if n.startswith("V3") else zs["V1"], crop).items()}
                ok, y = s.accept(q, crop), np.array([s.names[crop].index(few[i]["label"]) for i in k])
                total.update(photos=len(k), right=int((q["pred"] == y).sum()), accepted_right=int((ok & (q["pred"] == y)).sum()),
                             accepted_wrong=int((ok & (q["pred"] != y)).sum()))
            report["damaged_photos"][f"{n} | {damage or 'unchanged'}"] = dict(total)
    with open(os.path.join(RESULTS, "evaluation.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1)
    show(report)


def show(report):
    print(json.dumps(report["limits"]), json.dumps(report["tuning"]), sep="\n")
    names = list(report["systems"])
    for key in report["systems"][names[0]]:
        print(f"\n## {key}")
        for n in names:
            r = report["systems"][n][key]
            if "accuracy" in r:
                print(f"{n:28} n {r['photos']:4} acc {r['accuracy']:.3f} F1 {r['macro_f1']:.3f} accepted {r['accepted']:4} right {r['accepted_right']:4} "
                      f"wrong {r['accepted_wrong']:3} risk {r['selective_risk']} healthy>sick {r['healthy_named_as_disease_accepted']} "
                      f"sick>healthy {r['disease_named_as_healthy_accepted']} ece {r['ece']}")
            else:
                print(f"{n:28} n {r['photos']:4} {'wrong names ' + str(r['accepted_wrong']) if 'accepted_wrong' in r else 'held back ' + str(r['held_back'])} {r['names_given']}")
    print(json.dumps(report["same_coverage"], indent=0), json.dumps(report["damaged_photos"], indent=0), sep="\n")


if __name__ == "__main__":
    main(sys.argv[1:] or ["X0", "X1", "X2"])

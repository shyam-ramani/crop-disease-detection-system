"""Compare preprocessing, reasons for held-back results, limits and crop-check options on the scores saved by collect.py.

    ml\\.venv\\Scripts\\python.exe -m ml.experiments.e9_prediction_quality.analyse <folder of collect.py> [result file]

Every rule that needs tuning gets its limit from the tuning photos only. Nothing is changed in the service.
"""

import json
import math
import os
import sys

import numpy as np

from ml.experiments.e8_advanced_analysis.photos import CROPS, ROOT

WAYS = ("live", "as in training", "centre crop")
LIMIT, UNVERIFIED = 0.70, ("groundnut", "rosette_virus")


def softmax(z):
    e = np.exp(z - z.max(1, keepdims=True))
    return e / e.sum(1, keepdims=True)


def interval(k, n):
    """Wilson 95 % interval in percent."""
    if not n:
        return None
    p, z = k / n, 1.96
    mid, half = (p + z * z / 2 / n) / (1 + z * z / n), z * np.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n)
    return [round(float(100 * (mid - half)), 1), round(float(100 * (mid + half)), 1)]


class Part:
    def __init__(self, folder, name):
        with open(os.path.join(folder, f"{name}.json"), encoding="utf-8") as f:
            self.info = json.load(f)
        self.data = dict(np.load(os.path.join(folder, f"{name}.npz")))
        self.group, self.crop, self.label, self.path = (np.array(c, dtype=object) for c in zip(*self.info["items"]))

    def scores(self, crop, way="live", temperature=None):
        return softmax(self.data[f"logits_{crop}"][:, WAYS.index(way)].astype(np.float64) / (temperature or self.info["temperature"][crop]))


def answers(part, crop, quality, way="live", limit=LIMIT):
    """The same rules as ai-service/app/core/decision.py: top class, its confidence, the reason for holding back or 'named'."""
    p = np.round(part.scores(crop, way), 4)
    top = np.sort(p, 1)[:, ::-1]
    names = np.array(part.info["classes"][crop], dtype=object)[p.argmax(1)]
    bad = (part.data["quality"][:, 0] < quality["blur_min_by_crop"][crop]) | (part.data["quality"][:, 1] < quality["luma_min"]) | (part.data["quality"][:, 1] > quality["luma_max"])
    low = top[:, 0] < limit
    why = np.where(low & (top[:, 0] + top[:, 1] >= LIMIT), "two classes share", np.where(low, "nothing clear", np.where(bad, "photo quality", "named"))).astype(object)
    if crop == UNVERIFIED[0]:
        why[names == UNVERIFIED[1]] = "unverified class"
    return names, top[:, 0], why


def ece(conf, right, bins=10):
    where = np.minimum((conf * bins).astype(int), bins - 1)
    return round(100 * float(sum(abs(conf[where == b].mean() - right[where == b].mean()) * (where == b).mean() for b in range(bins) if (where == b).any())), 1)


def nearest(train, part, crop, k=10):
    """Mean likeness (cosine) to the k most similar training photos of the chosen crop, in V1's own picture features."""
    unit = lambda a: a.astype(np.float32) / np.linalg.norm(a.astype(np.float32), axis=1, keepdims=True)  # noqa: E731
    known = unit(train.data[f"emb_{crop}"][train.crop == crop])
    return np.sort(unit(part.data[f"emb_{crop}"]) @ known.T, 1)[:, -k:].mean(1)


def main(folder, out=None):
    parts = {n: Part(folder, n) for n in ("val", "test", "new", "strange", "train")}
    with open(os.path.join(ROOT, "ml", "experiments", "e5b2", "inference_artifacts", "configs", "quality_gate_e5b1_config.json"), encoding="utf-8") as f:
        quality = json.load(f)
    # (name, part, mask, chosen crop, can a name be right?)
    sets = []
    for c, o in (CROPS, CROPS[::-1]):
        t, n, s = parts["test"], parts["new"], parts["strange"]
        known, unknown = n.group == "new source, known disease", n.group == "new source, unknown disease"
        sets += [(f"{c}, known sources", "test", t.crop == c, c, True), (f"{c}, new source, known disease", "new", known & (n.crop == c), c, True),
                 (f"{c}, new source, unknown disease", "new", unknown & (n.crop == c), c, False),
                 (f"{o} leaf chosen as {c}, known sources", "test", t.crop == o, c, False), (f"{o} leaf chosen as {c}, new source", "new", n.crop == o, c, False)]
        sets += [(f"{g} chosen as {c}", "strange", s.group == g, c, False) for g in ("tomato", "other crops", "no crop leaf")]
    result = {"status": "MEASUREMENT_ONLY_NOTHING_CHANGED", "photos": {n: len(p.path) for n, p in parts.items()}}

    result["preprocessing"], result["held_back_reasons"], result["calibration"] = [], [], []
    for name, part, mask, c, can in sets:
        p, row = parts[part], {"photos_of": name, "photos": int(mask.sum())}
        base = answers(p, c, quality)
        for way in WAYS:
            names, conf, why = answers(p, c, quality, way)
            named, right = (why == "named")[mask], can & (names == p.label)[mask]  # with the wrong crop chosen, no name can be right
            row[way] = {"right_class": int(right.sum()) if can else None, "named_right": int((named & right).sum()), "named_wrong": int((named & ~right).sum()),
                        "held_back": int((~named).sum()), "other_top_class_than_live": int((names != base[0])[mask].sum())}
        result["preprocessing"].append(row)
        names, conf, why = (a[mask] for a in base)
        right = can & (names == p.label[mask])
        result["held_back_reasons"].append({"photos_of": name, **{w: {"photos": int((why == w).sum()), "top_class_right": int(((why == w) & right).sum()) if can else None}
                                            for w in ("named", "two classes share", "nothing clear", "photo quality", "unverified class")}})
        if can:
            z = p.scores(c, temperature=1.0)[mask].max(1)
            result["calibration"].append({"photos_of": name, "photos": int(mask.sum()), "right_percent": round(float(100 * right.mean()), 1), "mean_confidence": round(float(100 * conf.mean()), 1),
                                          "error_with_temperature": ece(conf, right), "error_without_temperature": ece(z, right),
                                          "named_90_or_more": int((conf >= .9).sum()), "of_these_right": int((right & (conf >= .9)).sum())})

    # Paired: photos that only one of the two ways gets right, and an exact sign test. Also on the tuning photos and per source.
    result["preprocessing_paired"] = []
    for n in ("val", "test", "new"):
        p = parts[n]
        source = np.array(["/".join(x.replace("\\", "/").split("/")[3:5]) for x in p.path], dtype=object)
        for c in CROPS:
            for s in sorted(set(source[(p.crop == c) & (p.label != None)])):  # noqa: E711
                mask = (p.crop == c) & (source == s) & (p.label != None)  # noqa: E711
                (a, _, wa), (b, _, wb) = (answers(p, c, quality, w) for w in WAYS[:2])
                ra, rb = (a == p.label)[mask], (b == p.label)[mask]
                gained, lost = int((~ra & rb).sum()), int((ra & ~rb).sum())
                tail = sum(math.comb(gained + lost, i) for i in range(min(gained, lost) + 1)) / 2 ** (gained + lost)
                result["preprocessing_paired"].append({"photos_of": f"{c}, {n}, {s}", "photos": int(mask.sum()), "right_live": int(ra.sum()), "right_as_in_training": int(rb.sum()),
                                                       "gained": gained, "lost": lost, "p_value": round(min(1.0, 2 * tail), 4),
                                                       "named_wrong_live": int(((wa == "named")[mask] & ~ra).sum()), "named_wrong_as_in_training": int(((wb == "named")[mask] & ~rb).sum())})

    result["limits"] = []
    for limit in (0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99):
        row = {"limit": limit}
        for name, part, mask, c, can in sets:
            names, _, why = (a[mask] for a in answers(parts[part], c, quality, limit=limit))
            right = can & (names == parts[part].label[mask])
            row[name] = [int(((why == "named") & right).sum()), int(((why == "named") & ~right).sum()), int(mask.sum())]
        result["limits"].append(row)

    gate_names, (tau, tau_margin) = parts["val"].info["gate_classes"], parts["val"].info["tau"]
    near = {(n, c): nearest(parts["train"], p, c) for n, p in parts.items() if n != "train" for c in CROPS}
    floor = {(c, s): float(np.quantile(near["val", c][parts["val"].crop == c], s)) for c in CROPS for s in (0.01, 0.05)}

    def passes(rule, part, c):
        p, other = parts[part], CROPS[1 - CROPS.index(c)]
        g, order = p.data["gate"], np.sort(p.data["gate"], 1)
        seen = np.array(gate_names, dtype=object)[g.argmax(1)]
        sure = (order[:, -1] >= tau) & (order[:, -1] - order[:, -2] >= tau_margin)
        return {"today": np.ones(len(g), bool), "old crop check must confirm the crop": sure & (seen == f"{c}_leaf"),
                "old crop check may only object": ~(sure & (seen != f"{c}_leaf")), "old crop check may object at 0.99": ~((order[:, -1] >= .99) & (seen != f"{c}_leaf")),
                "like the training photos, 1 % lost": near[part, c] >= floor[c, 0.01], "like the training photos, 5 % lost": near[part, c] >= floor[c, 0.05],
                "other model must be less sure": answers(p, other, quality)[1] < answers(p, c, quality)[1]}[rule]

    result["crop_options"] = []
    for rule in ("today", "old crop check must confirm the crop", "old crop check may only object", "old crop check may object at 0.99",
                 "like the training photos, 1 % lost", "like the training photos, 5 % lost", "other model must be less sure"):
        row = {"rule": rule}
        for name, part, mask, c, can in sets:
            names, _, why = (a[mask] for a in answers(parts[part], c, quality))
            ok, right = passes(rule, part, c)[mask], can & (names == parts[part].label[mask])
            row[name] = {"photos": int(mask.sum()), "crop_refused": int((~ok).sum()), "refused_interval": interval(int((~ok).sum()), int(mask.sum())),
                         "named_right": int(((why == "named") & ok & right).sum()), "named_wrong": int(((why == "named") & ok & ~right).sum())}
        result["crop_options"].append(row)

    if out:
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            json.dump(result, f, indent=1)
            f.write("\n")
    return result


if __name__ == "__main__":
    r = main(*sys.argv[1:3])
    for row in r["preprocessing"]:
        print(f"{row['photos_of']:48}{row['photos']:5} ", " | ".join(f"{w}: top {row[w]['right_class']} R{row[w]['named_right']} W{row[w]['named_wrong']} H{row[w]['held_back']} d{row[w]['other_top_class_than_live']}" for w in WAYS))
    print()
    print(*r["preprocessing_paired"], sep="\n")
    for row in r["held_back_reasons"]:
        print(f"{row['photos_of']:48}", {k: (v["photos"], v["top_class_right"]) for k, v in row.items() if k != "photos_of"})
    print(*r["calibration"], sep="\n")
    for row in r["limits"]:
        print(row)
    for row in r["crop_options"]:
        print("\n#", row["rule"])
        for k, v in row.items():
            if k != "rule":
                print(f"   {k:48} refused {v['crop_refused']}/{v['photos']} {v['refused_interval']} R{v['named_right']} W{v['named_wrong']}")

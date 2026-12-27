"""What V1 or V2 did on confirmed photos: for each class, for each condition of the photo, and with intervals that respect farms.

The program reports. It has no limit for "good enough"; limits belong to the approval gates and must be agreed before the test.
"""

from collections import Counter

import numpy as np

from ml.evaluation.evaluate_photo_set import SMALL_PLACES, interval
from ml.field_validation.analysis.cases import CLASS_MAP
from ml.field_validation.analysis.statistics import cluster_interval
from ml.pipeline.common import PipelineError

HIGH_CONFIDENCE = 0.90  # the reporting limit of Phase 8. Nobody has shown that it is the right one.
SUBGROUPS = ("device", "lighting", "background", "growth_stage", "severity", "district", "month")


def share(cases: list, hit) -> dict:
    """k of n with a 95% interval. One farm says nothing about other farms, so it gets no interval."""
    if not cases:
        return {"result": "NOT_MEASURED"}
    hits, farms = [bool(hit(c)) for c in cases], [c["farm_group"] for c in cases]
    out = {"k": sum(hits), "n": len(hits), "farm_groups": len(set(farms)), "share": round(sum(hits) / len(hits), 4), "interval_95": None}
    if out["farm_groups"] < 2:
        return {**out, "note": "ONE_FARM_GROUP_ONLY"}
    out["interval_95"], out["worth_independent_photos"] = interval(hits, farms)
    return out if out["farm_groups"] >= SMALL_PLACES else {**out, "note": "FEW_FARM_GROUPS"}


def calibration(cases: list, bins: int = 10) -> dict:
    """Does the stated confidence of the first answer fit the results? `brier` is that of this one answer, not of all classes."""
    if not cases:
        return {"result": "NOT_MEASURED"}
    top, right = np.array([c["confidence"] for c in cases]), np.array([c["right"] for c in cases], dtype=float)
    place = np.minimum((top * bins).astype(int), bins - 1)

    def ece(k=slice(None)):
        t, r, b = top[k], right[k], place[k]
        return float(sum((b == i).mean() * abs(t[b == i].mean() - r[b == i].mean()) for i in set(b.tolist())))
    return {"photos": len(cases), "ece": round(ece(), 4), "ece_interval_95": cluster_interval(ece, [c["farm_group"] for c in cases], 500), "brier": round(float(((top - right) ** 2).mean()), 4),
            "bins": [{"from": round(i / bins, 2), "photos": int((place == i).sum()), "mean_confidence": round(float(top[place == i].mean()), 4),
                      "share_right": round(float(right[place == i].mean()), 4)} for i in range(bins) if (place == i).any()]}


def evaluate(cases: list, crop: str, draws: int = 1000) -> dict:
    """Results for photos of `crop` that were asked for this crop. Other photos belong to scenarios.py."""
    from ml.pipeline import evaluation  # torch is slow to load, so only now

    mine = [c for c in cases if c["crop"] == c["asked_crop"] == crop]
    judged = [c for c in mine if not c["not_judged"]]
    if not judged:
        raise PipelineError("no_test_photos", f"No photo of {crop} has a confirmed label that the model can be judged on.")
    if len({c["photo_id"] for c in mine}) != len(mine):
        raise PipelineError("photo_twice", "A photo is in the list twice.")
    answered = [c for c in judged if c["label"]]
    names = list(CLASS_MAP[crop])
    out = {"crop": crop, "photos": len(mine), "judged": len(judged), "not_judged": dict(Counter(c["not_judged"] for c in mine if c["not_judged"])),
           "plants": len({c["plant_id"] for c in judged}), "farm_groups": len({c["farm_group"] for c in judged}), "districts": len({c["district"] for c in judged}),
           "months": len({c["month"] for c in judged}), "refused": len(judged) - len(answered), "first_answer": {"result": "NOT_MEASURED"}}
    if answered:  # a right answer with the combined class is counted for the true class, and listed below
        y, pred = [names.index(c["truth"]) for c in answered], [names.index(c["truth"] if c["right"] else c["label"]) for c in answered]
        out["first_answer"] = evaluation.classification(np.eye(len(names))[pred], y, names, {**evaluation.DEFAULTS, "top_k": 1, "bootstrap": draws}, [c["farm_group"] for c in answered])
        out["first_answer"]["right_with_combined_class"] = sum(c["right"] and c["label"] != c["truth"] for c in answered)
    shown = [c for c in judged if c["shown"]]
    out["what_people_see"] = {
        "right_name": share(judged, lambda c: c["shown"] and c["right"]), "wrong_name": share(judged, lambda c: c["shown"] and not c["right"]),
        "no_name": share(judged, lambda c: not c["shown"]), "wrong_among_shown": share(shown, lambda c: not c["right"]),
        "sick_shown_as_healthy": share([c for c in judged if c["truth"] != "healthy"], lambda c: c["shown"] and c["label"] == "healthy"),
        "healthy_shown_as_sick": share([c for c in judged if c["truth"] == "healthy"], lambda c: c["shown"] and c["label"] != "healthy")}
    unsure, k = [c for c in mine if c["not_judged"] == "LABEL_NOT_VERIFIED"], out["what_people_see"]["right_name"]["k"]
    n = len(judged) + len(unsure)
    out["right_name_if_unconfirmed_photos_counted"] = {"photos": len(unsure), "at_least": round(k / n, 4), "at_most": round((k + sum(c["shown"] for c in unsure)) / n, 4)}
    out["per_class"] = {name: {"right_name": share([c for c in judged if c["truth"] == name], lambda c: c["shown"] and c["right"]),
                               "wrong_name": share([c for c in judged if c["truth"] == name], lambda c: c["shown"] and not c["right"]),
                               "wrong_when_shown": share([c for c in shown if (c["truth"] if c["right"] else c["label"]) == name], lambda c: not c["right"])} for name in names}
    out["calibration"] = calibration(answered)
    wrong, right = [c for c in answered if not c["right"]], [c for c in answered if c["right"]]
    out["limit_of_the_service"] = {"wrong_but_shown": share(wrong, lambda c: c["shown"]), "right_but_held_back": share(right, lambda c: not c["shown"])}
    sure = sorted((c for c in wrong if c["confidence"] >= HIGH_CONFIDENCE), key=lambda c: -c["confidence"])
    out["confident_errors"] = {"limit": HIGH_CONFIDENCE, **share(answered, lambda c: not c["right"] and c["confidence"] >= HIGH_CONFIDENCE),
                               "list": [{k: c[k] for k in ("photo_id", "truth", "label", "confidence", "shown")} for c in sure]}
    out["subgroups"] = {column: {v: share([c for c in judged if c[column] == v], lambda c: c["shown"] and c["right"]) for v in sorted({c[column] for c in judged})} for column in SUBGROUPS}
    out["limits"] = limits(judged, names)
    return out


def limits(judged: list, names: list) -> list:
    """What this sample cannot show, whatever its numbers are."""
    farms, missing = {c["farm_group"] for c in judged}, [n for n in names if n not in {c["truth"] for c in judged}]
    checks = ((len(farms) == 1, "All photos come from one farm group. This says nothing about other farms."),
              (1 < len(farms) < SMALL_PLACES, f"Only {len(farms)} farm groups: the numbers are shown, but they allow no conclusion."),
              (len({c["district"] for c in judged}) == 1, "One district only. This is not a result for Gujarat."),
              (len({c["month"][:4] for c in judged}) == 1, "One year only. Other seasons may differ."),
              (bool(missing), f"No photos of: {', '.join(missing)}."))
    return [text for there, text in checks if there]

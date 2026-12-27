"""Agreement between reviewers, two models on the same photos, and several tests at once.

Photos of one farm are alike, so intervals draw whole farms again and tests swap whole farms.
Formulas and limits: docs/agricultural-validation/phase-9-gujarat-field-validation/09_STATISTICAL_ANALYSIS_PLAN.md
"""

from collections import Counter, defaultdict

import numpy as np
from scipy.stats import binomtest

from ml.experiments.e6_field_collection.expert_review import kappa
from ml.pipeline.common import PipelineError

DRAWS = 2000


def krippendorff_alpha(units: list):
    """Agreement of any number of reviewers on plain labels. A unit with one label adds nothing. None if it cannot be measured."""
    units = [u for u in units if len(u) > 1]
    total, n = Counter(x for u in units for x in u), sum(len(u) for u in units)
    if n < 2:
        return None
    seen = sum(sum(c * (len(u) - c) for c in Counter(u).values()) / (len(u) - 1) for u in units) / n
    expected = sum(c * (n - c) for c in total.values()) / (n * (n - 1))
    return round(1 - seen / expected, 3) if expected else None


def _by_group(groups: list) -> list:
    members = defaultdict(list)
    for i, g in enumerate(groups):
        members[g].append(i)
    return [np.array(v) for v in members.values()]


def cluster_interval(measure, groups: list, draws: int = DRAWS, seed: int = 0):
    """95% interval of `measure(indices)` when whole groups are drawn again. None with one group, or if too many draws give no value."""
    members = _by_group(groups)
    if len(members) < 2:
        return None
    rng, values = np.random.default_rng(seed), []
    for _ in range(draws):
        values.append(measure(np.concatenate([members[j] for j in rng.integers(0, len(members), len(members))])))
    values = [v for v in values if v is not None]
    return None if len(values) < 0.95 * draws else [round(float(v), 4) for v in np.percentile(values, [2.5, 97.5])]


def two_reviewers(pairs: list, farms: list) -> dict:
    return {"pairs": len(pairs), "farm_groups": len(set(farms)), "same_answer": round(sum(a == b for a, b in pairs) / len(pairs), 4) if pairs else None,
            "cohen_kappa": kappa(pairs), "kappa_interval_95": cluster_interval(lambda k: kappa([pairs[i] for i in k]), farms) if pairs else None}


def mcnemar(only_a: int, only_b: int) -> float:
    """Exact two-sided McNemar test. It treats every photo as independent, so it fits only one photo from each farm."""
    return round(float(binomtest(only_a, only_a + only_b, 0.5).pvalue), 4) if only_a + only_b else 1.0


def compare_paired(right_a: list, right_b: list, farms: list, seed: int = 0) -> dict:
    """Two models on the same photos. The interval and `farm_test_p` respect farms; `mcnemar_p` does not and is shown for comparison only."""
    if not len(right_a) == len(right_b) == len(farms) or not len(farms):
        raise PipelineError("not_paired", "Both models need a result for the same photos.")
    a, b = np.asarray(right_a, dtype=bool), np.asarray(right_b, dtype=bool)
    step, members = a.astype(int) - b.astype(int), _by_group(farms)
    per_farm = np.array([step[m].sum() for m in members])
    if len(per_farm) <= 14:  # every way of swapping the two models within farms
        signs = 1 - 2 * ((np.arange(2 ** len(per_farm))[:, None] >> np.arange(len(per_farm))) & 1)
        p = float((abs(signs @ per_farm) >= abs(per_farm.sum())).mean())
    else:
        signs = np.random.default_rng(seed).choice([-1, 1], (10_000, len(per_farm)))
        p = float((1 + (abs(signs @ per_farm) >= abs(per_farm.sum())).sum()) / 10_001)
    return {"photos": len(a), "farm_groups": len(members), "share_right_a": round(float(a.mean()), 4), "share_right_b": round(float(b.mean()), 4),
            "only_a_right": int((a & ~b).sum()), "only_b_right": int((~a & b).sum()), "difference": round(float(step.mean()), 4),
            "difference_interval_95": cluster_interval(lambda k: float(step[k].mean()), farms, seed=seed),
            "farm_test_p": round(p, 4) if len(members) > 1 else None, "mcnemar_p": mcnemar(int((a & ~b).sum()), int((~a & b).sum()))}


def compare_models(cases_a: list, cases_b: list) -> dict:
    """The names that people would see from two models on the same confirmed photos: all photos, and each class with Holm-corrected p-values."""
    a, b = ({c["photo_id"]: c for c in cases if c["crop"] == c["asked_crop"] and not c["not_judged"]} for cases in (cases_a, cases_b))
    if set(a) != set(b):
        raise PipelineError("not_paired", "Both models need a result for the same photos.")
    good = lambda c: c["shown"] and c["right"]  # noqa: E731
    pair = lambda ids: compare_paired([good(a[i]) for i in ids], [good(b[i]) for i in ids], [a[i]["farm_group"] for i in ids])  # noqa: E731
    classes = {name: pair(sorted(i for i in a if f"{a[i]['crop']}/{a[i]['truth']}" == name)) for name in sorted({f"{c['crop']}/{c['truth']}" for c in a.values()})}
    fixed = holm({name: r["farm_test_p"] for name, r in classes.items() if r["farm_test_p"] is not None})
    return {"all_photos": pair(sorted(a)), "classes": {name: {**r, "farm_test_p_corrected": fixed.get(name)} for name, r in classes.items()}}


def holm(p_values: dict) -> dict:
    """Corrected p-values when several questions are asked of the same data."""
    out, largest, n = {}, 0.0, len(p_values)
    for i, (name, p) in enumerate(sorted(p_values.items(), key=lambda x: x[1])):
        largest = max(largest, min(1.0, p * (n - i)))
        out[name] = round(largest, 4)
    return out

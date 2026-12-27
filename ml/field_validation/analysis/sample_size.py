"""How many plants and farms would a question need? The program has no numbers of its own: every assumption is typed in with its source.

The answer is a plan to discuss, not a standard. It is worked out with the same interval that the results get later.
"""

import math

from scipy.stats import beta, norm

from ml.pipeline.common import PipelineError

NEEDED = ("expected_share", "half_width", "likeness", "plants_per_farm")
POWER = ("share_now", "power", "error_rate")  # all three or none: is the share really better than a fixed value?
OPTIONAL = ("prevalence", "statements", "reviews_per_plant", "reviews_per_day")


def half_width(p: float, n: float, confidence: float = 0.95) -> float:
    """Half the width of the exact (Clopper-Pearson) interval that n independent plants would give."""
    k, a = p * n, (1 - confidence) / 2
    low, high = 0.0 if k <= 0 else beta.ppf(a, k, n - k + 1), 1.0 if k >= n else beta.ppf(1 - a, k + 1, n - k)
    return float(high - low) / 2


def _smallest(fits, top: int = 10_000_000) -> int:
    low, high = 1, 1
    while not fits(high):
        low, high = high, high * 2
        if high > top:
            raise PipelineError("no_answer", "These assumptions need more than ten million plants.")
    while low < high:
        middle = (low + high) // 2
        low, high = (low, middle) if fits(middle) else (middle + 1, high)
    return high


def for_difference(share_now: float, share_hoped: float, power: float, error_rate: float) -> int:
    """Independent plants needed to show that a share is above a fixed value, if it really is `share_hoped` (one-sided, normal approximation)."""
    z = norm.ppf(1 - error_rate) * math.sqrt(share_now * (1 - share_now)) + norm.ppf(power) * math.sqrt(share_hoped * (1 - share_hoped))
    return math.ceil((z / (share_hoped - share_now)) ** 2)


def plan(assumptions: dict, confidence: float = 0.95) -> dict:
    """Plants and farms for one share, such as the recall of one class. Each assumption is {"value": ..., "source": "where it comes from"}.

    expected_share, half_width   the share we expect, and how far the interval may reach to each side
    likeness, plants_per_farm    intraclass correlation (0: plants of one farm are no more alike than others, 1: all the same)
    share_now, power, error_rate optional: also show that the share is above a fixed value
    prevalence                   optional: share of inspected plants that show the condition
    statements                   optional: number of classes, regions or seasons that each get their own statement
    reviews_per_plant, reviews_per_day   optional: work of the experts
    """
    some_power = [k for k in POWER if k in assumptions]
    missing = [k for k in (*NEEDED, *(POWER if some_power else ())) if k not in assumptions] + [k for k, v in assumptions.items() if not str(v.get("source") or "").strip()]
    unknown = sorted(set(assumptions) - {*NEEDED, *POWER, *OPTIONAL})
    if missing or unknown:
        raise PipelineError("assumption_missing", f"Needed with a value and a source: {missing}. Unknown: {unknown}. There are no default values.")
    v = {k: a["value"] for k, a in assumptions.items()}
    between = lambda k, low, high: low < v.get(k, (low + high) / 2) < high  # noqa: E731
    whole = all(type(v.get(k, 1)) is int and v.get(k, 1) >= 1 for k in ("statements", "reviews_per_plant", "plants_per_farm"))
    if not (between("expected_share", 0, 1) and between("half_width", 0, 0.5) and 0 <= v["likeness"] <= 1 and 0 < v.get("prevalence", 1) <= 1 and v.get("reviews_per_day", 1) > 0 and whole
            and (not some_power or (0 < v["share_now"] < v["expected_share"] and between("power", 0.5, 1) and between("error_rate", 0, 0.5)))):
        raise PipelineError("invalid_assumption", "A value is not possible. Shares lie between 0 and 1, the half width below 0.5, the expected share above share_now, and numbers of plants are whole.")
    precise = _smallest(lambda n: half_width(v["expected_share"], n, confidence) <= v["half_width"])
    better = for_difference(v["share_now"], v["expected_share"], v["power"], v["error_rate"]) if some_power else None
    effect = 1 + (v["plants_per_farm"] - 1) * v["likeness"]
    plants = math.ceil(round(max(precise, better or 0) * effect, 6))
    total = plants * v.get("statements", 1)
    out = {"status": "PROVISIONAL", "assumptions": assumptions, "confidence": confidence, "independent_plants_for_the_interval": precise, "independent_plants_for_the_difference": better,
           "design_effect": round(effect, 3), "plants": plants, "farm_groups": max(2, math.ceil(plants / v["plants_per_farm"])),
           "plants_to_inspect": math.ceil(round(plants / v["prevalence"], 6)) if "prevalence" in v else None, "plants_for_all_statements": total,
           "note": "One statement needs these plants of its own class or group, from this many unrelated farms. Plants that cannot be used come on top."}
    if "reviews_per_plant" in v:
        out["expert_reviews"] = total * v["reviews_per_plant"]
        out["expert_days"] = math.ceil(out["expert_reviews"] / v["reviews_per_day"]) if "reviews_per_day" in v else None
    return out

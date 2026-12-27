"""Could a signal that V1 already has separate wrong photos from real ones?

Reads the stored per-photo answers of the crop-check guard trial (git-ignored, on this computer only). It runs no
model, opens no photo and changes nothing. Prints totals only, no file names. Takes a few seconds.
Run from the repository root:  ml/.venv/Scripts/python.exe docs/ai-reliability/v1-risk-containment/calculations/containment_signals.py
"""

import csv
import glob
from collections import Counter, defaultdict

from scipy.stats import beta, rankdata

GENUINE_FAIR, GENUINE_SEEN, GENUINE_NEW = "A_independent", "B_seen_by_v1", "C_new_location"
UNKNOWN = "G_unknown_disease"
WRONG = ["D1_other_crop_known_source", "D2_other_crop_new_source", "E1_cross_crop_known_source", "E2_cross_crop_new_source"]
LIMITS = (0.70, 0.80, 0.90, 0.95, 0.99)
CROPS = ("cotton", "groundnut")


def share(k, n):
    lo = 0.0 if k == 0 else beta.ppf(0.025, k, n - k + 1)
    hi = 1.0 if k == n else beta.ppf(0.975, k + 1, n - k)
    return f"{k}/{n} = {100 * k / n:.1f}% ({100 * lo:.1f}-{100 * hi:.1f})"


def separation(real, wrong):
    """Chance that a random real photo has a higher confidence than a random wrong one. 0.5 is guessing."""
    ranks = rankdata(real + wrong)
    return (sum(ranks[:len(real)]) - len(real) * (len(real) + 1) / 2) / (len(real) * len(wrong))


rows = []
for path in glob.glob("ml/evaluation/staging_runs/guard-*/predictions.csv"):
    with open(path, encoding="utf-8") as f:
        rows += list(csv.DictReader(f))
assert len(rows) == 6262, "The stored trial results are missing or different."
rows = [r for r in rows if r["a_confidence"]]
for r in rows:
    r["c"] = float(r["a_confidence"])


def pick(groups, crop=None, truth=None):
    return [r for r in rows if r["group"] in groups and crop in (None, r["asked_crop"])]


print("1. Labels shown without a warning (ACCEPTED), by confidence limit")
for name, groups in [("real, fair", [GENUINE_FAIR]), ("real, new places", [GENUINE_NEW]), ("unknown disease", [UNKNOWN]),
                     *[(g, [g]) for g in WRONG]]:
    for crop in CROPS:
        part = pick(groups, crop)
        shown = [r for r in part if r["a_named"]]
        print(f"  {name:28} asked {crop:9} n={len(part):4}", {t: sum(r["c"] >= t for r in shown) for t in LIMITS})
print("  Real, new places: shown label agrees with the publisher, by limit",
      {t: Counter(r["a_judged"] for r in pick([GENUINE_NEW]) if r["a_named"] and r["c"] >= t) for t in LIMITS})

print("\n2. How well confidence separates real from wrong photos (0.5 = guessing, 1.0 = perfect)")
for crop in CROPS:
    for name, real in [("fair", GENUINE_FAIR), ("new places", GENUINE_NEW)]:
        for g in WRONG:
            print(f"  asked {crop:9} real {name:10} vs {g:28} {separation([r['c'] for r in pick([real], crop)], [r['c'] for r in pick([g], crop)]):.3f}")

print("\n3. Photos that only the quality or rosette rule held back (REVIEW_REQUIRED)")
for g in [GENUINE_FAIR, GENUINE_NEW, UNKNOWN, *WRONG]:
    part = pick([g])
    held = [r for r in part if r["a_status"] == "REVIEW_REQUIRED"]
    print(f"  {g:28}", share(len(held), len(part)), "of these confident:", sum(r["c"] >= 0.70 for r in held),
          "rosette label:", sum(r["a_label"] == "rosette_virus" for r in held))

print("\n4. Would the other crop's V1 model notice a wrong crop choice? (it is more confident than the asked one)")
by_photo = defaultdict(list)
for r in rows:
    by_photo[r["photo_id"]].append(r)
for name, groups in [("known sources, fair", {GENUINE_FAIR}), ("known sources, all", {GENUINE_FAIR, GENUINE_SEEN}),
                     ("new places", {GENUINE_NEW, UNKNOWN})]:
    for crop in CROPS:
        pairs = [(a, b) for v in by_photo.values() for a in v for b in v
                 if a["group"] in groups and a["asked_crop"] == crop and b["group"].startswith("E")]
        wrong_flag = sum(b["c"] > a["c"] for a, b in pairs)
        right_flag = sum(a["c"] > b["c"] for a, b in pairs)
        print(f"  {name:20} real {crop:9} right choice wrongly doubted {share(wrong_flag, len(pairs))}; "
              f"wrong choice noticed {share(right_flag, len(pairs))}")

print("\n5. Labels shown without a warning on wrong photos")
for crop in CROPS:
    shown = [r for r in pick(WRONG, crop) if r["a_named"]]
    print(f"  asked {crop}: {len(shown)} shown; healthy:", share(sum(r["a_named"] == "healthy" for r in shown), len(shown)),
          Counter(r["a_named"] for r in shown).most_common(5))

print("\n6. All wrong photos: status")
part = pick(WRONG)
print(" ", len(part), Counter(r["a_status"] for r in part), "shown", share(sum(bool(r["a_named"]) for r in part), len(part)))
print("\n7. The same wrong photos in the app of today, which reads only low_confidence")
quiet = [r for r in part if r["c"] >= 0.70 and r["a_label"] != "rosette_virus"]
print("  name shown, no warning:", share(len(quiet), len(part)), "| of these held back by the AI service for quality:",
      sum(r["a_status"] == "REVIEW_REQUIRED" for r in quiet), "| name shown with a warning:", len(part) - len(quiet))
print("\n8. Price of a higher limit: real SICK leaves that still get their label shown, and whether it agrees with the publisher")
for name, groups in [("fair", [GENUINE_FAIR]), ("all known", [GENUINE_FAIR, GENUINE_SEEN]), ("new places", [GENUINE_NEW])]:
    for crop in CROPS:
        sick = [r for r in pick(groups, crop) if r["true_label"] != "healthy"]
        print(f"  {name:10} {crop:9} sick={len(sick):3}",
              {t: (sum(bool(r["a_named"]) and r["c"] >= t for r in sick),
                   sum(bool(r["a_named"]) and r["c"] >= t and r["a_judged"] == "agrees" for r in sick)) for t in LIMITS})
print("  (shown, of these agreeing)")
real, wrong_rows = pick([GENUINE_FAIR]), pick(WRONG)
print("  All together, shown at each limit: real fair", {t: sum(bool(r["a_named"]) and r["c"] >= t for r in real) for t in LIMITS},
      "wrong photos", {t: sum(bool(r["a_named"]) and r["c"] >= t for r in wrong_rows) for t in LIMITS})

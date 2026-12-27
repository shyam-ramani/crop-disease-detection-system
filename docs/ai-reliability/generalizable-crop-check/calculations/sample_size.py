"""Sample-size numbers for 05_ACCEPTANCE_LIMITS_AND_SAMPLE_SIZE.md. Reads no photos and no models.

    ml\\.venv\\Scripts\\python.exe docs\\ai-reliability\\generalizable-crop-check\\calculations\\sample_size.py

Independent photos: exact (Clopper-Pearson) intervals. Photos in clusters (farms, places, photographers): simulated
beta-binomial data and a Korn-Graubard interval, whose design effect may not go below an assumed minimum.
"""
import numpy as np
from scipy.stats import beta, t

RUNS = 20000
rng = np.random.default_rng(1)


def exact(k, n):
    return (0.0 if k == 0 else beta.ppf(.025, k, n - k + 1)), (1.0 if k == n else beta.ppf(.975, k + 1, n - k))


def clusters(share, rho, count, size):
    """Successes per cluster. rho: how alike photos of one cluster are (0 = independent, 1 = all the same)."""
    s = 1 / rho - 1
    return rng.binomial(size, rng.beta(share * s, (1 - share) * s, (RUNS, count)))


def interval(x, size, min_rho):
    """Korn-Graubard 95% interval for equal clusters."""
    count, n = x.shape[1], x.shape[1] * size
    p = x.mean(1) / size
    simple = p * (1 - p) / n
    effect = np.where(simple > 0, (x / size).var(1, ddof=1) / count / np.maximum(simple, 1e-12), 0)
    effect = np.maximum(effect, 1 + (size - 1) * min_rho)
    n_eff = np.minimum(n / effect * (t.ppf(.975, n - 1) / t.ppf(.975, count - 1)) ** 2, n)
    k = p * n_eff
    low = np.where(k > 0, beta.ppf(.025, np.maximum(k, 1e-9), n_eff - k + 1), 0)
    high = np.where(p < 1, beta.ppf(.975, k + 1, np.maximum(n_eff - k, 1e-9)), 1)
    return p, low, high


def pass_accept(share, rho, count, size, point, lower):
    p, low, _ = interval(clusters(share, rho, count, size), size, .05)
    return round(float(((p >= point) & (low >= lower)).mean()), 2)


def pass_error(share, rho, count, size, point, upper):
    p, _, high = interval(clusters(share, rho, count, size), size, .02)
    return round(float(((p <= point) & (high <= upper)).mean()), 2)


if __name__ == "__main__":
    print("Exact interval when 95% are accepted:", {n: [round(100 * v, 1) for v in exact(round(.95 * n), n)] for n in (40, 100, 200, 300, 600)})
    print("Errors allowed -> photos needed, exact upper limit:")
    for upper in (.02, .03, .05):
        print(f"  {upper:.0%}", [next(n for n in range(1, 5000) if n > c and exact(c, n)[1] <= upper) for c in range(6)])
    print("No bad farm among K: share of bad farms may still be up to", {k: round(1 - .05 ** (1 / k), 2) for k in (5, 10, 20, 30, 59)})
    print("Main limit (>=95%, lower >=90%): chance to pass, by true acceptance / rho")
    cases = [(.98, .05), (.98, .1), (.97, .05), (.97, .1), (.97, .25), (.93, .1), (.90, .1)]
    for k, m in ((10, 10), (10, 30), (20, 10), (20, 15), (30, 10), (30, 20), (40, 10), (60, 10)):
        print(f"  {k} farms x {m}", {f"{p:.0%}/{r}": pass_accept(p, r, k, m, .95, .90) for p, r in cases})
    print("Group limit (>=90%, lower >=80%)")
    for k, m in ((5, 15), (8, 15), (10, 10), (10, 30), (15, 20), (30, 3), (30, 5), (30, 10)):
        print(f"  {k} x {m}", {f"{p:.0%}/{r}": pass_accept(p, r, k, m, .90, .80) for p, r in ((.97, .1), (.95, .1), (.80, .1))})
    print("Wrong acceptance, wrong crop (<=2%, upper <=5%)")
    for k, m in ((20, 10), (30, 10), (30, 20)):
        print(f"  {k} x {m}", {f"{p:.1%}": pass_error(p, .05, k, m, .02, .05) for p in (.005, .01, .02, .05, .08)})
    print("Wrong acceptance, other crops and non-plants (<=1.5%, upper <=3%)")
    for k, m in ((30, 10), (30, 20), (60, 10), (60, 15)):
        print(f"  {k} x {m}", {f"{p:.1%}": pass_error(p, .02, k, m, .015, .03) for p in (.002, .005, .01, .03, .05)})
    print("Interval covers the true value (97%, rho 0.1):", {f"{k}x{m}": round(float((lambda i: ((i[1] <= .97) & (i[2] >= .97)).mean())(interval(clusters(.97, .1, k, m), m, .05))), 3) for k, m in ((10, 10), (30, 10), (60, 10))})

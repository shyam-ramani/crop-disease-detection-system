"""Step 2: which score notices photos that V1 does not know? Compares five. No model is trained.

    ml\\.venv\\Scripts\\python.exe ml\\experiments\\e8_advanced_analysis\\compare_familiarity.py <cache.npz>

Limit of each score: 95 of 100 tuning photos stay above it. The plan was "closeness to class centre". Energy was chosen AFTER this
comparison, because it was better for groundnut and needs no stored data. The new-source photos were already used in earlier
reports. So these numbers support the choice, but they are no independent proof.
"""

import json
import os
import sys

import numpy as np
from sklearn.metrics import roc_auc_score

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from ml.experiments.e8_advanced_analysis.photos import CROPS  # noqa: E402

KEPT = 95


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)


def main(cache):
    with np.load(cache) as f:
        d = {k: f[k] for k in f.files}
    report = []
    for crop in CROPS:
        here = d["crop"] == crop
        train, val = (here & (d["group"] == g) for g in ("train", "val"))
        x, y = d["embedding"][train].astype(np.float64), d["label"][train]
        centre, spread = x.mean(0), x.std(0) + 1e-6
        z = lambda mask: (d["embedding"][mask] - centre) / spread  # noqa: E731
        classes = sorted(set(y))
        means = unit(np.stack([((x[y == c] - centre) / spread).mean(0) for c in classes]))
        within = np.concatenate([(x[y == c] - centre) / spread - ((x[y == c] - centre) / spread).mean(0) for c in classes])
        cov = within.T @ within / len(within)
        whiten = np.linalg.cholesky(np.linalg.inv(0.9 * cov + 0.1 * np.eye(len(cov)) * np.trace(cov) / len(cov)))
        raw_means = np.stack([((x[y == c] - centre) / spread).mean(0) for c in classes])

        def distance(mask):
            v, centres = z(mask) @ whiten, raw_means @ whiten
            return -np.min([((v - m) ** 2).sum(1) for m in centres], axis=0)

        def confidence(mask):
            e = np.exp(d["logits"][mask] - d["logits"][mask].max(1, keepdims=True))
            return (e / e.sum(1, keepdims=True)).max(1)

        bank = unit(z(train)).astype(np.float32)
        scores = {
            "closeness to class centre": lambda m: (unit(z(m)) @ means.T).max(1),
            "distance with spread (Mahalanobis)": distance,
            "energy (used)": lambda m: np.logaddexp.reduce(d["logits"][m].astype(np.float64), axis=1),
            "V1's own confidence": confidence,
            "tenth nearest training photo": lambda m: np.sort(unit(z(m)).astype(np.float32) @ bank.T, axis=1)[:, -10],
        }
        same = here & (d["group"] == "same sources, unseen by V1 and ResNet18") | here & (d["group"] == "same sources, unseen by all three")
        for name, score in scores.items():
            limit = float(np.percentile(score(val), 100 - KEPT))
            row = {"crop": crop, "score": name, "limit": limit, "rejected": {"same sources (V1 test photos)": [int((score(same) < limit).sum()), int(same.sum())]},
                   "auroc_against_same_sources": {}}
            for group in sorted(set(map(str, d["group"][here])) - {"train", "val"}):
                if group.startswith("same sources"):
                    continue
                m = here & (d["group"] == group)
                s = score(m)
                row["rejected"][group] = [int((s < limit).sum()), int(m.sum())]
                row["auroc_against_same_sources"][group] = round(float(roc_auc_score(np.r_[np.ones(same.sum()), np.zeros(m.sum())], np.r_[score(same), s])), 3)
            report.append(row)
            print(crop, name, round(limit, 3), row["rejected"], row["auroc_against_same_sources"])
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "familiarity_results.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"kept_percent_of_tuning_photos": KEPT, "limit_status": "NOT_APPROVED", "results": report}, f, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])

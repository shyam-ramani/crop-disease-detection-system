"""In-process counters and timings in the Prometheus text format. Reset when the process restarts.

Label values come only from fixed sets (routes, crops, statuses, codes), never from user input.
"""

import threading
from collections import defaultdict
from typing import Dict, List, Tuple

_BUCKETS = (0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 15.0)
_HELP = {
    "ai_requests_total": "HTTP requests by route template and status code.",
    "ai_predictions_total": "Finished predictions, including rejections, by decision and model version.",
    "ai_recommendations_total": "Finished recommendation requests by crop and status.",
    "ai_environmental_assessments_total": "Finished environmental assessments by crop and data quality.",
    "ai_disease_risk_assessments_total": "Finished disease risk assessments by crop and status.",
    "ai_advisories_total": "Finished agricultural advisories by crop and status.",
    "ai_observation_comparisons_total": "Finished comparisons of two photos of a plant by crop and status.",
    "ai_crop_identity_shadow_total": "Research only: photos seen by the crop identity shadow, by selected crop, status and match.",
    "ai_crop_identity_shadow_dropped_total": "Research only: photos the crop identity shadow skipped because too many were waiting.",
    "ai_analysis_steps_missing_total": "Steps of the advanced analysis that failed or were not available.",
    "ai_errors_total": "Requests that ended with an error code.",
    "ai_inference_seconds": "Model time per prediction.",
    "ai_crop_identity_shadow_seconds": "Research only: background time of the crop identity shadow per photo.",
    "ai_analysis_step_seconds": "Time of each step of the advanced analysis.",
    "ai_request_seconds": "Total HTTP request time by route template.",
}

Key = Tuple[str, Tuple[Tuple[str, str], ...]]


class Metrics:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._counters: Dict[Key, int] = defaultdict(int)
        self._timings: Dict[Key, List[float]] = {}

    @staticmethod
    def _key(name: str, labels: Dict[str, object]) -> Key:
        return name, tuple(sorted((k, str(v)) for k, v in labels.items()))

    def count(self, name: str, **labels: object) -> None:
        with self._lock:
            self._counters[self._key(name, labels)] += 1

    def observe(self, name: str, seconds: float, **labels: object) -> None:
        with self._lock:
            row = self._timings.setdefault(self._key(name, labels), [0.0] * (len(_BUCKETS) + 2))
            for i, limit in enumerate(_BUCKETS):
                row[i] += seconds <= limit
            row[-2] += 1
            row[-1] += seconds

    def value(self, name: str, **labels: object) -> int:
        with self._lock:
            return self._counters.get(self._key(name, labels), 0)

    def reset(self) -> None:
        with self._lock:
            self._counters.clear()
            self._timings.clear()

    def render(self) -> str:
        def text(labels, extra=()):
            quoted = (v.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") for _, v in (*labels, *extra))
            pairs = ",".join(f'{k}="{v}"' for (k, _), v in zip((*labels, *extra), quoted))
            return f"{{{pairs}}}" if pairs else ""

        with self._lock:
            counters = sorted(self._counters.items())
            timings = sorted((k, list(v)) for k, v in self._timings.items())
        lines, seen = [], set()

        def header(name, kind):
            if name not in seen:
                seen.add(name)
                lines.extend((f"# HELP {name} {_HELP[name]}", f"# TYPE {name} {kind}"))

        for (name, labels), value in counters:
            header(name, "counter")
            lines.append(f"{name}{text(labels)} {value}")
        for (name, labels), row in timings:
            header(name, "histogram")
            for limit, value in zip((*_BUCKETS, "+Inf"), row):
                lines.append(f"{name}_bucket{text(labels, (('le', str(limit)),))} {int(value)}")
            lines.append(f"{name}_sum{text(labels)} {row[-1]:.6f}")
            lines.append(f"{name}_count{text(labels)} {int(row[-2])}")
        return "\n".join(lines) + "\n"


metrics = Metrics()

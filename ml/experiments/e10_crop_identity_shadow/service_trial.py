"""Send the same photos to the real service with the shadow off and on: does V1 answer the same, and what does the shadow cost?

    ai-service\\venv\\Scripts\\python.exe -m ml.experiments.e10_crop_identity_shadow.service_trial answers <folder> <part> <parts>
    ai-service\\venv\\Scripts\\python.exe -m ml.experiments.e10_crop_identity_shadow.service_trial cost    <folder>
    ai-service\\venv\\Scripts\\python.exe -m ml.experiments.e10_crop_identity_shadow.service_trial memory  <folder> <0 or 1: shadow>
    ai-service\\venv\\Scripts\\python.exe -m ml.experiments.e10_crop_identity_shadow.service_trial report  <folder> <parts>

<folder> holds the photo list of evaluate.py. The service runs inside this process with the real V1 weights on the processor. Run `cost`
alone: other work on the computer changes the times.
"""

import json
import os
import statistics
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from ml.experiments.e10_crop_identity_shadow.evaluate import CROPS, HERE, expected, outcome, share
from ml.experiments.e10_crop_identity_shadow.photos import FAMILIAR, UNSEEN, draw
from ml.v3_candidate.data_sources import ROOT, read_bytes

AI_SERVICE = os.path.join(ROOT, "ai-service")
RESULTS = os.path.join(HERE, "service_trial_results.json")
MAX_BYTES = 5 * 1024 * 1024  # the app refuses larger photos
PER_GROUP = 40
GROUPS = {
    "cotton, familiar": lambda p: (p["set"], p["truth"]) == (FAMILIAR, "COTTON"),
    "groundnut, familiar": lambda p: (p["set"], p["truth"]) == (FAMILIAR, "GROUNDNUT"),
    "tomato, familiar": lambda p: (p["set"], p["kind"]) == (FAMILIAR, "tomato"),
    "other plants, familiar": lambda p: (p["set"], p["kind"]) == (FAMILIAR, "other plants"),
    "no leaf, familiar": lambda p: (p["set"], p["truth"]) == (FAMILIAR, "NON_LEAF"),
    "cotton, unseen": lambda p: (p["set"], p["truth"], p["pooled"]) == (UNSEEN, "COTTON", True),
    "groundnut, unseen": lambda p: (p["set"], p["truth"]) == (UNSEEN, "GROUNDNUT"),
    "chilli, unseen": lambda p: (p["set"], p["kind"]) == (UNSEEN, "chilli"),
}


class Service:
    """The real app in this process. shadow(True) and shadow(False) switch between two states of the same running service."""

    def __init__(self, on=True):
        self.on = on

    def __enter__(self):
        os.environ.update(AI_DEVICE="cpu", ENABLE_CROP_IDENTITY_SHADOW=str(self.on).lower(), ENABLE_V2_RELIABILITY_PIPELINE="false", LOG_LEVEL="ERROR")
        sys.path[:0] = [AI_SERVICE, os.path.join(AI_SERVICE, "benchmarks")]
        from app.main import app
        from fastapi.testclient import TestClient
        self.app, self._client = app, TestClient(app)
        self.client = self._client.__enter__()
        self.the_shadow = getattr(app.state, "crop_identity_shadow", None)
        assert (self.the_shadow is not None) is self.on
        return self

    def __exit__(self, *error):
        self.shadow(True)
        self._client.__exit__(*error)

    def shadow(self, on):
        self.app.state.crop_identity_shadow = self.the_shadow if on else None

    def ask(self, crop, raw):
        start = time.perf_counter()
        response = self.client.post(f"/predict/{crop}", files={"file": ("photo", raw)})
        return response, (time.perf_counter() - start) * 1000

    def record_of(self, prediction_id):
        end = time.monotonic() + 30
        while time.monotonic() < end:
            for r in reversed(self.the_shadow.records()):
                if r.v1_prediction_reference == prediction_id:
                    return r
            time.sleep(0.002)
        raise TimeoutError("no record of the shadow")


def fixed_part(response):
    """V1's complete answer without its random id and its measured time."""
    body = {k: v for k, v in response.json().items() if k not in ("prediction_id", "inference_time_ms")}
    return response.status_code, body, {k: v for k, v in response.headers.items() if k not in ("x-request-id", "content-length")}


def size_of(path):
    return len(read_bytes(path)) if "!" in path else os.path.getsize(os.path.join(ROOT, path))


def chosen(folder):
    with open(os.path.join(folder, "list.json"), encoding="utf-8") as f:
        photos = json.load(f)["photos"]
    return [(name, p) for name, keep in GROUPS.items()
            for p in draw([p for p in photos if keep(p) and size_of(p["path"]) <= MAX_BYTES], PER_GROUP, seed=11)]


def answers(folder, part, parts):
    out = []
    with Service() as service:
        for n, (group, p) in enumerate(chosen(folder)[part::parts]):
            raw = read_bytes(p["path"])
            for crop in CROPS:
                got = {}
                for on in ((False, True) if n % 2 else (True, False)):
                    service.shadow(on)
                    got[on], _ = service.ask(crop, raw)
                r = service.record_of(got[True].json()["prediction_id"])
                body = got[True].json()
                assert (r.v1_prediction_status, r.v1_predicted_class, r.v1_confidence) == (body["prediction_status"], body["predicted_class"], body["confidence"])
                out.append({"group": group, "truth": p["truth"], "selected": crop, "same": fixed_part(got[False]) == fixed_part(got[True]),
                            "v1": body["prediction_status"], "status": r.shadow_status, "match": r.crop_match})
    with open(os.path.join(folder, f"service{part}.json"), "w", encoding="utf-8") as f:
        json.dump(out, f)
    print("part", part, len(out), "pairs of requests, same answer:", sum(o["same"] for o in out))


def middle(values):
    values = sorted(values)
    return {"requests": len(values), "median_ms": round(statistics.median(values), 1), "p95_ms": round(values[int(0.95 * (len(values) - 1))], 1)}


def mixed_photos(folder):
    groups = ("cotton, familiar", "groundnut, familiar", "groundnut, unseen", "chilli, unseen")
    return draw([read_bytes(p["path"]) for group, p in chosen(folder) if group in groups], 40, seed=5)


def memory(folder, on):
    """A fresh service that never knew the other state, and the same photos four times."""
    raws = mixed_photos(folder)
    with Service(bool(on)) as service:
        from benchmark_api import use
        out = {"after_start_mb": use(os.getpid())["rss_mb"]}
        for _ in range(4):
            for raw in raws:
                service.ask("cotton", raw)
        time.sleep(0.5)
        out.update(after_requests_mb=use(os.getpid())["rss_mb"], highest_mb=use(os.getpid())["peak_rss_mb"], requests=4 * len(raws))
    with open(os.path.join(folder, f"memory{on}.json"), "w", encoding="utf-8") as f:
        json.dump(out, f)
    print("shadow", "on" if on else "off", out)


def cost(folder):
    raws = mixed_photos(folder)
    with Service() as service:
        from app.core.metrics import metrics
        from app.services.crop_identity_shadow import small_copy
        from app.utils.image_validation import decode_rgb
        for raw in raws[:10]:  # warm up
            service.record_of(service.ask("cotton", raw)[0].json()["prediction_id"])
        weights = service.the_shadow.check._model._manager
        out = {"model": {"parameters": sum(p.numel() for p in weights.gate_model.parameters()),
                         "file_bytes": os.path.getsize(weights._resolve_contained_path(weights.gate_cfg["checkpoint_relpath"]))}}
        times = {f"{way} | shadow {'on' if on else 'off'}": [] for way in ("one at a time", "back to back", "four at once") for on in (False, True)}
        background = []
        for turn in range(4):
            for on in ((False, True) if turn % 2 else (True, False)):
                service.shadow(on)
                name = f"shadow {'on' if on else 'off'}"
                for raw in raws:
                    response, ms = service.ask("cotton", raw)
                    times[f"one at a time | {name}"].append(ms)
                    if on:
                        background.append(service.record_of(response.json()["prediction_id"]).duration_ms)
                for raw in raws:
                    response, ms = service.ask("cotton", raw)
                    times[f"back to back | {name}"].append(ms)
                with ThreadPoolExecutor(4) as pool:
                    times[f"four at once | {name}"] += [ms for _, ms in pool.map(lambda raw: service.ask("cotton", raw), raws)]
                time.sleep(0.3)  # let the shadow finish before the other state is measured
        out["request_time"] = {k: middle(v) for k, v in times.items()}
        out["background_time_of_the_shadow"] = middle(background)
        out["photos_skipped_because_too_many_waited"] = metrics.value("ai_crop_identity_shadow_dropped_total")
        out["copy_time_by_photo_size"] = {}
        for width, height in ((1024, 768), (2048, 1536), (4000, 3000), (8000, 6000)):
            image = decode_rgb(raws[0])[0].resize((width, height))
            took = []
            for _ in range(15):
                start = time.perf_counter()
                small_copy(image)
                took.append((time.perf_counter() - start) * 1000)
            out["copy_time_by_photo_size"][f"{width} x {height}"] = round(statistics.median(took), 1)
    with open(os.path.join(folder, "cost.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))


def verdicts(rows):
    """What the shadow wrote down next to V1's accepted answers."""
    out = {}
    for group, selected in sorted({(r["group"], r["selected"]) for r in rows}):
        mine = [r for r in rows if (r["group"], r["selected"]) == (group, selected)]
        named = [r for r in mine if r["v1"] == "ACCEPTED"]
        says = Counter("same crop" if r["match"] == "MATCH" else "other content" if outcome(r) != "NOT_DETERMINED" else "no statement" for r in named)
        out[f"{group} | {selected} selected"] = {
            "right_crop_selected": expected(selected, mine[0]["truth"]) == "MATCH", "photos": len(mine), "v1_shows_a_disease_name_or_healthy": len(named),
            "shadow_for_these": {k: says[k] for k in ("same crop", "other content", "no statement")}}
    return out


def report(folder, parts):
    rows = []
    for part in range(parts):
        with open(os.path.join(folder, f"service{part}.json"), encoding="utf-8") as f:
            rows += json.load(f)
    found = {}
    for name in ("cost", "memory0", "memory1"):
        with open(os.path.join(folder, f"{name}.json"), encoding="utf-8") as f:
            found[name] = json.load(f)
    costs = {**found["cost"], "memory": {"shadow off": found["memory0"], "shadow on": found["memory1"]}}
    from importlib.metadata import version
    result = {
        "what": "The real service with the real V1 weights, on the processor. The same photos with the shadow off and on.",
        "software": {"python": sys.version.split()[0], **{p: version(p) for p in ("fastapi", "starlette", "torch", "pillow")}},
        "pairs_of_requests": len(rows), "v1_answer_identical": sum(r["same"] for r in rows),
        "shadow_errors": share(sum(r["status"] == "ERROR" for r in rows), len(rows)),
        "next_to_accepted_answers_of_v1": verdicts(rows), "cost": costs}
    with open(RESULTS, "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=1)
        f.write("\n")
    print(json.dumps({k: v for k, v in result.items() if k != "cost"}, indent=1))


def main(step, folder, *numbers):
    {"answers": answers, "cost": cost, "memory": memory, "report": report}[step](folder, *map(int, numbers))


if __name__ == "__main__":
    main(*sys.argv[1:])

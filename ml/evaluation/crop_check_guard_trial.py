"""Staging-only experiment: does V2's crop check work as a guard in front of V1?

    ai-service\\venv\\Scripts\\python.exe ml\\evaluation\\crop_check_guard_trial.py run --sets all

Every photo goes through two pipelines: A, V1 alone, and B, crop check and then V1. Only the crop check of V2
is loaded, never its disease models, so no disease name can come from V2. The tool uses the service's own photo
check, limits and answers, changes nothing, and writes only to a new folder below ml/evaluation/staging_runs/.
See docs/ai-reliability/crop-check-guard-trial/02_EXPERIMENT_DESIGN.md.
"""

import argparse
import dataclasses
import hashlib
import io
import json
import os
import statistics
import subprocess
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

import staging_trial as staging  # also puts the service on the import path

import torch
from PIL import Image, ImageOps

from app.api import routes as v1_routes
from app.core.errors import ServiceError
from app.services.reliability_manager import ReliabilityManager, _build_eval_transform, apply_gate_abstention
from app.utils.artifacts import resolve_contained_path, sha256_file
from app.utils.image_validation import decode_rgb

UNKNOWN_DISEASES = ("web_blotch", "cercospora_leaf_spot", "grey_mildew")
# Published labels that the project already doubts, besides all labels of the new-location sources.
UNCERTAIN_LABELS = {("groundnut", "early_leaf_spot"), ("groundnut", "rosette_virus"), ("cotton", "leaf_variegation")}
CHILLI = ("datasets", "raw", "chilli", "kaggle", "Chilli Plant Diseases Dataset(Augmented)", "Chilli Plant Diseases Dataset")
MB = 2 ** 20


class CropGuard:
    """V2's crop check alone, with its own files, limits and hash checks."""

    def __init__(self, artifacts_dir=staging.DEFAULT_ARTIFACTS_DIR, device="cpu"):
        m = self.manager = ReliabilityManager(artifacts_dir, staging.GATE_CONFIG, device)
        try:
            config = resolve_contained_path(artifacts_dir, staging.GATE_CONFIG)
            m.gate_cfg = m._load_json(config)
            m.tau_conf = float(m.gate_cfg["abstention_threshold"])
            m.tau_margin = float(m.gate_cfg["abstention_margin_threshold"])
            m.gate_model = m._load_and_verify_model(m.gate_cfg, is_gate=True)
            m.gate_tf = _build_eval_transform(m.gate_cfg["preprocessing"])
        except Exception as exc:
            raise staging.StagingError(f"The crop check cannot be evaluated: {exc}") from exc
        self.fingerprint = {p: sha256_file(p) for p in (config, resolve_contained_path(artifacts_dir, m.gate_cfg["checkpoint_relpath"]))}

    def check(self, rgb, crop):
        """The same decisions in the same order as ReliabilityManager.predict."""
        m = self.manager
        result = apply_gate_abstention(m._gate_probs(rgb), m.gate_cfg["class_names"], m.tau_conf, m.tau_margin)
        seen = result["predicted_class"]
        if result["abstained"]:
            status = "REJECTED_LOW_GATE_MARGIN"
        elif seen == "non_plant":
            status = "REJECTED_NON_PLANT"
        elif seen != f"{crop}_leaf":
            status = "REJECTED_UNSUPPORTED_CROP"
        else:
            status = "ACCEPTED"
        return {"guard_status": status, "guard_sees": seen, "guard_margin": round(result["margin"], 4)}


class GuardTrial:
    def __init__(self, models_dir=staging.DEFAULT_MODELS_DIR, registry_path=staging.DEFAULT_REGISTRY_PATH,
                 artifacts_dir=staging.DEFAULT_ARTIFACTS_DIR):
        self.v1 = staging.StagingEvaluator("v1", models_dir=models_dir, registry_path=registry_path, artifacts_dir=artifacts_dir)
        self.guard = CropGuard(artifacts_dir)
        self.v1.fingerprint.update(self.guard.fingerprint)  # save() checks all of them
        self.v1.run_id = staging.new_run_id("guard")

    def ask_v1(self, rgb, crop):
        manager = self.v1.manager
        try:
            answer = v1_routes._build_response(manager.get_predictor(crop), manager.model_version(crop), uuid.uuid4().hex,
                                               rgb, crop, self.v1.quality_config)
        except Exception as exc:
            return {"status": "V1_ERROR", "error": type(exc).__name__}
        return {"status": answer.prediction_status, "label": answer.predicted_class, "named": answer.displayable_class,
                "confidence": answer.confidence}

    def guarded(self, rgb, crop):
        """Pipeline B. A photo that is not accepted, for any reason, never reaches V1."""
        try:
            check = self.guard.check(rgb, crop)
        except Exception as exc:
            return {"guard_status": "GUARD_ERROR", "guard_error": type(exc).__name__, "v1_ran": False, "status": "GUARD_ERROR"}
        if check["guard_status"] != "ACCEPTED":
            return {**check, "v1_ran": False, "status": "REJECTED"}
        return {**check, "v1_ran": True, **self.ask_v1(rgb, crop)}

    def compare(self, raw, crop):
        """Both pipelines on the same decoded photo."""
        if crop not in staging.CROPS:
            raise staging.StagingError(f"Unknown crop {crop!r}.")
        try:
            rgb, fmt = decode_rgb(raw)
        except ServiceError as exc:
            refused = {"status": "REFUSED", "error": exc.error_code}
            return {"format": "", "a": refused, "b": {**refused, "guard_status": "NOT_REACHED", "v1_ran": False}}
        return {"format": fmt, "a": self.ask_v1(rgb, crop), "b": self.guarded(rgb, crop)}


# ---------------------------------------------------------------- photos

@dataclasses.dataclass
class Photo:
    group: str
    sample: staging.Sample
    kind: str  # genuine, unknown_disease, wrong_photo
    true_crop: str
    label_status: str = "none"  # published, uncertain, none


def genuine():
    """All test photos of the crop check. A: also a test photo of V1. B: the rest, where V1 looks too good."""
    out = []
    for crop in staging.CROPS:
        v1 = {r["sha256"]: r["split"] for r in staging._rows("datasets", "processed", crop, "metadata.csv")
              if r["is_augmented"].lower() != "true"}
        for r in staging._rows("experiments", "e1", "data", crop, "metadata.csv"):
            if r["split"] == "test":
                split = v1.get(r["sha256"], "none")
                s = staging.Sample("genuine", crop, r["original_image_path"], r["unified_class"], r["source_dataset"],
                                   split, "test", r["dup_group_id"])
                out.append(Photo("A_independent" if split == "test" else "B_seen_by_v1", s, "genuine", crop,
                                 "uncertain" if (crop, s.truth) in UNCERTAIN_LABELS else "published"))
    return out


def _new_location():
    folder = ("experiments", "e7_missing_diseases", "data")
    for name in ("groundnut_zenodo_17053222", "cotton_agml_6hm6pc3y43"):
        for r in staging._rows(*folder, f"{name}_manifest.csv"):
            if r["status"] == "ok":
                yield r


def new_location():
    out = []
    for r in _new_location():
        unknown = r["unified_class"] in UNKNOWN_DISEASES
        s = staging.Sample("new_location", r["crop"], r["path"].replace("/", "\\"), r["unified_class"], r["dataset"], "none", "none", r["group_id"])
        out.append(Photo("G_unknown_disease" if unknown else "C_new_location", s,
                         "unknown_disease" if unknown else "genuine", r["crop"], "uncertain"))
    return out


def cross_crop():
    other = {"cotton": "groundnut", "groundnut": "cotton"}
    return [Photo("E1_cross_crop_known_source" if p.sample.v2_split == "test" else "E2_cross_crop_new_source",
                  dataclasses.replace(p.sample, crop=other[p.true_crop]), "wrong_photo", p.true_crop)
            for p in genuine() + new_location()]


def other_crop():
    return [Photo("D1_other_crop_known_source", s, "wrong_photo", "other") for s in staging.other_crop("v1")]


def _dhash(im):
    px = list(im.convert("L").resize((9, 8), Image.Resampling.LANCZOS).tobytes())
    return int("".join("1" if px[r * 9 + c] > px[r * 9 + c + 1] else "0" for r in range(8) for c in range(8)), 2)


def other_crop_new_source():
    """Chilli photos of a dataset the crop check never saw, without copies, near copies and flipped pictures."""
    seen = [int(r["dhash_hex"], 16) for r in staging._rows("experiments", "e5b2", "data", "gate_manifest.csv") if r["dhash_hex"]]
    hashes, out = set(), []
    for part in ("test", "valid"):
        base = os.path.join(staging._REPO_ROOT, "ml", *CHILLI, part)
        for path in sorted(os.path.join(root, n) for root, _, names in os.walk(base) for n in names):
            with open(path, "rb") as f:
                raw = f.read()
            digest = hashlib.sha256(raw).hexdigest()
            if digest in hashes or os.path.basename(path).upper().startswith(("FLIP", "ROTA")):
                continue
            hashes.add(digest)
            with Image.open(io.BytesIO(raw)) as im:
                mark = _dhash(ImageOps.exif_transpose(im).convert("RGB"))
            if any((mark ^ other).bit_count() <= 5 for other in seen):
                continue
            seen.append(mark)
            s = staging.Sample("other_crop", staging.CROPS[len(out) % 2], os.path.relpath(path, staging._REPO_ROOT).replace("/", "\\"),
                               source="chilli_kaggle", v1_split="none", v2_split="none")
            out.append(Photo("D2_other_crop_new_source", s, "wrong_photo", "other"))
    return out


def generated():
    return [Photo("F_generated_not_real", s, "wrong_photo", "none") for s in staging.generated("v1")]


SETS = {f.__name__: f for f in (genuine, new_location, cross_crop, other_crop, other_crop_new_source, generated)}


# ---------------------------------------------------------------- results

def judge(photo, answer):
    """What a user would see. No label, or an error, is never a correct answer."""
    if not answer.get("label"):
        return "no_label"
    if photo.kind != "genuine":
        return "wrong"
    return "agrees" if answer["label"] == photo.sample.truth else "differs"


def row(photo, raw, result):
    s, a, b = photo.sample, result["a"], result["b"]
    accepted = b["guard_status"] == "ACCEPTED"
    if b["guard_status"] in ("GUARD_ERROR", "NOT_REACHED"):
        decision = "not_judged"
    elif photo.kind == "wrong_photo":
        decision = "wrongly_accepted" if accepted else "correctly_rejected"
    else:
        decision = "correctly_accepted" if accepted else "falsely_rejected"
    return {
        "photo_id": hashlib.sha256(raw).hexdigest()[:16], "group": photo.group, "kind": photo.kind, "asked_crop": s.crop,
        "true_crop": photo.true_crop, "true_label": s.truth, "label_status": photo.label_status, "source": s.source,
        "v1_split": s.v1_split, "near_copy_group": s.group, "format": result["format"],
        "over_5_mb": len(raw) > 5 * MB, "over_10_mb": len(raw) > 10 * MB,
        "a_status": a["status"], "a_label": a.get("label"), "a_named": a.get("named"), "a_confidence": a.get("confidence"),
        "a_judged": judge(photo, a),
        "guard_status": b["guard_status"], "guard_sees": b.get("guard_sees"), "guard_margin": b.get("guard_margin"),
        "guard_error": b.get("guard_error"), "guard_decision": decision,
        "v1_ran": b["v1_ran"], "b_status": b["status"], "b_label": b.get("label"), "b_named": b.get("named"),
        "b_judged": judge(photo, b),
    }


def run(trial, photos, workers):
    def one(photo):
        raw = photo.sample.read()
        return row(photo, raw, trial.compare(raw, photo.sample.crop))

    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(one, photos))


def command_run(args):
    names = list(SETS) if args.sets == "all" else args.sets.split(",")
    photos = [p for name in names for p in SETS[name]()]
    if args.part:
        k, n = map(int, args.part.split("/"))
        photos = photos[k - 1::n]
    missing = [p for p in photos if p.sample.path and not os.path.isfile(os.path.join(staging._REPO_ROOT, *p.sample.path.split("\\")))]
    if missing:
        raise SystemExit(f"{len(missing)} listed photos are missing, for example in {missing[0].group}.")
    torch.set_num_threads(1)
    trial = GuardTrial()
    t0 = time.perf_counter()
    rows = run(trial, photos, args.workers)
    target = staging.save(trial.v1, rows, {
        "experiment": "crop check guard before V1", "sets": names, "part": args.part or "1/1", "workers": args.workers,
        "guard": {"model": trial.guard.manager.gate_cfg["name"], "variant": trial.guard.manager.gate_cfg["variant"],
                  "smallest_margin": trial.guard.manager.tau_margin, "temperature": trial.guard.manager.gate_cfg["temperature"]},
        "guard_tool_sha256": sha256_file(__file__), "seconds": round(time.perf_counter() - t0, 1)}, args.output)
    print(f"{len(rows)} photos in {time.perf_counter() - t0:.0f}s -> {target}")


# ---------------------------------------------------------------- time and memory

def _memory(kind):
    """In a fresh process: load V1, with or without the crop check, answer once, and report peak memory."""
    sys.path.append(os.path.join(staging._AI_SERVICE, "benchmarks"))
    import benchmark_inference as base

    rgb, _ = decode_rgb(base.small_photo("cotton"))
    if kind == "guard":
        assert GuardTrial().guarded(rgb, "cotton")["v1_ran"]
    else:
        trial = GuardTrial.__new__(GuardTrial)
        trial.v1 = staging.StagingEvaluator("v1")
        assert trial.ask_v1(rgb, "cotton").get("label")
    print(base.peak_rss_mb())


def command_speed(args):
    photos = [p for p in genuine() if p.group == "A_independent"]
    trial, times = GuardTrial(), {k: [] for k in ("decode", "v1_alone", "crop_check", "guard_accepted", "guard_rejected")}

    def clock(fn):
        t0 = time.perf_counter()
        return fn(), (time.perf_counter() - t0) * 1000

    for warm in (True, False):
        for n, photo in enumerate(photos[:10] if warm else photos):
            raw, crop = photo.sample.read(), photo.sample.crop
            (rgb, _), decode = clock(lambda: decode_rgb(raw))
            steps = [lambda: ("v1", *clock(lambda: trial.ask_v1(rgb, crop))), lambda: ("b", *clock(lambda: trial.guarded(rgb, crop)))]
            done = {name: (out, ms) for name, out, ms in (step() for step in (steps if n % 2 else steps[::-1]))}
            _, check = clock(lambda: trial.guard.check(rgb, crop))
            if not warm:
                times["decode"].append(decode)
                times["v1_alone"].append(done["v1"][1])
                times["crop_check"].append(check)
                times["guard_accepted" if done["b"][0]["v1_ran"] else "guard_rejected"].append(done["b"][1])
    memory = {kind: sorted(float(subprocess.run([sys.executable, os.path.abspath(__file__), "memory", kind], capture_output=True, text=True,
                                                check=True).stdout.split()[-1]) for _ in range(3)) for kind in ("v1", "guard")}
    out = {"photos": len(photos), "torch_threads": torch.get_num_threads(), "device": "cpu",
           "ms": {k: {"n": len(v), "median": round(statistics.median(v), 1), "p95": round(sorted(v)[int(.95 * (len(v) - 1))], 1)} for k, v in times.items() if v},
           "peak_memory_mb": memory}
    folder = os.path.join(args.output, trial.v1.run_id + "-speed")
    os.makedirs(folder)
    with open(os.path.join(folder, "speed.json"), "x", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("run", help="both pipelines on the chosen photos")
    p.add_argument("--sets", default="all", help="all, or comma-separated: " + ", ".join(SETS))
    p.add_argument("--part", help="K/N: only every Nth photo, starting with the Kth, to share the work between processes")
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--output", default=staging.DEFAULT_OUTPUT_ROOT)
    p = commands.add_parser("speed", help="time and peak memory. Run it alone on an idle computer")
    p.add_argument("--output", default=staging.DEFAULT_OUTPUT_ROOT)
    p = commands.add_parser("memory")
    p.add_argument("kind", choices=("v1", "guard"))
    args = parser.parse_args(argv)
    if args.command == "memory":
        _memory(args.kind)
    else:
        {"run": command_run, "speed": command_speed}[args.command](args)


if __name__ == "__main__":
    main()

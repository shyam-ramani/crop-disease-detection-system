"""Internal staging trial: score existing photos with ONE explicitly chosen model version, V1 or V2.

    ai-service\\venv\\Scripts\\python.exe ml\\evaluation\\staging_trial.py --version v2

Runs in its own process with its own model objects. It never starts or changes the web service, reads no
switch from the environment, and never falls back to the other version. It uses the service's own loading,
image checks and response builders, so a result here is what the service would answer.
Each run gets its own folder below ml/evaluation/staging_runs/ (not in git), away from any prediction history.
"""

import argparse
import csv
import dataclasses
import datetime
import io
import json
import os
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_AI_SERVICE = os.path.join(_REPO_ROOT, "ai-service")
sys.path[:0] = [_AI_SERVICE, _REPO_ROOT]

import torch
import torch.nn.functional as F
from PIL import Image

from app.api import routes as v1_routes
from app.api import v2_routes
from app.core.errors import ServiceError
from app.services.model_manager import DEFAULT_MODELS_DIR, DEFAULT_REGISTRY_PATH, ModelManager
from app.services.quality import load_quality_config
from app.services.reliability_manager import ReliabilityManager
from app.utils.artifacts import resolve_contained_path, sha256_file
from app.utils.image_validation import decode_rgb

VERSIONS = ("v1", "v2")
CROPS = ("cotton", "groundnut")
# Fixed here, not read from the service settings, so an environment variable cannot change what is tested.
DEFAULT_ARTIFACTS_DIR = os.path.join(_REPO_ROOT, "ml", "experiments", "e5b2", "inference_artifacts")
GATE_CONFIG = os.path.join("configs", "crop_gate_e5b2_calibrated_v2_config.json")
DEFAULT_OUTPUT_ROOT = os.path.join(_REPO_ROOT, "ml", "evaluation", "staging_runs")
SAMPLE_SEED = 42  # the same 300 photos of other crops as in analyse_decision_gates.py


class StagingError(RuntimeError):
    """The requested version cannot be evaluated. There is no fallback."""


def new_run_id(version):
    return f"{version}-{datetime.datetime.now(datetime.UTC):%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:8]}"


class StagingEvaluator:
    """Private copy of one model version. version has no default on purpose."""

    def __init__(self, version, *, device="cpu", models_dir=DEFAULT_MODELS_DIR, registry_path=DEFAULT_REGISTRY_PATH,
                 artifacts_dir=DEFAULT_ARTIFACTS_DIR):
        if version not in VERSIONS:
            raise StagingError(f"Unknown model version {version!r}. Choose one of {', '.join(VERSIONS)}.")
        self.version = version
        self.run_id = new_run_id(version)
        self._model_dirs = (models_dir, artifacts_dir)
        if version == "v1":
            self.manager = ModelManager(device, models_dir, registry_path)
            self.manager.load_all()
            if self.manager.errors:
                raise StagingError(f"V1 cannot be evaluated: {self.manager.errors}")
            # The service uses this file for V1's photo warnings.
            self.quality_config = load_quality_config(artifacts_dir)
            entries = self.manager.loaded.values()
            files = [registry_path, os.path.join(artifacts_dir, "configs", "quality_gate_e5b1_config.json"),
                     *(resolve_contained_path(models_dir, e[k]) for e in entries for k in ("checkpoint", "config"))]
        else:
            self.manager = ReliabilityManager(artifacts_dir, GATE_CONFIG, device)
            self.manager.load_all()
            if not self.manager.ready:
                raise StagingError(f"V2 cannot be evaluated: {self.manager.error}")
            relative = [GATE_CONFIG, self.manager.gate_cfg["checkpoint_relpath"], "configs/quality_gate_e5b1_config.json"]
            for crop, config in (("cotton", "cotton_e3a_config.json"), ("groundnut", "groundnut_e4_config.json")):
                relative += [f"configs/{config}", self.manager.disease_cfgs[crop]["checkpoint_relpath"],
                             f"ood/{crop}_e5_ood_config.json", self.manager.ood_cfgs[crop]["params_npz"]]
            files = [resolve_contained_path(artifacts_dir, r) for r in relative]
        self.fingerprint = {path: sha256_file(path) for path in files}

    def verify_unchanged(self):
        changed = [os.path.basename(p) for p, digest in self.fingerprint.items() if sha256_file(p) != digest]
        if changed:
            raise StagingError(f"Model files changed during the run: {', '.join(changed)}")

    def model_id(self, crop):
        if self.version == "v1":
            entry = self.manager.loaded[crop]
            return f"{entry['model_name']}@{entry['model_version']}"
        return "+".join(self.manager.model_versions(crop).values())

    def describe(self):
        """What is needed to repeat this run."""
        models = {}
        for crop in CROPS:
            if self.version == "v1":
                predictor = self.manager.get_predictor(crop)
                preprocessing, temperature = str(predictor.transform), predictor.temperature
            else:
                cfg = self.manager.disease_cfgs[crop]
                preprocessing, temperature = str(self.manager.disease_tfs[crop]), cfg["temperature"]
            models[crop] = {"model": self.model_id(crop), "temperature": temperature,
                            "preprocessing": " ".join(preprocessing.split())}
        return {
            "run_id": self.run_id, "version": self.version, "purpose": "internal staging evaluation, not production",
            "device": self.manager.device, "torch": torch.__version__, "models": models,
            "tool_sha256": sha256_file(__file__),
            "files_sha256": {os.path.relpath(p, _REPO_ROOT) if p.startswith(_REPO_ROOT) else os.path.basename(p): d
                             for p, d in self.fingerprint.items()},
        }

    def predict(self, raw, crop):
        """Answer one uploaded photo as the service would, with the time of each step."""
        if crop not in CROPS:
            raise StagingError(f"Unknown crop {crop!r}.")
        out = {"run_id": self.run_id, "version": self.version, "model": self.model_id(crop), "crop": crop}
        t0 = time.perf_counter()
        try:
            rgb, _ = decode_rgb(raw)
        except ServiceError as exc:
            return {**out, "status": "REFUSED", "stage": exc.error_code, "reasons": exc.error_code}
        t1 = time.perf_counter()
        prediction_id = uuid.uuid4().hex
        if self.version == "v1":
            response = v1_routes._build_response(self.manager.get_predictor(crop), self.manager.model_version(crop),
                                                 prediction_id, rgb, crop, self.quality_config)
            disease, stage = response, "ACCEPTED"
        else:
            response = v2_routes._build_response(self.manager, prediction_id, rgb, crop)
            disease, stage = response.disease_prediction, response.gate_status
        t2 = time.perf_counter()
        out.update(status=response.prediction_status, stage=stage, reasons="|".join(response.decision_reasons or []),
                   shown=response.displayable_class, decode_ms=round((t1 - t0) * 1000, 2),
                   inference_ms=round((t2 - t1) * 1000, 2), total_ms=round((t2 - t0) * 1000, 2))
        if disease:
            out.update(label=disease.predicted_class, confidence=disease.confidence, margin=response.confidence_margin)
        if self.version == "v2":
            out.update(self._every_check(rgb, crop, response))
        return out

    def _every_check(self, rgb, crop, response):
        """Result of all four checks, also of those the pipeline did not reach.

        hidden_label is what the disease model would have said about a rejected photo. For analysis only: no
        user would ever see it.
        """
        m = self.manager
        small = m._shared_resize(rgb)
        gate = m._gate_probs(small)
        order = gate.argsort()[::-1]
        out = {"blur": round(response.quality_flags.laplacian_var, 2), "light": round(response.quality_flags.mean_luma, 2),
               "quality_ok": response.quality_flags.passed,
               "gate_class": m.gate_cfg["class_names"][int(order[0])], "gate_margin": round(float(gate[order[0]] - gate[order[1]]), 4)}
        ood = response.ood_metrics
        if ood is None:
            forward = m._disease_and_ood_forward(small, crop)
            logits, t, cfg = forward["logits"], forward["temp"], m.ood_cfgs[crop]
            energy = float(-t * torch.logsumexp(logits / t, dim=0))
            means, precision = m.ood_arrays[crop]["means"], m.ood_arrays[crop]["precision"]
            distance = min(float((forward["emb"] - c) @ precision @ (forward["emb"] - c)) for c in means)
        else:
            energy, distance, cfg = ood.energy_t, ood.mahalanobis, m.ood_cfgs[crop]
        ez, mz = (energy - cfg["e_center"]) / cfg["e_scale"], (distance - cfg["m_center"]) / cfg["m_scale"]
        w = cfg["selected_w"]
        out.update(energy_z=round(ez, 3), distance_z=round(mz, 3), ood_score=round(w * ez + (1 - w) * mz, 4),
                   ood_limit=round(cfg["threshold_val95"], 4))
        if response.disease_prediction is None:
            if ood is not None:
                forward = m._disease_and_ood_forward(small, crop)
            probs = F.softmax(forward["logits"] / forward["temp"], dim=0)
            top = torch.topk(probs, 2)
            out.update(hidden_label=m.disease_cfgs[crop]["class_names"][int(top.indices[0])],
                       hidden_confidence=round(float(top.values[0]), 4),
                       hidden_margin=round(float(top.values[0] - top.values[1]), 4))
        return out


@dataclasses.dataclass
class Sample:
    set: str
    crop: str
    path: str = ""
    truth: str = ""
    source: str = ""
    v1_split: str = ""
    v2_split: str = ""
    group: str = ""
    in_previous_300: str = ""
    raw: bytes = b""

    def read(self):
        if self.raw or not self.path:
            return self.raw
        path = os.path.join(_REPO_ROOT, *self.path.split("\\"))
        if self.set == "unknown_disease_readable":
            with Image.open(path) as im:
                if im.format == "MPO":
                    buffer = io.BytesIO()
                    im.save(buffer, "PNG", compress_level=1)
                    return buffer.getvalue()
        with open(path, "rb") as f:
            return f.read()


def _rows(*parts):
    with open(os.path.join(_REPO_ROOT, "ml", *parts), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def labelled(version):
    """Photos outside the version's own training split: its test split, plus what the comparison needs."""
    out = []
    for crop in CROPS:
        v1 = {r["sha256"]: r for r in _rows("datasets", "processed", crop, "metadata.csv") if r["is_augmented"].lower() != "true"}
        v2 = {r["sha256"]: r for r in _rows("experiments", "e1", "data", crop, "metadata.csv")}
        for digest in v1.keys() | v2.keys():
            splits = [t[digest]["split"] if digest in t else "none" for t in (v1, v2)]
            mine = splits[VERSIONS.index(version)]
            if mine == "test" or (mine == "val" and (version == "v2" or splits[1] in ("val", "test"))):
                r = v2.get(digest) or v1[digest]
                out.append(Sample("labelled", crop, r["original_image_path"], r["unified_class"], r["source_dataset"],
                                  *splits, r["dup_group_id"]))
    return sorted(out, key=lambda s: s.path)


def other_crop(_version):
    import numpy as np

    rows = [r for r in _rows("experiments", "e5b2", "data", "gate_manifest.csv")
            if r["split"] == "test" and r["gate_class"] == "other_crop_leaf"]
    previous = set(sorted(np.random.default_rng(SAMPLE_SEED).choice(len(rows), 300, replace=False)))
    first = sorted(previous) + [i for i in range(len(rows)) if i not in previous]  # keeps their earlier crop
    return [Sample("other_crop", CROPS[n % 2], rows[i]["image_path"], "", rows[i]["source_dataset"],
                   in_previous_300="yes" if i in previous else "", group=rows[i]["dup_group_id"])
            for n, i in enumerate(first)]


def wrong_crop(_version):
    return [Sample("wrong_crop", CROPS[1 - CROPS.index(crop)], r["original_image_path"], "", r["source_dataset"])
            for crop in CROPS for r in _rows("experiments", "e1", "data", crop, "metadata.csv") if r["split"] == "test"]


def unknown_disease(_version):
    """Diseases that neither version was trained on. Published labels, not checked by an expert."""
    folder = ("experiments", "e7_missing_diseases", "data")
    rows = _rows(*folder, "groundnut_zenodo_17053222_manifest.csv") + _rows(*folder, "cotton_agml_6hm6pc3y43_manifest.csv")
    return [Sample("unknown_disease", r["crop"], r["path"].replace("/", "\\"), r["unified_class"], r["dataset"]) for r in rows
            if r["status"] == "ok" and r["unified_class"] in ("web_blotch", "cercospora_leaf_spot", "grey_mildew")]


def unknown_disease_readable(version):
    """The same photos. Camera files of type MPO, which the service refused during the
    first trial, are saved as PNG first. The service reads them directly now, with the same results."""
    return [dataclasses.replace(s, set="unknown_disease_readable") for s in unknown_disease(version) if s.crop == "cotton"]


def non_plant(_version):
    return [Sample("non_plant", CROPS[n % 2], r["image_path"], "", r["source_dataset"])
            for n, r in enumerate(_rows("experiments", "e5b2", "data", "gate_manifest.csv")) if r["gate_class"] == "non_plant"]


def generated(_version):
    """The drawings, noise and damaged files of the service's own tests."""
    sys.path.append(os.path.join(_AI_SERVICE, "tests"))
    from synthetic import encode, png, textured_image
    from test_rejection_matrix import GENERATED

    jpeg = encode(textured_image(), "JPEG")
    files = {**{f"drawing_or_noise:{name}": png(image) for name, image in GENERATED.items()},
             "damaged:half_a_jpeg": jpeg[:len(jpeg) // 2], "damaged:random_bytes": bytes(range(256)) * 8,
             "damaged:text": b"this is not a photo", "damaged:gif": encode(textured_image(), "GIF")}
    return [Sample("generated", crop, source=name, raw=raw) for name, raw in files.items() for crop in CROPS]


SETS = {f.__name__: f for f in (labelled, other_crop, wrong_crop, unknown_disease, unknown_disease_readable, non_plant, generated)}


def run(evaluator, samples, workers):
    def one(sample):
        facts = {f"photo_{k}": v for k, v in dataclasses.asdict(sample).items() if k != "raw"}
        return {**facts, **evaluator.predict(sample.read(), sample.crop)}

    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(one, samples))


def save(evaluator, results, info, output_root=DEFAULT_OUTPUT_ROOT):
    """Write one new folder. Existing runs are never overwritten, and model folders are refused."""
    target = os.path.realpath(os.path.join(output_root, evaluator.run_id))
    for folder in (_AI_SERVICE, *evaluator._model_dirs):
        if os.path.normcase(target).startswith(os.path.normcase(os.path.realpath(folder)) + os.sep):
            raise StagingError("Evaluation output may not be written into a model or service folder.")
    evaluator.verify_unchanged()
    os.makedirs(target, exist_ok=False)
    fields = list(dict.fromkeys(k for r in results for k in r))
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(results)
    for name, text in (("predictions.csv", buffer.getvalue()),
                       ("run.json", json.dumps({**evaluator.describe(), **info, "photos": len(results)}, indent=2) + "\n")):
        with open(os.path.join(target, name), "x", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return target


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--version", required=True, choices=VERSIONS)
    parser.add_argument("--sets", default=",".join(SETS), help="comma-separated: " + ", ".join(SETS))
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--fair-only", action="store_true", help="only labelled photos in the test split of both versions")
    parser.add_argument("--limit", type=int, help="evenly spaced photos per set, for a quick check")
    args = parser.parse_args(argv)
    names = args.sets.split(",")
    if set(names) - SETS.keys():
        parser.error(f"unknown set: {', '.join(sorted(set(names) - SETS.keys()))}")

    samples, blocked = [], {}
    for name in names:
        mine = SETS[name](args.version)
        if args.fair_only:
            mine = [s for s in mine if s.v1_split == s.v2_split == "test"]
        if args.limit and len(mine) > args.limit:
            mine = [mine[i * len(mine) // args.limit] for i in range(args.limit)]
        found = [s for s in mine if s.raw or not s.path or os.path.isfile(os.path.join(_REPO_ROOT, *s.path.split("\\")))]
        if len(found) < len(mine):
            blocked[name] = {"listed": len(mine), "missing": len(mine) - len(found)}
        samples += found

    if args.workers > 1:
        torch.set_num_threads(1)  # photos run side by side instead
    evaluator = StagingEvaluator(args.version)
    wall, cpu = time.perf_counter(), time.process_time()
    results = run(evaluator, samples, args.workers)
    wall, cpu = time.perf_counter() - wall, time.process_time() - cpu
    target = save(evaluator, results, {
        "sets": names, "blocked_missing_photos": blocked, "workers": args.workers, "torch_threads": torch.get_num_threads(),
        "seconds": round(wall, 1), "average_cpu_cores_used": round(cpu / wall, 2)})
    print(f"{args.version}: {len(results)} photos in {wall:.0f}s, blocked {blocked or 'none'} -> {target}")


if __name__ == "__main__":
    main()

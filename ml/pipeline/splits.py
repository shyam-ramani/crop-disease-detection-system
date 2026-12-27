"""Divide a validated dataset into training, tuning (val) and test, keep related photos together, and freeze the result.

A frozen split is never replaced. Training code can only get the training and tuning photos; each use of the test photos is recorded.
"""

import hashlib
from collections import Counter, defaultdict

from ml.pipeline import datasets, validation
from ml.pipeline.common import PipelineError, check_keys, check_name, now, sha256_data, sha256_file

PARTS = ("train", "val", "test")
SPLIT_FIELDS = [*validation.IMAGE_FIELDS, "group_id", "split"]
# 70/15/15, seed 42 and 5 bits repeat the project's earlier splits. Similarity 0.92 comes from the E7 experiment, where pairs were viewed.
DEFAULTS = {"split_version": "split-1", "seed": 42, "shares": {"train": 0.70, "val": 0.15, "test": 0.15}, "near_copy_bits": 5,
            "visual_similarity": None, "min_test_images_per_class": 1}


def config(given: dict = None) -> dict:
    merged = {**DEFAULTS, **check_keys(given or {}, set(), set(DEFAULTS), "split")}
    check_name(merged["split_version"], "split_version")
    shares = check_keys(merged["shares"], set(PARTS), set(), "shares")
    if any(not isinstance(v, (int, float)) or not 0 < v < 1 for v in shares.values()) or abs(sum(shares.values()) - 1) > 1e-6:
        raise PipelineError("invalid_config", "The three shares must be above 0 and add up to 1.")
    if type(merged["seed"]) is not int or type(merged["near_copy_bits"]) is not int or not 0 <= merged["near_copy_bits"] <= 16:
        raise PipelineError("invalid_config", "seed must be a whole number and near_copy_bits must be 0 to 16.")
    similarity = merged["visual_similarity"]
    if similarity is not None and (not isinstance(similarity, float) or not 0.5 <= similarity < 1):
        raise PipelineError("invalid_config", "visual_similarity must be null or a number from 0.5 to below 1.")
    if type(merged["min_test_images_per_class"]) is not int or merged["min_test_images_per_class"] < 1:
        raise PipelineError("invalid_config", "min_test_images_per_class must be 1 or more.")
    return merged


def _similar_pairs(paths: list, limit: float):
    """Pairs that look like the same leaf to an ImageNet network. This finds re-shots that the picture fingerprint misses."""
    from concurrent.futures import ThreadPoolExecutor

    import numpy as np
    from ml.experiments.e1.transforms import load_rgb_exif
    from ml.experiments.e7_missing_diseases.prepare_e7 import _EMBED_TF, embed
    from ml.pipeline.training import imagenet_weights
    imagenet_weights("efficientnet_b0")  # stops here if a download would be needed
    features = []
    with ThreadPoolExecutor(4) as pool:
        for i in range(0, len(paths), 256):
            features.append(embed(list(pool.map(lambda p: _EMBED_TF(load_rgb_exif(p)), paths[i:i + 256]))))
    features = np.concatenate(features)
    for start in range(0, len(features), 512):
        rows, cols = np.nonzero(features[start:start + 512] @ features[start:].T >= limit)
        yield from ((start + i, start + j) for i, j in zip(rows.tolist(), cols.tolist()) if j > i)


def assign_groups(rows: list, roots: dict, cfg: dict) -> dict:
    """Give each row a group_id. Photos that share a farm, field, plant, session or original, or that look alike, form one group."""
    parent = list(range(len(rows)))

    def find(i):
        while parent[i] != i:
            parent[i] = i = parent[parent[i]]
        return i

    def join(a, b):
        a, b = find(a), find(b)
        parent[max(a, b)] = min(a, b)

    first = {}
    for i, r in enumerate(rows):
        for column in datasets.GROUP_COLUMNS:
            if r[column]:
                j = first.setdefault((r["source_id"], column, r[column]), i)
                join(i, j)
    pairs = Counter()
    for i, j in validation.near_pairs([r["dhash"] for r in rows], cfg["near_copy_bits"]):
        pairs["near_copy"] += 1
        join(i, j)
    if cfg["visual_similarity"]:
        for i, j in _similar_pairs([str(roots[r["source_id"]] / r["path"]) for r in rows], cfg["visual_similarity"]):
            pairs["similar_view"] += 1
            join(i, j)
    for i, r in enumerate(rows):
        r["group_id"] = f"g-{rows[find(i)]['file_id']}"
    known = [c for c in datasets.GROUP_COLUMNS if rows and all(r[c] for r in rows)]
    some = [c for c in datasets.GROUP_COLUMNS if any(r[c] for r in rows)]
    independent = "farm_id" in known
    return {"recorded_for_every_photo": known, "recorded_for_some_photos": some, "pairs_joined": dict(pairs),
            "groups": len({r["group_id"] for r in rows}), "largest_group": max(Counter(r["group_id"] for r in rows).values(), default=0),
            "potentially_leakage_prone": not independent,
            "farm_level_claims_allowed": independent,
            "note": "Farms are recorded, and each farm is in one part only." if independent else
                    "Farms are not recorded for every photo. Related photos may be in different parts. Results say nothing about new farms."}


def assign_parts(rows: list, cfg: dict) -> None:
    """Fill the parts class by class with whole groups. The same rows, seed and shares always give the same result."""
    groups = defaultdict(list)
    for r in rows:
        groups[r["group_id"]].append(r)
    by_class = defaultdict(list)
    for name, members in groups.items():
        counts = Counter(r["class_name"] for r in members)
        by_class[min(counts, key=lambda c: (-counts[c], c))].append(name)
    order = lambda name: hashlib.sha256(f"{cfg['seed']}:{min(r['sha256'] for r in groups[name])}".encode()).hexdigest()  # noqa: E731
    for class_name in sorted(by_class):
        names = sorted(by_class[class_name], key=order)
        names.sort(key=lambda g: -len(groups[g]))  # large groups first, so that small ones can balance the shares
        total, filled = sum(len(groups[g]) for g in names), Counter()
        for g in names:
            part = max(PARTS, key=lambda p: (cfg["shares"][p] * total - filled[p]) / cfg["shares"][p])
            filled[part] += len(groups[g])
            for r in groups[g]:
                r["split"] = part


def crossing(rows: list, column: str) -> int:
    """How many values of a column (group, checksum, farm …) appear in more than one part."""
    parts = defaultdict(set)
    for r in rows:
        if r[column]:
            parts[r["source_id"] if column in datasets.GROUP_COLUMNS else "", r[column]].add(r["split"])
    return sum(len(p) > 1 for p in parts.values())


def _check(rows: list, min_test: int) -> dict:
    table = {c: Counter(r["split"] for r in rows if r["class_name"] == c) for c in sorted({r["class_name"] for r in rows})}
    short = [c for c, n in table.items() if not n["train"] or not n["val"] or n["test"] < min_test]
    if short:
        raise PipelineError("class_too_small", f"These classes cannot fill all three parts with separate groups: {short}")
    leaks = {c: crossing(rows, c) for c in ("group_id", "sha256", *datasets.GROUP_COLUMNS)}
    if any(leaks.values()):
        raise PipelineError("leakage", f"Related photos are in different parts: {({k: v for k, v in leaks.items() if v})}")
    return {c: {p: n[p] for p in PARTS} for c, n in table.items()}


def _usable(storage, dataset_id, version, need_validated=True):
    record, _ = datasets.load(storage, dataset_id, version)
    status = datasets.status(storage, dataset_id, version)
    if need_validated and status["status"] != "VALIDATED":
        raise PipelineError("dataset_not_validated", f"The dataset status is {status['status']}. Only VALIDATED data can be divided for training.")
    report, rows = validation.latest(storage, dataset_id, version)
    return record, status, [r for r in rows if r["usable"] == "True"]


def preview(storage, dataset_id: str, version: str, given: dict = None) -> dict:
    """Show what a split would look like. Saves nothing and works before the review is finished."""
    cfg = config(given)
    record, _, rows = _usable(storage, dataset_id, version, need_validated=False)
    grouping = assign_groups(rows, datasets.source_roots(record), cfg)
    assign_parts(rows, cfg)
    return {"config": cfg, "grouping": grouping, "class_distribution": _check(rows, cfg["min_test_images_per_class"])}


def _place(dataset_id, version, split_version):
    return f"{datasets.key(dataset_id, version)}/splits/{check_name(split_version, 'split_version')}"


def _freeze(storage, place, record, status, rows, cfg, grouping, table, strategy):
    csv_sha = datasets.write_csv(storage, f"{place}/split.csv", SPLIT_FIELDS, ({k: r.get(k, "") for k in SPLIT_FIELDS} for r in rows))
    manifest = {"dataset_id": record["dataset_id"], "dataset_version": record["version"], "dataset_content_sha256": record["content_sha256"],
                "split_version": cfg["split_version"], "strategy": strategy, "seed": cfg["seed"], "config": cfg, "config_sha256": sha256_data(cfg),
                "validation_report": status["report"], "grouping": grouping, "class_distribution": table,
                "images": dict(Counter(r["split"] for r in rows)), "crossing_groups": 0, "split_csv_sha256": csv_sha, "frozen_at": now()}
    storage.put_json(f"{place}/split.json", manifest)
    return manifest


def freeze(storage, dataset_id: str, version: str, given: dict = None) -> dict:
    """Create the split once. Later calls return the same frozen split; other settings need a new split_version."""
    cfg = config(given)
    place = _place(dataset_id, version, cfg["split_version"])
    if storage.exists(f"{place}/split.json"):
        manifest = load(storage, dataset_id, version, cfg["split_version"]).manifest
        if manifest["config_sha256"] != sha256_data(cfg):
            raise PipelineError("frozen_split_exists", f"'{cfg['split_version']}' is frozen with other settings. Choose a new split_version.")
        return manifest
    record, status, rows = _usable(storage, dataset_id, version)
    grouping = assign_groups(rows, datasets.source_roots(record), cfg)
    assign_parts(rows, cfg)
    return _freeze(storage, place, record, status, rows, cfg, grouping, _check(rows, cfg["min_test_images_per_class"]), "whole_groups_by_class")


def import_existing(storage, dataset_id: str, version: str, split_version: str, assigned: dict, origin: str, need_validated=True) -> dict:
    """Keep an evaluation split that was frozen before this pipeline. `assigned` maps each photo checksum to its part."""
    if set(assigned.values()) - set(PARTS):
        raise PipelineError("invalid_split", f"Only the parts {PARTS} are known.")
    record, status, rows = _usable(storage, dataset_id, version, need_validated)
    known = {r["sha256"] for r in rows}
    missing = set(assigned) - known
    if missing:
        raise PipelineError("invalid_split", f"{len(missing)} photos of the old split are not usable in this dataset version.")
    rows = [{**r, "split": assigned[r["sha256"]]} for r in rows if r["sha256"] in assigned]
    cfg = {**config(), "split_version": split_version}
    grouping = assign_groups(rows, datasets.source_roots(record), {**cfg, "visual_similarity": None})
    grouping["groups_in_several_parts"] = crossing(rows, "group_id")  # reported, not repaired: the old split stays as it was
    if crossing(rows, "sha256"):
        raise PipelineError("leakage", "The old split has the same photo in several parts.")
    table = {c: {p: sum(r["split"] == p for r in rows if r["class_name"] == c) for p in PARTS} for c in sorted({r["class_name"] for r in rows})}
    return _freeze(storage, _place(dataset_id, version, split_version), record, status, rows, cfg, grouping, table, f"imported: {origin}")


class FrozenSplit:
    """Read access to a frozen split. The test photos have their own door, and every opening is written down."""

    def __init__(self, storage, place, manifest, record, rows) -> None:
        self._storage, self._place, self.manifest, self._rows = storage, place, manifest, rows
        self.roots = datasets.source_roots(record)
        self.file_ids = {r["file_id"] for r in rows}
        self.classes = sorted({r["class_name"] for r in rows})

    def learning(self) -> dict:
        return {p: [dict(r) for r in self._rows if r["split"] == p] for p in ("train", "val")}

    def test(self, run_id: str, purpose: str) -> list:
        self._storage.append_event(f"{self._place}/test_use.jsonl", {"run_id": run_id, "purpose": purpose})
        return [dict(r) for r in self._rows if r["split"] == "test"]

    def test_use(self) -> list:
        return sorted({e["run_id"] for e in self._storage.events(f"{self._place}/test_use.jsonl")})


def load(storage, dataset_id: str, version: str, split_version: str) -> FrozenSplit:
    place = _place(dataset_id, version, split_version)
    manifest = storage.get_json(f"{place}/split.json")
    if sha256_file(storage.local_path(f"{place}/split.csv")) != manifest["split_csv_sha256"]:
        raise PipelineError("frozen_split_changed", f"{place}/split.csv no longer matches its record. It must not be used.")
    record, _ = datasets.load(storage, dataset_id, version)
    if record["content_sha256"] != manifest["dataset_content_sha256"]:
        raise PipelineError("frozen_split_changed", "The split belongs to other dataset content.")
    return FrozenSplit(storage, place, manifest, record, datasets.read_csv(storage, f"{place}/split.csv"))

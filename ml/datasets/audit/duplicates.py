"""Exact, near-duplicate (dHash), cross-dataset duplicate, and leakage detection."""

from collections import defaultdict
from typing import Dict, List, Tuple
from .image_analyzer import ImageRecord

# 6 disjoint bit-masks partitioning 64 bits (11+11+11+11+10+10 = 64).
# By the Pigeonhole Principle, any two 64-bit hashes with Hamming distance <= 5
# must share at least one identical block.
_BLOCK_SHIFTS_MASKS = [
    (53, 0x7FF),
    (42, 0x7FF),
    (31, 0x7FF),
    (20, 0x7FF),
    (10, 0x3FF),
    (0, 0x3FF),
]


def find_exact_duplicates(records: List[ImageRecord]) -> Tuple[List[List[ImageRecord]], List[List[ImageRecord]]]:
    """Return (within_dataset_groups, cross_dataset_groups) by SHA-256."""
    by_hash: Dict[str, List[ImageRecord]] = defaultdict(list)
    for r in records:
        if r.sha256:
            by_hash[r.sha256].append(r)

    within_groups: List[List[ImageRecord]] = []
    cross_groups: List[List[ImageRecord]] = []
    for grp in by_hash.values():
        if len(grp) < 2:
            continue
        datasets = {r.dataset_id for r in grp}
        if len(datasets) > 1:
            cross_groups.append(grp)
        within_by_ds: Dict[str, List[ImageRecord]] = defaultdict(list)
        for r in grp:
            within_by_ds[r.dataset_id].append(r)
        for ds_grp in within_by_ds.values():
            if len(ds_grp) >= 2:
                within_groups.append(ds_grp)
    return within_groups, cross_groups


def find_near_duplicates(records: List[ImageRecord], max_hamming: int = 5) -> List[Tuple[int, List[ImageRecord], int]]:
    """Find near-duplicate clusters (Hamming distance 1..max_hamming or identical dHash with different SHA-256).

    Returns list of (cluster_id, members, max_pair_distance).
    """
    valid = [r for r in records if r.dhash is not None]
    buckets: List[Dict[int, List[int]]] = [defaultdict(list) for _ in _BLOCK_SHIFTS_MASKS]
    for idx, r in enumerate(valid):
        h = r.dhash
        for b_idx, (shift, mask) in enumerate(_BLOCK_SHIFTS_MASKS):
            buckets[b_idx][(h >> shift) & mask].append(idx)

    parent = list(range(len(valid)))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    seen_pairs = set()
    pair_dists: Dict[Tuple[int, int], int] = {}

    for b_idx, b_map in enumerate(buckets):
        for indices in b_map.values():
            if len(indices) < 2 or len(indices) > 500:
                # Skip ultra-huge flat-color buckets (e.g. all-black/white) from O(n^2) blowup,
                # or cap comparisons safely; exact dHash collisions still group via hash_eq below.
                if len(indices) > 500:
                    continue
            for i in range(len(indices)):
                u = indices[i]
                hu = valid[u].dhash
                for j in range(i + 1, len(indices)):
                    v = indices[j]
                    key = (u, v) if u < v else (v, u)
                    if key in seen_pairs:
                        continue
                    seen_pairs.add(key)
                    dist = (hu ^ valid[v].dhash).bit_count()
                    if dist <= max_hamming and valid[u].sha256 != valid[v].sha256:
                        union(u, v)
                        pair_dists[key] = dist

    # Also union identical dHashes that may have been skipped by >500 bucket cap
    by_dhash: Dict[int, List[int]] = defaultdict(list)
    for idx, r in enumerate(valid):
        by_dhash[r.dhash].append(idx)
    for indices in by_dhash.values():
        if len(indices) >= 2:
            base = indices[0]
            for other in indices[1:]:
                if valid[base].sha256 != valid[other].sha256:
                    union(base, other)

    clusters: Dict[int, List[int]] = defaultdict(list)
    for idx in range(len(valid)):
        clusters[find(idx)].append(idx)

    results = []
    cid = 1
    for idxs in clusters.values():
        if len(idxs) < 2:
            continue
        # Ensure at least two distinct SHA-256 hashes exist in cluster
        if len({valid[i].sha256 for i in idxs}) < 2:
            continue
        max_d = 0
        for i in range(len(idxs)):
            for j in range(i + 1, len(idxs)):
                u, v = idxs[i], idxs[j]
                key = (u, v) if u < v else (v, u)
                d = pair_dists.get(key, (valid[u].dhash ^ valid[v].dhash).bit_count())
                if d > max_d:
                    max_d = d
        results.append((cid, [valid[i] for i in idxs], max_d))
        cid += 1
    return results


def detect_split_leakage(
    records: List[ImageRecord],
    near_clusters: List[Tuple[int, List[ImageRecord], int]],
) -> Dict[str, dict]:
    """Detect exact and near-duplicate leakage across train/val/test splits within each dataset."""
    summary: Dict[str, dict] = defaultdict(lambda: {
        "exact_split_leaks": 0,
        "near_split_leaks": 0,
        "examples": [],
    })

    by_sha: Dict[Tuple[str, str], List[ImageRecord]] = defaultdict(list)
    for r in records:
        if r.sha256:
            by_sha[(r.dataset_id, r.sha256)].append(r)

    for (ds_id, _), grp in by_sha.items():
        splits = {r.split for r in grp if r.split != "unspecified"}
        if len(splits) > 1:
            summary[ds_id]["exact_split_leaks"] += 1
            if len(summary[ds_id]["examples"]) < 5:
                summary[ds_id]["examples"].append(
                    f"Exact SHA-256 across {sorted(splits)}: {grp[0].rel_path} <-> {grp[1].rel_path}"
                )

    for _, members, max_d in near_clusters:
        by_ds: Dict[str, List[ImageRecord]] = defaultdict(list)
        for m in members:
            by_ds[m.dataset_id].append(m)
        for ds_id, grp in by_ds.items():
            splits = {r.split for r in grp if r.split != "unspecified"}
            if len(splits) > 1:
                summary[ds_id]["near_split_leaks"] += 1
                if len(summary[ds_id]["examples"]) < 10:
                    summary[ds_id]["examples"].append(
                        f"Near-dup (dist<={max_d}) across {sorted(splits)}: {grp[0].rel_path} <-> {grp[1].rel_path}"
                    )

    return dict(summary)

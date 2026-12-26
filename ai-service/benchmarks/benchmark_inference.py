"""Reproducible latency and memory benchmark for the V1 and V2 inference paths.

    .\\venv\\Scripts\\python.exe benchmarks\\benchmark_inference.py --device cpu

Run it on an otherwise idle machine. Uses the committed leaf photos, so no dataset is needed.
Works in ml\\.venv too (for --device cuda); HTTP timing is skipped there because FastAPI is absent.
"""

import argparse
import ctypes
import io
import json
import os
import platform
import statistics
import subprocess
import sys
import time

_AI_SERVICE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
_REPO_ROOT = os.path.dirname(_AI_SERVICE)
sys.path[:0] = [_AI_SERVICE, _REPO_ROOT]

CROPS = ("cotton", "groundnut")


def photo(crop):
    """The committed photo upscaled to a phone-sized 12 MP JPEG, so decoding cost is realistic."""
    from PIL import Image

    with Image.open(os.path.join(_AI_SERVICE, "tests", "fixtures", f"{crop}_leaf.jpg")) as im:
        buf = io.BytesIO()
        im.convert("RGB").resize((4000, 3000), Image.Resampling.BICUBIC).save(buf, "JPEG", quality=90)
        return buf.getvalue()


def small_photo(crop):
    with open(os.path.join(_AI_SERVICE, "tests", "fixtures", f"{crop}_leaf.jpg"), "rb") as f:
        return f.read()


def decode(data):
    from PIL import Image, ImageOps

    with Image.open(io.BytesIO(data)) as im:
        return ImageOps.exif_transpose(im).convert("RGB")


def peak_rss_mb():
    if sys.platform != "win32":
        import resource

        return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)

    class Counters(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong)] + [
            (n, ctypes.c_size_t) for n in (
                "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
                "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")
        ]

    counters = Counters(cb=ctypes.sizeof(Counters))
    kernel32 = ctypes.WinDLL("kernel32")
    kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    info = kernel32.K32GetProcessMemoryInfo
    info.argtypes = [ctypes.c_void_p, ctypes.POINTER(Counters), ctypes.c_ulong]
    if not info(kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
        return None
    return round(counters.PeakWorkingSetSize / 2**20, 1)


def stats(samples_ms):
    ordered = sorted(samples_ms)
    out = {"iterations": len(ordered), "mean_ms": round(statistics.fmean(ordered), 2),
           "median_ms": round(statistics.median(ordered), 2)}
    if len(ordered) >= 20:
        out["p95_ms"] = round(ordered[int(0.95 * (len(ordered) - 1))], 2)
    return out


def measure(fn, warmup, iterations, sync):
    for _ in range(warmup):
        fn()
    samples = []
    for _ in range(iterations):
        sync()
        t0 = time.perf_counter()
        fn()
        sync()
        samples.append((time.perf_counter() - t0) * 1000.0)
    return stats(samples)


def load(version, device):
    from app.core.config import settings

    if version == "v1":
        from app.services.model_manager import ModelManager

        manager = ModelManager(device)
        manager.load_all()
        ok = not manager.errors
    else:
        from app.services.reliability_manager import ReliabilityManager

        manager = ReliabilityManager(
            settings.reliability_artifacts_dir, settings.reliability_gate_config_relpath, device
        )
        manager.load_all()
        ok = manager.ready
    if not ok:
        sys.exit("BLOCKED: trained model artifacts are missing or failed verification.")
    return manager


def predict(manager, version, crop, rgb):
    if version == "v1":
        return manager.get_predictor(crop).predict(rgb)
    result = manager.predict(rgb, crop)
    if result["gate_status"] != "ACCEPTED":
        raise RuntimeError(f"Benchmark photo was not accepted: {result['gate_status']}")
    return result


def cold_run(version, device):
    """Runs in a fresh process: import, load, first prediction."""
    import torch

    rgb = decode(small_photo("cotton"))
    if device == "cuda":
        torch.zeros(1).cuda()
    # Import the service modules first so load time covers only hashing, reading and building models.
    import app.services.model_manager  # noqa: F401
    import app.services.reliability_manager  # noqa: F401

    t0 = time.perf_counter()
    manager = load(version, device)
    t1 = time.perf_counter()
    predict(manager, version, "cotton", rgb)
    t2 = time.perf_counter()
    print(json.dumps({"load_ms": (t1 - t0) * 1000, "first_ms": (t2 - t1) * 1000, "peak_rss_mb": peak_rss_mb()}))


def cold_stats(version, device, repeats):
    runs = []
    for _ in range(repeats):
        out = subprocess.run(
            [sys.executable, os.path.abspath(__file__), "--device", device, "--cold-child", version],
            capture_output=True, text=True, check=True,
        ).stdout
        runs.append(json.loads(out.strip().splitlines()[-1]))
    return {
        "model_load": stats([r["load_ms"] for r in runs]),
        "first_inference": stats([r["first_ms"] for r in runs]),
        "process_peak_rss_mb": max(r["peak_rss_mb"] or 0 for r in runs) or None,
    }


def http_stats(device, photos, warmup, iterations):
    """Full request through the ASGI app in process: upload parsing, validation, inference, JSON."""
    try:
        from fastapi.testclient import TestClient
    except (ImportError, RuntimeError):
        return None
    import logging

    logging.disable(logging.CRITICAL)
    from app.core.config import settings
    from app.main import app

    settings.device, settings.enable_v2_reliability_pipeline = device, True
    results = {}
    with TestClient(app) as client:
        for version, prefix in (("v1", ""), ("v2", "/v2")):
            for size, data in photos.items():
                def call(url=f"{prefix}/predict/cotton", body=data):
                    if client.post(url, files={"file": ("l.jpg", body, "image/jpeg")}).status_code != 200:
                        raise RuntimeError("Benchmark request failed.")

                results[f"{version}_{size}"] = measure(call, warmup, iterations, lambda: None)
    return results


def cpu_name():
    if sys.platform == "win32":
        import winreg

        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            return winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    return platform.processor() or platform.machine()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--warmup", type=int, default=10)
    parser.add_argument("--iterations", type=int, default=100)
    parser.add_argument("--cold-runs", type=int, default=3)
    parser.add_argument("--output", help="JSON path (default: benchmarks/results/<device>.json)")
    parser.add_argument("--cold-child", choices=("v1", "v2"), help=argparse.SUPPRESS)
    args = parser.parse_args()

    import torch

    if args.device == "cuda" and not torch.cuda.is_available():
        sys.exit("BLOCKED: this environment has no usable CUDA device.")
    if args.cold_child:
        return cold_run(args.cold_child, args.device)

    sync = torch.cuda.synchronize if args.device == "cuda" else (lambda: None)
    report = {
        "environment": {
            "device": args.device, "cpu": cpu_name(), "logical_cpus": os.cpu_count(),
            "gpu": torch.cuda.get_device_name(0) if args.device == "cuda" else None,
            "os": platform.platform(), "python": platform.python_version(), "torch": torch.__version__,
            "torch_threads": torch.get_num_threads(),
        },
        "settings": {"batch_size": 1, "model_input": "224x224", "warmup": args.warmup,
                     "iterations": args.iterations, "cold_runs": args.cold_runs,
                     "photos": {"small": "384 px side", "phone": "4000x3000 (upscaled)"}},
        "cold": {v: cold_stats(v, args.device, args.cold_runs) for v in ("v1", "v2")},
        "warm_inference": {}, "preprocessing": {},
    }

    small, phone = small_photo("cotton"), photo("cotton")
    slow = max(20, args.iterations // 4)
    for name, data, n in (("small", small, args.iterations), ("phone", phone, slow)):
        report["preprocessing"][f"decode_{name}"] = measure(lambda d=data: decode(d), 2, n, lambda: None)

    if args.device == "cuda":
        torch.cuda.reset_peak_memory_stats()
    for version in ("v1", "v2"):
        manager = load(version, args.device)
        for crop in CROPS:
            rgb = decode(small_photo(crop))
            report["warm_inference"][f"{version}_{crop}"] = measure(
                lambda: predict(manager, version, crop, rgb), args.warmup, args.iterations, sync
            )
        transform = manager.get_predictor("cotton").transform if version == "v1" else manager.disease_tfs["cotton"]
        rgb = decode(small)
        report["preprocessing"][f"{version}_transform_small"] = measure(
            lambda: transform(rgb), args.warmup, args.iterations, lambda: None
        )
        report["model_versions"] = report.get("model_versions", {})
        report["model_versions"][version] = (
            {c: manager.registry[c]["model_name"] + "@" + manager.registry[c]["model_version"] for c in CROPS}
            if version == "v1" else {c: manager.model_versions(c) for c in CROPS}
        )
        del manager
    if args.device == "cuda":
        report["gpu_peak_allocated_mb"] = round(torch.cuda.max_memory_allocated() / 2**20, 1)
    report["http_request"] = http_stats(args.device, {"small": small, "phone": phone}, 3, slow)

    output = args.output or os.path.join(os.path.dirname(__file__), "results", f"{args.device}.json")
    os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)
    with open(output, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

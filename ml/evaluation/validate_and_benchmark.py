"""Error analysis, validation-only temperature scaling calibration, and CPU/CUDA benchmarking."""

import json
import os
import sys
import time
from collections import Counter, defaultdict

import numpy as np
import torch
import torch.nn.functional as F
from sklearn.metrics import confusion_matrix
from torch.utils.data import DataLoader

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ml.inference.predictor import CropDiseasePredictor
from ml.training.dataset import MetadataImageDataset, get_eval_transform, load_metadata_splits
from ml.training.train_baseline import build_model


def compute_ece(probs: np.ndarray, targets: np.ndarray, n_bins: int = 10) -> float:
    confs = probs.max(axis=1)
    preds = probs.argmax(axis=1)
    accs = (preds == targets).astype(np.float64)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        mask = (confs > bins[i]) & (confs <= bins[i + 1]) if i > 0 else (confs >= bins[i]) & (confs <= bins[i + 1])
        if mask.any():
            ece += (mask.sum() / len(targets)) * abs(accs[mask].mean() - confs[mask].mean())
    return float(ece)


def fit_temperature(val_logits: torch.Tensor, val_targets: torch.Tensor) -> float:
    """Optimize scalar temperature T > 0 on validation logits only."""
    log_t = torch.zeros(1, requires_grad=True)
    opt = torch.optim.LBFGS([log_t], lr=0.05, max_iter=100)

    def closure():
        opt.zero_grad()
        t = torch.exp(log_t).clamp(0.1, 10.0)
        loss = F.cross_entropy(val_logits / t, val_targets)
        loss.backward()
        return loss

    opt.step(closure)
    return round(float(torch.exp(log_t).clamp(0.1, 10.0).item()), 4)


def collect_logits(model, samples, device) -> tuple[torch.Tensor, torch.Tensor]:
    ds = MetadataImageDataset(samples, transform=get_eval_transform())
    loader = DataLoader(ds, batch_size=32, shuffle=False, num_workers=2)
    logits_list, targets_list = [], []
    model.eval()
    with torch.no_grad():
        for imgs, targets in loader:
            logits_list.append(model(imgs.to(device)).cpu())
            targets_list.append(targets)
    return torch.cat(logits_list, dim=0), torch.cat(targets_list, dim=0)


def benchmark_device(ckpt_path: str, cfg_path: str, dev_name: str, runs: int = 100) -> dict:
    dev = torch.device(dev_name)
    if dev_name == "cuda":
        torch.cuda.reset_peak_memory_stats(dev)
    pred = CropDiseasePredictor(ckpt_path, cfg_path, device=dev_name)
    dummy = torch.randn(1, 3, 224, 224, device=dev)
    with torch.no_grad():
        for _ in range(15):
            _ = pred.model(dummy)
        if dev_name == "cuda":
            torch.cuda.synchronize()
        t0 = time.perf_counter()
        for _ in range(runs):
            _ = pred.model(dummy)
        if dev_name == "cuda":
            torch.cuda.synchronize()
        t1 = time.perf_counter()
    lat_ms = round(((t1 - t0) / runs) * 1000.0, 3)
    gpu_mem_mb = round(torch.cuda.max_memory_allocated(dev) / (1024 * 1024), 2) if dev_name == "cuda" else None
    return {"latency_ms": lat_ms, "gpu_peak_mem_mb": gpu_mem_mb}


def main() -> None:
    eval_dir = os.path.join(_REPO_ROOT, "ml", "evaluation")
    models_dir = os.path.join(_REPO_ROOT, "ml", "models")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    err_lines = ["# Error Analysis — EfficientNet-B0 Baselines\n\n"]
    cal_lines = ["# Confidence Calibration Report (Validation-Only Temperature Scaling)\n\n"]
    bench_lines = ["# Inference Benchmark Report — EfficientNet-B0\n\n"]
    bench_lines.append("| Crop | File Size (MB) | Params (M) | CPU Latency (ms/img) | CUDA Latency (ms/img) | CUDA Peak Mem (MB) |\n")
    bench_lines.append("| --- | ---: | ---: | ---: | ---: | ---: |\n")

    for crop in ("cotton", "groundnut"):
        ckpt_p = os.path.join(models_dir, f"{crop}_efficientnet_b0_best.pt")
        cfg_p = os.path.join(models_dir, f"{crop}_efficientnet_b0_config.json")
        ckpt = torch.load(ckpt_p, map_location=device, weights_only=False)
        class_names = ckpt["class_names"]

        model = build_model("efficientnet_b0", len(class_names)).to(device)
        model.load_state_dict(ckpt["model_state_dict"])

        _, splits = load_metadata_splits(_REPO_ROOT, crop)
        val_logits, val_targets = collect_logits(model, splits["val"], device)
        test_logits, test_targets = collect_logits(model, splits["test"], device)

        # Error analysis on test set
        test_preds = test_logits.argmax(dim=1).numpy()
        test_y = test_targets.numpy()
        cm = confusion_matrix(test_y, test_preds)

        confused_pairs = []
        fp_counts = Counter()
        fn_counts = Counter()
        for i in range(len(class_names)):
            for j in range(len(class_names)):
                if i != j and cm[i, j] > 0:
                    confused_pairs.append((int(cm[i, j]), class_names[i], class_names[j]))
                    fn_counts[class_names[i]] += int(cm[i, j])
                    fp_counts[class_names[j]] += int(cm[i, j])
        confused_pairs.sort(reverse=True)

        err_lines.append(f"## {crop.title()} (`efficientnet_b0`, `n={len(test_y)}` test images)\n\n")
        err_lines.append(f"- **Total Test Errors:** `{int((test_preds != test_y).sum())}` / `{len(test_y)}` (`{(test_preds == test_y).mean()*100:.2f}%` accuracy)\n\n")
        err_lines.append("### Most Confused Class Pairs (`True -> Predicted`)\n")
        for cnt, t_cls, p_cls in confused_pairs:
            err_lines.append(f"- `{t_cls}` → `{p_cls}`: **{cnt}**\n")
        err_lines.append("\n### False Positives & False Negatives by Class\n")
        err_lines.append("| Class | Support | False Negatives | False Positives |\n| --- | ---: | ---: | ---: |\n")
        for idx, cname in enumerate(class_names):
            sup = int((test_y == idx).sum())
            err_lines.append(f"| `{cname}` | {sup} | {fn_counts[cname]} | {fp_counts[cname]} |\n")
        err_lines.append("\n")

        # Calibration (fit T on validation ONLY)
        T = fit_temperature(val_logits, val_targets)
        val_probs_before = F.softmax(val_logits, dim=1).numpy()
        val_probs_after = F.softmax(val_logits / T, dim=1).numpy()
        test_probs_before = F.softmax(test_logits, dim=1).numpy()
        test_probs_after = F.softmax(test_logits / T, dim=1).numpy()

        val_nll_b = float(F.cross_entropy(val_logits, val_targets))
        val_nll_a = float(F.cross_entropy(val_logits / T, val_targets))
        test_nll_b = float(F.cross_entropy(test_logits, test_targets))
        test_nll_a = float(F.cross_entropy(test_logits / T, test_targets))

        val_ece_b = compute_ece(val_probs_before, val_targets.numpy())
        val_ece_a = compute_ece(val_probs_after, val_targets.numpy())
        test_ece_b = compute_ece(test_probs_before, test_y)
        test_ece_a = compute_ece(test_probs_after, test_y)

        test_confs = test_probs_after.max(axis=1)
        low_conf_cnt = int((test_confs < 0.70).sum())
        low_conf_err = int(((test_confs < 0.70) & (test_preds != test_y)).sum())

        # Update config JSON with calibrated temperature
        with open(cfg_p, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        cfg["temperature"] = T
        cfg["low_confidence_threshold"] = 0.70
        with open(cfg_p, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)

        cal_lines.append(f"## {crop.title()} (`efficientnet_b0`)\n\n")
        cal_lines.append(f"- **Fitted Temperature (on `val/` only):** `T = {T}`\n")
        cal_lines.append(f"- **Validation NLL:** `{val_nll_b:.4f}` → `{val_nll_a:.4f}` | **Validation ECE:** `{val_ece_b:.4f}` → `{val_ece_a:.4f}`\n")
        cal_lines.append(f"- **Test NLL:** `{test_nll_b:.4f}` → `{test_nll_a:.4f}` | **Test ECE:** `{test_ece_b:.4f}` → `{test_ece_a:.4f}`\n")
        cal_lines.append(f"- **Test Confidence Distribution (calibrated):** mean=`{test_confs.mean():.4f}`, median=`{np.median(test_confs):.4f}`, min=`{test_confs.min():.4f}`\n")
        cal_lines.append(f"- **Low-Confidence Flag (`< 0.70`):** `{low_conf_cnt}` / `{len(test_y)}` test predictions (`{low_conf_err}` of which were misclassified). Confidence is a relative model score, not a guaranteed probability of correctness.\n\n")

        # Benchmark CPU and CUDA
        cpu_b = benchmark_device(ckpt_p, cfg_p, "cpu")
        cuda_b = benchmark_device(ckpt_p, cfg_p, "cuda") if torch.cuda.is_available() else {"latency_ms": "N/A", "gpu_peak_mem_mb": "N/A"}
        size_mb = round(os.path.getsize(ckpt_p) / (1024 * 1024), 2)
        params_m = round(sum(p.numel() for p in model.parameters()) / 1e6, 2)
        bench_lines.append(
            f"| {crop.title()} | {size_mb} | {params_m} | {cpu_b['latency_ms']} | {cuda_b['latency_ms']} | {cuda_b['gpu_peak_mem_mb']} |\n"
        )

    err_lines.append("## Unseen Field-Image Evaluation Limitation\n")
    err_lines.append("- No independent Cotton or Groundnut field photographs exist outside the Mendeley datasets in `ml/datasets/raw/` (PlantDoc covers 13 other species). Real-world field validation on independent farm photos remains a required next step before production deployment.\n")

    with open(os.path.join(eval_dir, "error-analysis.md"), "w", encoding="utf-8") as f:
        f.writelines(err_lines)
    with open(os.path.join(eval_dir, "calibration-report.md"), "w", encoding="utf-8") as f:
        f.writelines(cal_lines)
    with open(os.path.join(eval_dir, "inference-benchmark.md"), "w", encoding="utf-8") as f:
        f.writelines(bench_lines)

    # Smoke test reusable predictors
    from ml.inference import load_cotton_predictor, load_groundnut_predictor
    cp = load_cotton_predictor("cpu")
    gp = load_groundnut_predictor("cpu")
    _, c_splits = load_metadata_splits(_REPO_ROOT, "cotton")
    _, g_splits = load_metadata_splits(_REPO_ROOT, "groundnut")
    print("COTTON_SAMPLE_PRED:", cp.predict(c_splits["test"][0][0]), flush=True)
    print("GROUNDNUT_SAMPLE_PRED:", gp.predict(g_splits["test"][0][0]), flush=True)
    print("VALIDATION_AND_BENCHMARK_COMPLETE", flush=True)


if __name__ == "__main__":
    main()

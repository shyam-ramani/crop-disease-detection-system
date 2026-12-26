# E5-B5 Inference Parity Report

**Date:** 2026-12-25  
**Inference Wrapper:** [exported_inference.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/exported_inference.py)  
**Parity Test Suite:** [test_inference_parity.py](file:///c:/Users/Lenovo/smart-crop-health/ml/experiments/e5b2/test_inference_parity.py)

---

## 1. Test Execution Summary

```powershell
ml\.venv\Scripts\python.exe -m unittest -v ml/experiments/e5b2/test_inference_parity.py
```

- **Result:** **`4/4` tests passed (`Ran 4 tests in 1.348s - OK`)** on CPU (`device="cpu"`).

---

## 2. Parity Verification Matrix

| Requirement | Test Coverage | Measured Result |
| :--- | :--- | :--- |
| 1. Equivalent predictions (original vs exported) | `test_cpu_disease_and_ood_parity_with_original_experiments`, `test_cpu_crop_gate_parity` | **PASS** (`atol=1e-5` across all class probabilities; identical predicted class) |
| 2. Identical class ordering | Asserts `cfg["class_names"] == ckpt["class_names"]` for Cotton (`10`), Groundnut (`8`), Gate (`4`) | **PASS** |
| 3. Identical preprocessing | `Resize(256, BILINEAR) -> CenterCrop(224) -> ToTensor -> ImageNetNormalize` | **PASS** |
| 4. Identical temperature scaling | Verifies `0.6496` (Cotton E3-A), `0.8007` (Groundnut E4), `1.6212` (Weighted Gate) | **PASS** (`places=6`) |
| 5. Energy & Mahalanobis parity | Compares `ExportedReliabilityBundle` `energy_t` (`places=5`) & `mahalanobis` (`places=4`) against `ml/experiments/e5/run_e5.py` helpers | **PASS** |
| 6. Threshold decisions match validation eval | Verifies `combined_ood_score > threshold_val95` & Quality Gate `blur_min = 76.094838` | **PASS** |
| 7. CPU inference works | All parity tests execute with `ExportedReliabilityBundle(..., device="cpu")` | **PASS** |
| 8. Missing/corrupted artifacts fail safely | Tests missing directory (`FileNotFoundError`) and corrupted `.pt` file (`Exception` raised cleanly) | **PASS** |

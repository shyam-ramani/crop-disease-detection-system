# Smart Crop Health — Full Dataset Audit Scripts

Non-destructive, research-grade audit suite covering **Chilli, Groundnut, Wheat, Tomato, Cotton**, and **PlantDoc**.

## Dependencies
- Python 3.10+
- `Pillow` (`pip install pillow`)
- `matplotlib` (`pip install matplotlib`)

## How to Run
From the repository root (`C:\Users\Lenovo\smart-crop-health`):

```bash
python ml/datasets/audit_scripts/run_full_audit.py
```

## Outputs (`ml/datasets/reports/`)
- `master-dataset-inventory.md`
- `dataset-audit-report.md`
- `class-distribution.csv`
- `duplicate-report.csv`
- `corrupted-images-report.csv`
- `dataset-comparison.md`
- `crop-selection-recommendation.md`
- `plots/*.png`

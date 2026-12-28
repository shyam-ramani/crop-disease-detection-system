# X3 Accuracy Improvement Workspace (`ml/experiments/x3_accuracy`)

Isolated research pipeline for improving Cotton & Groundnut disease detection accuracy and real-world generalization without modifying:
- `ml/models/` (frozen V1 & unused ResNet18)
- `ml/v3_candidate/` (frozen X0/X1/X2)
- `ml/experiments/e1..e10/` (frozen V2 / historical work)
- `ml/experiments/v3_shared_x3/data/` (locked X3 manifests, read-only)
- `ai-service/`, backend, or frontend

Large checkpoints and training outputs go to `D:\SmartCropHealth_X3_Runs\`.

## Scripts
- `phase1_audit.py` — Complete dataset re-audit (quality, duplicates, conflicts, class/source bias)
- `phase2_clean.py` — Non-destructive cleaning & quarantine manifest builder
- `phase3_split_verify.py` — Leakage-resistant split verification (`split_v1` + folds `D1`/`D2`)
- `smoke_test_x3a.py` — Resource-gated FP32 smoke test & benchmark (EfficientNet-B0 & ResNet18)

# Confidence Calibration Report (Validation-Only Temperature Scaling)

## Cotton (`efficientnet_b0`)

- **Fitted Temperature (on `val/` only):** `T = 1.0989`
- **Validation NLL:** `0.0369` → `0.0365` | **Validation ECE:** `0.0079` → `0.0073`
- **Test NLL:** `0.1025` → `0.0972` | **Test ECE:** `0.0132` → `0.0133`
- **Test Confidence Distribution (calibrated):** mean=`0.9844`, median=`0.9996`, min=`0.4786`
- **Low-Confidence Flag (`< 0.70`):** `9` / `492` test predictions (`3` of which were misclassified). Confidence is a relative model score, not a guaranteed probability of correctness.

## Groundnut (`efficientnet_b0`)

- **Fitted Temperature (on `val/` only):** `T = 1.4766`
- **Validation NLL:** `0.1677` → `0.1494` | **Validation ECE:** `0.0225` → `0.0044`
- **Test NLL:** `0.2077` → `0.1807` | **Test ECE:** `0.0379` → `0.0155`
- **Test Confidence Distribution (calibrated):** mean=`0.9436`, median=`0.9946`, min=`0.4030`
- **Low-Confidence Flag (`< 0.70`):** `43` / `712` test predictions (`23` of which were misclassified). Confidence is a relative model score, not a guaranteed probability of correctness.


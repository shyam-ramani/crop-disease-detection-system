# Cotton & Groundnut Baseline Model Comparison

- **Evaluation Device:** `cuda`
- **Limitations:** High test-set accuracy on curated research datasets does not guarantee real-world generalization across unseen farm lighting, camera sensors, or regional varieties.

| Crop | Architecture | Test Acc | Macro F1 | Size (MB) | Latency (ms/img) |
| --- | --- | ---: | ---: | ---: | ---: |
| Cotton | `resnet18` | 0.9695 | **0.9677** | 42.73 | 4.396 |
| Cotton | `efficientnet_b0` | 0.9797 | **0.9791** | 15.63 | 12.254 |
| Groundnut | `resnet18` | 0.9157 | **0.9258** | 42.73 | 3.304 |
| Groundnut | `efficientnet_b0` | 0.9284 | **0.9402** | 15.62 | 11.284 |

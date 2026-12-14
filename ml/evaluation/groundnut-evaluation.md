# Groundnut Baseline Model Evaluation (Untouched Test Set)

| Model | Best Epoch | Val Macro F1 | Test Acc | Macro Prec | Macro Recall | Macro F1 | Size (MB) | Params (M) | Latency (ms/img) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `resnet18` | 8 | 0.9402 | 0.9157 | 0.9375 | 0.9173 | **0.9258** | 42.73 | 11.18 | 3.304 |
| `efficientnet_b0` | 16 | 0.9611 | 0.9284 | 0.9461 | 0.9359 | **0.9402** | 15.62 | 4.02 | 11.284 |

## resnet18

- Confusion matrix: `ml\evaluation\groundnut_resnet18_cm.png`

```text
                      precision    recall  f1-score   support

alternaria_leaf_spot     1.0000    0.9091    0.9524        66
     early_leaf_spot     0.8621    0.7576    0.8065       132
             healthy     0.8835    0.9607    0.9205       229
      late_leaf_spot     0.9810    0.9904    0.9856       104
  leaf_spot_combined     0.9275    0.9846    0.9552        65
nutrition_deficiency     0.8679    0.9200    0.8932        50
       rosette_virus     1.0000    0.9333    0.9655        15
                rust     0.9783    0.8824    0.9278        51

            accuracy                         0.9157       712
           macro avg     0.9375    0.9173    0.9258       712
        weighted avg     0.9167    0.9157    0.9146       712

```

## efficientnet_b0

- Confusion matrix: `ml\evaluation\groundnut_efficientnet_b0_cm.png`

```text
                      precision    recall  f1-score   support

alternaria_leaf_spot     0.9844    0.9545    0.9692        66
     early_leaf_spot     0.8661    0.8333    0.8494       132
             healthy     0.9118    0.9476    0.9293       229
      late_leaf_spot     0.9717    0.9904    0.9810       104
  leaf_spot_combined     0.9683    0.9385    0.9531        65
nutrition_deficiency     0.8889    0.9600    0.9231        50
       rosette_virus     1.0000    1.0000    1.0000        15
                rust     0.9778    0.8627    0.9167        51

            accuracy                         0.9284       712
           macro avg     0.9461    0.9359    0.9402       712
        weighted avg     0.9289    0.9284    0.9281       712

```

## Special Label Notes
- `leaf_spot_combined` is kept separate from `early_leaf_spot` and `late_leaf_spot`.
- `rosette_virus` has limited original samples (`15` test images); monitor its per-class F1 carefully.

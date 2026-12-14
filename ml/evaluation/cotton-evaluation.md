# Cotton Baseline Model Evaluation (Untouched Test Set)

| Model | Best Epoch | Val Macro F1 | Test Acc | Macro Prec | Macro Recall | Macro F1 | Size (MB) | Params (M) | Latency (ms/img) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `resnet18` | 13 | 0.9845 | 0.9695 | 0.9716 | 0.9641 | **0.9677** | 42.73 | 11.18 | 4.396 |
| `efficientnet_b0` | 9 | 0.9909 | 0.9797 | 0.9810 | 0.9781 | **0.9791** | 15.63 | 4.02 | 12.254 |

## resnet18

- Confusion matrix: `ml\evaluation\cotton_resnet18_cm.png`

```text
                         precision    recall  f1-score   support

   alternaria_leaf_spot     1.0000    0.9615    0.9804        26
       bacterial_blight     0.9275    0.9552    0.9412        67
             curl_virus     1.0000    0.9844    0.9921        64
          fusarium_wilt     0.9574    0.9375    0.9474        48
                healthy     0.9846    1.0000    0.9922        64
herbicide_growth_damage     1.0000    1.0000    1.0000        42
    leaf_hopper_jassids     0.9394    0.9394    0.9394        33
         leaf_reddening     0.9773    0.9885    0.9829        87
       leaf_variegation     1.0000    0.9444    0.9714        18
      verticillium_wilt     0.9302    0.9302    0.9302        43

               accuracy                         0.9695       492
              macro avg     0.9716    0.9641    0.9677       492
           weighted avg     0.9698    0.9695    0.9695       492

```

## efficientnet_b0

- Confusion matrix: `ml\evaluation\cotton_efficientnet_b0_cm.png`

```text
                         precision    recall  f1-score   support

   alternaria_leaf_spot     1.0000    0.9231    0.9600        26
       bacterial_blight     0.9846    0.9552    0.9697        67
             curl_virus     1.0000    1.0000    1.0000        64
          fusarium_wilt     1.0000    0.9792    0.9895        48
                healthy     0.9846    1.0000    0.9922        64
herbicide_growth_damage     1.0000    1.0000    1.0000        42
    leaf_hopper_jassids     0.9697    0.9697    0.9697        33
         leaf_reddening     0.9770    0.9770    0.9770        87
       leaf_variegation     1.0000    1.0000    1.0000        18
      verticillium_wilt     0.8936    0.9767    0.9333        43

               accuracy                         0.9797       492
              macro avg     0.9810    0.9781    0.9791       492
           weighted avg     0.9805    0.9797    0.9798       492

```

## Special Label Notes
- `leaf_reddening` and `leaf_variegation` are uncertain/mixed stress labels (not confirmed infectious diseases).
- `herbicide_growth_damage` is abiotic stress.

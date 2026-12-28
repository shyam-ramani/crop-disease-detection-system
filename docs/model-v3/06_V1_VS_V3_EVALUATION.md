# V1 and V3 on the same photos

For: Member 1, the project lead and reviewers. Date: 27 December 2026.

**V3 X2 gives far fewer wrong names than V1. But on a source that it has never seen, it achieves this by holding back almost everything. It is safer there, not better at naming diseases.**

"Named" means that the user would see a class name. "Held back" means HOLD or UNKNOWN. V1 uses its released limit of 0.70. V3 needs three things:
enough confidence, a picture that belongs to the chosen crop, and an answer strong enough compared with known photos. All limits come from tuning photos.

## 1. Photos whose class both models know

| Photos | System | Right class before limits | Macro F1 | Named and right | Named and wrong | Held back | Wrong among named |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Familiar sources, cotton (485) | V1 as released | 98.1 % | 0.982 | 471 | **4** | 10 | 0.8 % |
| Familiar sources, cotton (485) | V3 X2 | 98.6 % | 0.988 | 435 | **3** | 47 | 0.7 % |
| Familiar sources, groundnut (697) | V1 as released | 91.7 % | 0.928 | 609 | **40** | 48 | 6.2 % |
| Familiar sources, groundnut (697) | V3 X2 | 90.2 % | 0.917 | 541 | **26** | 130 | 4.6 % |
| Pakistan holdout, cotton (98) | V1 as released | 31.6 % | 0.367 | 19 | **45** | 34 | 70.3 % |
| Pakistan holdout, cotton (98) | V3 X2 | 100.0 % | 1.000 | 93 | **0** | 5 | 0.0 % |
| Kenya holdout, groundnut (92) | V1 as released | 33.7 % | 0.364 | 7 | **18** | 67 | 72.0 % |
| Kenya holdout, groundnut (92) | V3 X2 | 91.3 % | 0.897 | 77 | **6** | 9 | 7.2 % |
| Outside source 6hm6pc3y43, cotton (58) | V1 as released | 29.3 % | 0.315 | 14 | **37** | 7 | 72.5 % |
| Outside source 6hm6pc3y43, cotton (58) | V3 X2 | 36.2 % | 0.405 | 1 | **0** | 57 | 0.0 % |
| Outside healthy cotton leaves (500) | V1 as released | 92.2 % | 0.959 | 435 | **11** | 54 | 2.5 % |
| Outside healthy cotton leaves (500) | V3 X2 | 99.0 % | 0.995 | 178 | **0** | 322 | 0.0 % |

- **Familiar sources:** both are about equally good. V3 holds back more: 177 of 1,182 photos, V1 58.
- **Holdout from Kenya and Pakistan:** a large gain, because X2 learned from other photos of the same two sources. This shows that new data helps.
  It does not show that V3 works in a third place.
- **Outside source 6hm6pc3y43:** the honest test. V3 names 1 of 58 photos. Before limits only 36.2 % are right, V1 29.3 %.
- **Outside healthy leaves:** V1 calls 11 of 500 diseased. V3 calls none diseased, but holds back 322.

## 2. The same models without the two new sources

X0 and X1 never saw Kenya or Pakistan.

| Photos | System | Right class before limits | Macro F1 | Named and right | Named and wrong | Held back | Wrong among named |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pakistan holdout, cotton (98) | V3 X0 | 36.7 % | 0.343 | 7 | **1** | 90 | 12.5 % |
| Pakistan holdout, cotton (98) | V3 X1 | 34.7 % | 0.385 | 8 | **1** | 89 | 11.1 % |
| Kenya holdout, groundnut (92) | V3 X0 | 20.6 % | 0.129 | 0 | **0** | 92 | none |
| Kenya holdout, groundnut (92) | V3 X1 | 48.9 % | 0.423 | 0 | **0** | 92 | none |

**They hold back nearly everything from the unknown places.** Stronger picture changes alone (X1) did not solve this. More sources did.

## 3. Photos for which every name is wrong

The numbers are wrong names given to the user.

| Photos | Number | V1 | V3 X0 | V3 X1 | V3 X2 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unknown cotton disease | 65 | 54 | 0 | 0 | 0 |
| Unknown groundnut disease (web blotch) | 116 | 59 | 0 | 0 | 50 |
| Groundnut leaf, asked as cotton, familiar | 697 | 425 | 0 | 0 | 0 |
| Cotton leaf, asked as groundnut, familiar | 485 | 198 | 0 | 0 | 0 |
| Groundnut leaf, asked as cotton, new sources | 249 | 135 | 0 | 0 | 0 |
| Cotton leaf, asked as groundnut, new sources | 221 | 69 | 2 | 2 | 0 |
| Chilli, tomato and others, asked as cotton | 300 | 190 | 0 | 0 | 0 |
| Chilli, tomato and others, asked as groundnut | 300 | 147 | 0 | 0 | 0 |
| Wheat, asked as cotton | 300 | 15 | 0 | 0 | 0 |
| Wheat, asked as groundnut | 300 | 7 | 0 | 0 | 0 |
| No crop leaf, asked as cotton | 134 | 33 | 0 | 0 | 0 |
| No crop leaf, asked as groundnut | 134 | 34 | 0 | 0 | 0 |

- **Wrong crop:** V1 gave a name to 827 of 1,652 photos, V3 X2 to 0.
- **Unknown disease: V3 X2 is still unsafe.** It names 50 of 116 web blotch photos, mostly as early leaf spot. V1 names 59. The difference is
  -7.8 points (-21.6 to +5.1), so it may be chance. X0 and X1 name none, but they also refuse almost all Kenya photos.
  **Once a place becomes familiar, a new disease from that place is accepted more easily.**
- "0 wrong" does not mean "never wrong". With 0 of 300 photos, up to about 1 in 100 is still possible.

## 4. Special cases (not in the numbers above)

| Photos | V1 | V3 X2 |
| --- | --- | --- |
| Rosette from Kenya (41). V1 has this class, V3 does not | 33 held back, 2 called rosette, 6 other names | 23 held back, **18 wrong names** |
| Leaf curl with sooty mould (170) | 103 held back, 8 called leaf curl, 59 other names | 92 held back, 78 called leaf curl. The mould is never mentioned |
| Diseased cotton leaves, disease not named (356) | 176 held back, 52 called healthy, 128 a disease name that cannot be checked | 352 held back, 4 called healthy |

## 5. Is V3 only more careful, or does it know more?

The limits are ignored here. The photos are sorted by how sure each model is. All photos are from new sources with known classes.

| Crop | Model | Wrong among the surest 25 % | Surest 50 % | All | Known above strange photos (0.5 is chance) |
| --- | --- | ---: | ---: | ---: | ---: |
| cotton | V1 as released | 71.8 % | 79.5 % | 69.2 % | 0.63 |
| cotton | V3 X0 | 30.8 % | 50.0 % | 57.7 % | 0.70 |
| cotton | V3 X1 | 43.6 % | 53.8 % | 64.1 % | 0.67 |
| cotton | V3 X2 | 0.0 % | 0.0 % | 23.7 % | 0.92 |
| groundnut | V1 as released | 73.9 % | 56.5 % | 66.3 % | 0.46 |
| groundnut | V3 X0 | 39.1 % | 60.9 % | 79.3 % | 0.45 |
| groundnut | V3 X1 | 34.8 % | 37.0 % | 51.1 % | 0.51 |
| groundnut | V3 X2 | 0.0 % | 2.2 % | 8.7 % | 0.93 |

X2 really knows more about the two added sources. X0 and X1 are better than V1, but still wrong far too often.
V1 with limits set in the same way as V3 is worse than V1 as released on strange photos, so V3's gain does not come from kinder limits.

## 6. Per class on familiar sources (precision / recall / F1, before limits)

| Cotton class | Photos | V1 | V3 X2 |
| --- | ---: | --- | --- |
| alternaria_leaf_spot | 20 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| bacterial_blight | 66 | 0.97 / 0.98 / 0.98 | 0.93 / 1.00 / 0.96 |
| curl_virus | 64 | 1.00 / 0.98 / 0.99 | 1.00 / 1.00 / 1.00 |
| fusarium_wilt | 48 | 1.00 / 0.94 / 0.97 | 1.00 / 0.98 / 0.99 |
| healthy | 64 | 0.97 / 1.00 / 0.98 | 1.00 / 1.00 / 1.00 |
| herbicide_growth_damage | 42 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| leaf_hopper_jassids | 33 | 0.94 / 0.97 / 0.96 | 0.97 / 0.97 / 0.97 |
| leaf_reddening | 87 | 0.99 / 0.99 / 0.99 | 0.99 / 0.97 / 0.98 |
| leaf_variegation | 18 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| verticillium_wilt | 43 | 0.95 / 0.95 / 0.95 | 1.00 / 0.95 / 0.98 |

| Groundnut class | Photos | V1 | V3 X2 |
| --- | ---: | --- | --- |
| alternaria_leaf_spot | 66 | 1.00 / 0.98 / 0.99 | 0.98 / 0.97 / 0.98 |
| early_leaf_spot | 132 | 0.90 / 0.73 / 0.80 | 0.87 / 0.70 / 0.78 |
| healthy | 229 | 0.85 / 0.97 / 0.91 | 0.84 / 0.96 / 0.90 |
| late_leaf_spot | 104 | 0.97 / 0.99 / 0.98 | 0.98 / 0.95 / 0.97 |
| leaf_spot_combined | 65 | 1.00 / 0.94 / 0.97 | 0.97 / 0.89 / 0.93 |
| nutrition_deficiency | 50 | 0.90 / 0.94 / 0.92 | 0.90 / 0.94 / 0.92 |
| rust | 51 | 0.98 / 0.86 / 0.92 | 0.94 / 0.96 / 0.95 |

**Early leaf spot is the weakest class in both models.** About 30 of 100 are missed, and many are called healthy.

## 7. Healthy and diseased, confidence and picture quality

| Measure | V1 | V3 X2 |
| --- | ---: | ---: |
| Healthy leaf named as diseased, familiar cotton / groundnut | 0.0 % / 1.8 % | 0.0 % / 0.9 % |
| Diseased leaf named as healthy, familiar cotton / groundnut | 0.2 % / 5.8 % | 0.0 % / 3.4 % |
| Gap between confidence and truth (ECE), familiar cotton / groundnut | 0.008 / 0.032 | 0.013 / 0.007 |
| The same, outside source 6hm6pc3y43 | 0.628 | 0.414 |

On the outside source the confidence of both models is far too high. **It must not be shown as a chance of being right.**

248 photos from new sources were also darkened and strongly blurred by software:

| Photos | V1 right / wrong names | V3 X2 right / wrong names |
| --- | ---: | ---: |
| Unchanged | 40 / 100 | 171 / 6 |
| Dark | 56 / 68 | 122 / 10 |
| Strong blur | 4 / 48 | 4 / 3 |

Real blurred photos are too few to measure (11 in the familiar test).

## 8. A weakness found by accident

In the first run V3 got pictures that were reduced in another way. The eye cannot see the difference. Yet the right answers on familiar groundnut fell from
90.2 % to 82.3 %. **V3 depends too much on fine picture details.** A phone app that reduces photos itself could change its answers.

All numbers, with confusion matrices and confidence distributions: [evaluation.json](../../ml/v3_candidate/results/evaluation.json).

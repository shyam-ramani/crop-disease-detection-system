# V3 shared disease model (X3): dataset and split audit

For: the Project Lead and Member 2. Date: 27 December 2026.

**Status: phases A, B and C are prepared. The two-member review has not been done. Nothing is trained.**

> 1. The files are usable: 12,927 of 12,927 photos are present and unchanged.
> 2. The labels are usable for research, not for a claim about farms. No expert has confirmed them.
> 3. The new split separates whole collections from the main test. No file, recorded group or known shooting series is shared.
> 4. Inside the familiar collections the proof is strong for SAR-CLD, fair for collection 10361 and weak for Ripon.
> 5. There is not enough independent data for the 85 percent target. Eight of 16 classes have no unseen photos at all.
> 6. The review is not needed before the first training. It is needed before the locked tests are opened.

## 1. Files and copies

| Check | Result |
|---|---|
| Listed photos present, same checksum | 12,927 of 12,927 (two have an unreadable header, but the picture opens) |
| Same photo published with two labels | 67 photos in 33 groups, plus one related photo with a third label |
| Mirrored or turned copies | 1,007 pairs found. 66 were not in a recorded group. None crosses from training into a test |
| Same photo in two collections | One: the cotton collections 6hm6pc3y43 and Zenodo 17011709 share an identical file |
| Original photos changed | None |

These two cotton collections also have 20 very similar pairs. **They must be counted as one independent collection, not two.** Earlier reports counted them separately.

## 2. Labels

| Collection | Photos | Label problem |
|---|---|---|
| SAR-CLD, cotton | 2,137 | 10 photos have two labels. All taken with one camera on four days |
| Ripon, cotton | 1,373 | 51 photos have two labels. Licence sources disagree |
| 10361, groundnut | 3,058 | Several early leaf spot photos look healthy to the models. The class almost follows the shooting run |
| 1720, groundnut | 1,720 | Combined class, disputed rosette, licence sources disagree. No order and no times |
| Kenya, groundnut | 630 | 4 photos have two labels |
| CoSEV, cotton | 485 | 170 photos show two conditions |
| 6hm6pc3y43, cotton | 132 | Place not stated. Almost all disease photos are from one series |
| Zenodo 17011709, cotton | 858 | Origin unclear. 357 photos name no disease |

All labels are those of the publishers. None was changed.

## 3. Shooting series

Earlier we wrote that neighbouring file numbers prove nothing alone. That is now improved: we measured whether photos with close numbers look alike.

| Collection | What we know | How the parts are separated |
|---|---|---|
| SAR-CLD | Camera times: six series on four days | **Strong.** Whole days: training 2 days, val 1 day, test 1 day |
| 10361 | Close numbers look alike, and gaps show 25 runs | **Fair.** Whole runs of numbers. No times exist |
| Ripon | Close numbers look alike, but there are no gaps | **Weak.** Blocks of numbers, with 20 photos left out between blocks |
| 1720 | Numbers say nothing, no times | **Impossible.** Training only |
| Kenya, CoSEV, 6hm6pc3y43, Zenodo | Not needed | **Strong.** The whole collection is test only |

Photos across two parts that look very similar (0.85 or more) were removed from the part nearer to training. On SAR-CLD, where the times are known, only about 3 of 100,000 unrelated pairs reach this limit. But it finds only 15 percent of the photos taken within 10 seconds. So it supports the split, and cannot prove it.

## 4. The split

| Part | Photos | Use |
|---|---|---|
| Training | 4,320 | Learning |
| Val | 964 | Watching, and limits |
| Familiar-source test | 1,116 | Locked |
| Unseen-collection test | 1,309 | Locked. The main result |
| Unknown disease test | 340 | Locked: cercospora, grey mildew, leaf enation, web blotch, rosette |
| Two conditions test | 170 | Locked |
| Disease not named by the publisher | 356 | Locked. Healthy or diseased only |
| Other crop test | 2,400 | Locked: tomato, chilli, wheat, and PlantDoc leaves |
| Non-leaf test | 134 | Locked |
| Review first | 68 | Labels contradict each other |
| Your decision first | 432 | Combined leaf spot |
| Not used | 1,318 | Mostly related to a test or val photo |

95 of the 340 unknown photos are rosette from collection 1720, which is also in training. They are marked, and must be reported separately.

### Did it remove the leak?

| Between training and | Same file | Same recorded group | Same known series | Middle likeness of the nearest training photo |
|---|---|---|---|---|
| Val | 0 | 0 | 0 | 0.78 |
| Familiar-source test | 0 | 0 | 0 | 0.76 |
| Unseen-collection test | 0 | 0 | 0 | 0.67 |
| Old X2 familiar test, for comparison | | | | 0.86 |

In the old split, 313 of 319 SAR-CLD test photos had a training photo with the same label taken within 10 seconds. Now they are on different days.

What remains: the familiar test still shares collections, cameras and possibly fields with training. Its score must never be called an estimate for farms.

## 5. Is there enough independent data?

**For controlled experiments: yes. For the proposed targets: no.**

| Class | Training | Val | Familiar test | Unseen test | Unseen collections |
|---|---|---|---|---|---|
| cotton/alternaria_leaf_spot | 87 | 12 | 12 | 18 | 1 |
| cotton/bacterial_blight | 309 | 17 | 62 | 22 | 1 |
| cotton/curl_virus | 156 | 26 | 243 | 150 | 1 |
| cotton/fusarium_wilt | 174 | 37 | 32 | 0 | 0 |
| cotton/healthy | 122 | 127 | 38 | 660 | 2 |
| cotton/herbicide_growth_damage | 280 | 0 | 0 | 0 | 0 |
| cotton/leaf_hopper_jassids | 74 | 148 | 0 | 0 | 0 |
| cotton/leaf_reddening | 163 | 184 | 230 | 0 | 0 |
| cotton/leaf_variegation | 97 | 0 | 18 | 0 | 0 |
| cotton/verticillium_wilt | 115 | 20 | 40 | 0 | 0 |
| groundnut/alternaria_leaf_spot | 436 | 0 | 0 | 0 | 0 |
| groundnut/early_leaf_spot | 530 | 117 | 115 | 116 | 1 |
| groundnut/healthy | 754 | 151 | 133 | 165 | 1 |
| groundnut/late_leaf_spot | 484 | 97 | 94 | 88 | 1 |
| groundnut/nutrition_deficiency | 193 | 28 | 99 | 0 | 0 |
| groundnut/rust | 346 | 0 | 0 | 90 | 1 |

| Proposed target | Can this data answer it? |
|---|---|
| Unseen macro F1 of 85 percent | `NOT_ESTABLISHED` for all 16 classes. Can be measured for eight. With 18 photos, 85 percent could mean 63 to 95 percent |
| Wrong crop accepted, at most 2 percent | Measurable for tomato, chilli, wheat and the PlantDoc leaves. Not for other crops |
| Unknown disease accepted, at most 5 percent | Only for five conditions. Cotton has 88 such photos from two collections |
| High-confidence precision of 95 percent | Measurable for the eight classes only |
| Source leakage zero | Met for the unseen test. Not provable inside Ripon |
| Picture step mismatch zero | Not tested yet. Needs the training code |

More limits:

- Three classes cannot be tested at all: herbicide damage and groundnut alternaria have only training photos, and jassids has only val photos.
- Healthy cotton has 122 training photos, 11 of them from Ripon. The rest left because they look too much like test or val photos. We did not relax the rule.
- One unseen collection for each disease is one place and one set of cameras. It shows whether the model transfers there, not everywhere.
- **No test here is fresh.** Earlier models were already measured on all four unseen collections, and this plan was written with that knowledge. Final proof needs new photos from new farms.
- 948 of the familiar test photos were in V1's own training or val list. V1 and X3 may only be compared on the unseen collections.

## 6. Development folds

The locked tests must not guide the choice between experiments. So two folds leave out whole training collections.

| Fold | Left out of training | Classes that can be compared |
|---|---|---|
| D1 | SAR-CLD and 1720 | Cotton blight, cotton healthy, groundnut healthy, groundnut rust |
| D2 | Ripon and 10361 | The same four |

Weak spots: only four classes, 11 healthy cotton photos for training in D1, and 20 healthy cotton photos for testing in D2. Collections 10361 and 1720 also look alike (710 similar pairs), so groundnut in the folds is easier than a really new place.

## 7. The review package

| Reason for the choice | Photos |
|---|---|
| Same photo published with two labels | 33 |
| Two models agree on another answer | 34 |
| Early leaf spot called healthy by a model | 12 |
| Random photos for comparison | 17 |
| **Total** | **96** |

- It is outside Git, on the computer of the Project Lead. Nothing was sent.
- Each member has a separate folder, with other codes and another order.
- Camera data and file names are removed. The page shows no label, model answer, source or reason.
- A few groundnut photos show the logo of a phone brand inside the picture. We did not paint over it.
- The key is in a separate folder. Please do not open it, or the earlier list of doubtful labels, before both members have finished.
- The results are called `TEAM_AGREED`, `UNRESOLVED` or `CANNOT_DETERMINE`. They are not expert opinions, and the tool changes no label.

### Is it needed before training?

No. The contradictory photos are already out of training. Of the other doubtful photos in the package, 12 are among the 4,320 training photos (0.3 percent).

It is needed before the locked tests are opened: 19 of the doubtful photos are in the unseen test and 6 in the familiar test. These were chosen because models disagreed with the label. Changing only such labels would make models look better than they are. So results must be reported twice, with the publisher labels and with the team labels.

The review cannot tell us how many labels are wrong in the whole dataset. The 17 random photos are too few for that.

## 8. Fixed files

The lists are read-only, and [manifest_hashes.json](../../../../ml/experiments/v3_shared_x3/data/manifest_hashes.json) holds their SHA-256 values. The loader refuses a changed list. It refuses training while the plan is not approved, and it refuses the test list until a final choice is written down.

Three drafts were replaced before this version. Reasons: late leaf spot had only 4 val photos, the folds did not use the likeness rule, and one photo related to a contradictory pair was still in training. No model had been trained or tested on any draft.

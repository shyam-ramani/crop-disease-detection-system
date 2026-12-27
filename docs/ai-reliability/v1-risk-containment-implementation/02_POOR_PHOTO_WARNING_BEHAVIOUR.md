# 02. What happens with a poor photo

For the AI team and Member 2. 26 December 2026. V1.

> **The service finds no more poor photos than before. It now says clearly when it finds one.**

## Before and now

A blurred photo with a sure label, for example "late leaf spot" with 0.90:

| Field | Before | Now |
| --- | --- | --- |
| `prediction_status` | `REVIEW_REQUIRED` | Same |
| `decision_reasons`, `quality_warnings` | `["BLURRY"]` | Same |
| `displayable_class` | Empty | Same |
| `predicted_class`, `confidence` | `late_leaf_spot`, 0.90 | Same. For reviewers only |
| `advisory_message` | **Empty** | **What is wrong, and what to do** |
| `low_confidence` | **false** | **true** |
| `do_not_rely_on_prediction` | – | **true** |
| `crop_identity_checked` | – | false |

| Photo | Message starts with |
| --- | --- |
| Blurred | "The photo is not sharp enough." |
| Too dark | "The photo is too dark.", often with "not sharp enough and" |
| Too bright | "The photo is too bright.", often with "not sharp enough and" |

It continues: "This result is not reliable. Take another sharp photo of one leaf in daylight, or ask an agricultural expert. Do not spray based only on this result."

An uncertain label on a poor photo keeps its status, but gets the same message instead of the general one.

## Effect in the real chain

Real V1, the backend's own client and advice code, a blurred copy of a groundnut test photo:

| | Before | Now |
| --- | --- | --- |
| Advice | **Verified** | Unverified, with a warning first |
| Severity | Asks for field observations | Not determined, because the result is uncertain |
| Name on the screen | Late Leaf Spot | **Still Late Leaf Spot.** Only Member 2 can change this |

## Effect on real photos

| Check | Result |
| --- | --- |
| Label, status and confidence, before and now | Same for 572 of 572 real photos |
| Fair photos of the right crop that now get the flag although V1 is sure | 5 of 178 |

"Fair" means photos that neither trained V1 nor closely resemble its training photos.

## Why the check still looks only at the middle

The check sees 57% of a usual 4:3 photo. In our photos it was between 38% and 77%.

We measured what would happen if the same limits were used on the whole photo ([script](calculations/quality_check_on_real_photos.py), 766 photos of cotton and groundnut):

| | Photos |
| --- | ---: |
| Warned today, middle | 22 |
| Warned with the whole photo and the same limits | **10** |
| – warned by the whole photo only | 3 |
| – warned by the middle only | 15 |

- **A simple switch would give fewer warnings, not more.** Shrinking the whole photo makes it look sharper to the program, so the blur limits would have to be set again.
- New limits need real poor photos, and we have none. **We cannot say which of these warnings are right**, because nobody has judged the sharpness of these photos.
- Risk of guessing: a blurred background is normal in a good close-up. A stricter check of the whole photo would refuse such photos.

**Needed before a change:** real sharp, blurred and dark photos from several phones, judged by people, good close-ups with a blurred background, limits fixed before the test, and an approval.

## Limits

- Shadows, small or hidden leaves, and blur at the edges are not found.
- **No warning does not mean a good photo**, and never that it shows the right crop.
- If the settings file of the check cannot be read, V1 works without warnings and writes this only to the log. This is unchanged.
- V2 refuses poor photos with `REJECTED_QUALITY`. Its text is still technical. It is off, so we left it.

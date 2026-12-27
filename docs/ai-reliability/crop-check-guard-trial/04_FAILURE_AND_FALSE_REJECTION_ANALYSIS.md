# 04. Why the crop check fails

For the AI team and the project lead. 26 December 2026.

> **The crop check seems to have learned the photo style of its training sources, not only the crop.** Kenyan groundnut leaves are never accepted as groundnut, but 71 of 616 are accepted **as cotton**.

Causes below are **hypotheses** from looking at 84 example photos. We did not test them.

## False rejections

| Photos | Rejected | Seen as |
| --- | ---: | --- |
| Cotton, known sources | 1 of 486 | 1 undecided |
| Groundnut, known sources | 12 of 715 | 7 undecided, 4 other crop, 1 not a plant |
| Cotton, new source | 94 of 123 | 56 other crop, 28 undecided, 10 groundnut |
| Groundnut, Kenya | 616 of 616 | 503 other crop, 71 cotton, 39 undecided, 3 not a plant |

### New places

| Source | What the photos show | Possible cause |
| --- | --- | --- |
| Kenya | One picked leaflet on paper, soil or a coloured sheet | All groundnut examples we viewed from the training sources show leaves on the plant |
| AgML cotton | Leaves in the field, often small in the picture | The training photos we viewed are closer, and many lie on white paper |

- **The Kenyan style is unusual, the AgML style is not.** A farmer could easily take photos like the AgML ones. That makes the 94 of 123 the more worrying number.
- **Kenyan leaflets on white paper look like cotton to the crop check.** Many training cotton photos lie on white paper, so the background may decide.
- **The crop check is sure of itself.** For 307 of the 616 Kenyan photos the two best classes were at least 0.90 apart. A lower limit would not help, and we did not try to tune one.

This is a pattern of the source, not of one disease: every Kenyan class was rejected completely.

### Diseases

- **Known sources:** no class stands out. The highest rate is groundnut rust, 2 of 52 (0.5–13%). These numbers are too small to compare classes.
- **New cotton:** healthy leaves were rejected less often (8 of 18) than leaves with a known disease (37 of 40) or an unknown one (49 of 65). This could mean that disease signs make rejection more likely. It could also come from the way the photos were taken, because each class may have been photographed separately.
- **If diseased leaves are rejected more often in the field, the farmers who need help most would get none.** We cannot confirm or exclude this.

## Wrong names that remain

| Photos | Still named | Details |
| --- | ---: | --- |
| Kenyan groundnut sent as cotton | 54 | 49 bacterial blight, 5 leaf reddening. Mostly rust and late leaf spot photos |
| AgML cotton with unknown diseases | 11 | Leaf reddening 7, curl virus 4 |
| AgML cotton sent as groundnut | 6 | Rust, leaf spot, nutrition deficiency |
| AgML cotton, known classes | 4 | 3 bacterial blight called leaf reddening, 1 healthy called curl virus |
| Known sources, right crop | 6 | Ordinary V1 errors. 3 are sick leaves called healthy |
| Other crops, PlantDoc | 2 | Leaf reddening, herbicide damage |
| Chilli, new source | 2 | Both called curl virus |

**The crop check cannot stop V1's disease errors.** It only asks which crop it sees.

## Is the wrong-photo protection real?

| Test | Result |
| --- | --- |
| Other crops from known sources | Yes, but the photos resemble its training photos |
| Chilli from a new source | Yes, 557 of 561. The check rejects unfamiliar photos in general, so part of this may not be recognition of chilli |
| Wrong crop, new sources | Only partly: 60 wrong names remain |

In new places, the check cannot separate the crops. Kenyan groundnut was accepted 0 times when the user chose groundnut, and 71 times when the user chose cotton.

## V1 in new places

V1 is weak there too, and this should not be blamed on the guard:

| Photos | Named, agrees | Named, wrong or differs |
| --- | ---: | ---: |
| New cotton, all 123 | 14 | 90 |
| Kenya, all 616 | 45 | 136 |

So rejecting these photos does prevent more wrong names than correct ones. But the farmer would read "this is not cotton" about a cotton plant, and would get no answer at all.

## Missing evidence

| Missing | What it would answer |
| --- | --- |
| Real soil, tools, people, animals | Does the guard stop photos without a plant? |
| Approved Gujarat field photos of both crops | How many real users would be rejected? |
| Several sources for each crop, with known phone and place | Is it the place, the camera or the background? |
| Expert labels | Are V1's kept and stopped answers really right? |
| Blurry and dark photos | How does the crop check treat bad photos? |

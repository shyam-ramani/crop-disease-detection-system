# 5. Look-alike diseases and uncertainty

For the backend team, app designers and expert reviewers. Version 1.3.0, 26 December 2026.

**No entry allows a diagnosis from a photo alone.** Every entry now says what else to check and who should confirm it. 36 of 38 entries name at least one look-alike.

## What each entry now holds

| Field | Content |
| --- | --- |
| `lookalikes` | Similar diseases and how to tell them apart |
| `diagnosis.photo_alone_is_enough` | Always `false` |
| `diagnosis.extra_checks` | What to look at in the field, such as roots or the leaf underside |
| `diagnosis.confirmation` | Who must confirm |
| `diagnosis.labels` | Fixed warning labels for apps |

| Label | Entries |
| --- | ---: |
| `POSSIBLE_SYMPTOM_MATCH` | 38 |
| `DIFFERENTIAL_DIAGNOSIS_REQUIRED` | 36 |
| `EXPERT_CONFIRMATION_RECOMMENDED` | 28 |
| `LABORATORY_CONFIRMATION_REQUIRED` | 10 |
| `GEOGRAPHIC_APPLICABILITY_UNCERTAIN` | 19 |
| `LABEL_IDENTITY_UNCONFIRMED` | 2 |

## Who should confirm

| Confirmation | Count | Entries |
| --- | ---: | --- |
| Laboratory required | 10 | Fungal boll rot, Cotton leaf curl disease, Tobacco streak virus disease, Aflatoxin risk (yellow mould), Peanut bud necrosis disease, Peanut clump disease, Peanut mottle, Groundnut rosette, Peanut stem necrosis disease, Web blotch |
| Laboratory advised | 5 | Internal boll rot, Fusarium wilt, Root-knot and reniform nematodes, Verticillium wilt, Dry root rot |
| Expert | 23 | All others |

## Look-alike pairs

There are 32 pairs. In version 1.2.0, 16 links went one way only: disease A named B, but B did not name A. All links now go both ways, and a test keeps it so.

"Backed by a source" shows whether the way to tell them apart comes from a source.

### Cotton

| Disease | Can look like | How to tell | Backed by a source |
| --- | --- | --- | --- |
| Alternaria leaf spot | Target spot | Both have rings; target spot often needs a laboratory check | No: project guidance |
| Alternaria leaf spot | Bacterial blight | Blight spots are angular and water-soaked | Yes |
| Alternaria leaf spot | Cercospora leaf spot | Alternaria spots are brown with rings; Cercospora spots have a grey centre | Yes |
| Alternaria leaf spot | Tobacco streak virus disease | Alternaria spots start on old leaves; virus spots start on young leaves | Yes |
| Anthracnose | Fungal boll rot | Anthracnose is one of the fungi in the boll rot group | Yes |
| Bacterial blight | Grey mildew | Both are angular; only grey mildew has powdery growth | Yes |
| Fungal boll rot | Internal boll rot | Internal rot does not show on the outside of the boll | Yes |
| Fusarium wilt | Verticillium wilt | Verticillium gives striped, scorched leaves in cool conditions | Yes |
| Fusarium wilt | Parawilt | Parawilt is sudden and scattered, with no disease organism | Yes |
| Fusarium wilt | Root rot | Root rot plants pull out easily; wilt plants are brown inside the stem | Yes |
| Fusarium wilt | Root-knot and reniform nematodes | Nematodes often occur together with Fusarium wilt | Yes |
| Herbicide injury | Cotton leaf curl disease | Leaf curl has thick veins and whitefly | Yes |
| Herbicide injury | Leaf variegation | Weedkiller damage gives narrow, strap-like new leaves | Yes |
| Leafhopper (jassid) injury | Leaf reddening | Reddening has no insects under the leaf | No: project guidance |
| Leafhopper (jassid) injury | Cotton leaf curl disease | Leaf curl has thick veins | Yes |
| Cotton leaf curl disease | Leaf variegation | Leaf curl has thick veins and curled leaves | Yes |
| Myrothecium leaf spot | Target spot | Target spot has rings and no black spore masses | Yes |
| Parawilt | Root rot | Root rot plants have rotted roots and pull out easily | Yes |

### Groundnut

| Disease | Can look like | How to tell | Backed by a source |
| --- | --- | --- | --- |
| Alternaria leaf spot and blight | Pepper spot and leaf scorch | Leaf scorch also makes wedge-shaped tip marks and is hard to tell apart in the field | Yes |
| Alternaria leaf spot and blight | Early leaf spot | Alternaria usually blights from the leaf tip or edge | Yes |
| Peanut bud necrosis disease | Peanut stem necrosis disease | Stem necrosis has large dead areas on leaves, stalks and stem; a laboratory test is needed | Yes |
| Peanut bud necrosis disease | Groundnut rosette | Bud necrosis is the more likely stunting virus in India | Yes |
| Peanut bud necrosis disease | Peanut clump disease | Bud necrosis is scattered, with dead buds | Yes |
| Collar rot | Stem rot | Stem rot has white threads and mustard-like balls, not black powder | Yes |
| Dry root rot | Stem rot | Stem rot has white threads and round balls | Yes |
| Early leaf spot | Late leaf spot | Late leaf spot is darker, almost black and rough underneath, with little yellow ring | Yes |
| Iron deficiency (lime-induced chlorosis) | Peanut mottle | Virus mottle has dark green islands, not green veins | Yes |
| Iron deficiency (lime-induced chlorosis) | Root-knot nematode | Iron shortage has no root galls | No: project guidance |
| Late leaf spot | Web blotch | Web blotch makes large patches with blurred edges on the upper surface | Yes |
| Late leaf spot | Rust | Leaf spots are flat; rust spots are raised and powdery | Yes |
| Peanut clump disease | Groundnut rosette | Green rosette looks like clump; clump comes back in the same patch each year | Yes |
| Peanut clump disease | Peanut mottle | Clump plants are badly stunted and grow in patches; mottle plants are not | Yes |

## What is still uncertain

| Gap | Detail |
| --- | --- |
| No look-alike for cotton rust and aflatoxin risk | No source we read compares them with similar problems. We left this empty and asked the expert (question 29) |
| Two pairs without a source | Alternaria and target spot in cotton; iron deficiency and root-knot nematode in groundnut |
| Several pairs cannot be settled by eye | Bud necrosis and stem necrosis; Alternaria and leaf scorch in groundnut; Alternaria and target spot in cotton |
| Mixed infections | Early and late leaf spot often occur together. The model has a combined class for this |

## Names that can cause confusion

| Name | Used for |
| --- | --- |
| Tikka | Early and late leaf spot of groundnut |
| Alternaria leaf blight | A cotton disease and a groundnut disease |
| Root rot, dry root rot | A cotton disease and a groundnut disease |

Always use the crop together with the name, or use the `disease_id`.

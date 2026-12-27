# Expert labelling guide

For plant pathologists who label the field photos. Your label becomes the correct answer that a model is trained and tested against, so "unknown" is always better than a guess.

## How to label

1. You receive a folder of photos with random case codes, and a table with the crop, date, growth stage, variety and recent sprays. You will **not** see the collector's guess or any AI result. Please do not ask for them before you finish.
2. Look at all photos with the same case code together, then give the plant one main label.
3. Write one code from the lists below in `label`. Other allowed values are:

| Value | When |
| --- | --- |
| `healthy` | No visible problem |
| `mixed` | Two or more problems. Write the codes in `comments` |
| `other` | A problem not in the list. Name it in `comments` |
| `unknown_unresolved` | You cannot tell from the photos |
| `unusable_photo` | Blurred, wrong plant or nothing visible |

4. Fill in `expert_id` (your code, not your name), `crop_seen`, `reviewed_on` and `confidence` (`high`, `medium` or `low`). In `reasoning`, write in a few words what you saw and what makes you unsure. In `other_possible_labels`, list other codes that it could be.
5. Write `severity` as `none`, `mild`, `moderate`, `severe` or `unknown`. Say `yes` or `no` in `lab_test_needed` and `photo_good_enough`.
6. Return the table. The data keeper then sets `expert_review_status` for each photo:

| Value | When |
| --- | --- |
| `confirmed` | You were confident, and a laboratory confirmed it where the lists below say "Laboratory" |
| `pending` | More evidence is needed, such as a laboratory test |
| `rejected` | The photo should not be used |
| `disagreement` | The two experts differ |

Only `confirmed` photos with `high` or `medium` confidence should be used for training or testing.

## Second opinion

- A second expert labels at least 1 plant in 5, chosen at random, plus every `low` confidence plant. They must not see the first label.
- They get their own folder with different case codes.
- If the two differ, the photo is set to `disagreement`. Discuss it, or ask a third expert. Both original answers are kept. See the [workflow](../expert-validation/EXPERT_VALIDATION_WORKFLOW.md).
- Report how often the two agreed for each disease. If they often disagree, a photo is probably not enough for that disease.

## Laboratory tests

Where the lists below say "Laboratory", your label from a photo means **suspected**. It becomes confirmed only with a laboratory report on the same plant. The data keeper records each sample in `lab_samples.csv`, then the method in `lab_test` and the disease code in `lab_result`. Until a required result arrives, keep the plant `pending`.

**Do not label rosette or web blotch from a photo alone.** Our sources do not record either in India. A confirmed case would be an important finding, so report it to the project lead.

## Codes for cotton

| Code | Problem | Evidence to look for |
| --- | --- | --- |
| `COTTON_BACTERIAL_BLIGHT` | Bacterial blight | Photo of both leaf sides |
| `COTTON_ALTERNARIA_LEAF_SPOT` | Alternaria leaf spot | Photo of both leaf sides |
| `COTTON_LEAF_CURL_DISEASE` | Cotton leaf curl disease | Laboratory |
| `COTTON_FUSARIUM_WILT` | Fusarium wilt | Cut stem, then laboratory |
| `COTTON_VERTICILLIUM_WILT` | Verticillium wilt | Cut stem, then laboratory |
| `COTTON_LEAF_REDDENING` | Leaf reddening | Soil or leaf test helps |
| `COTTON_LEAFHOPPER_INJURY` | Leafhopper (jassid) injury | Insects on the lower side |
| `COTTON_HERBICIDE_INJURY` | Herbicide injury | Spray history |
| `COTTON_LEAF_VARIEGATION` | Leaf variegation | Describe only; not a diagnosis |
| `COTTON_GREY_MILDEW` | Grey mildew | Photo of both leaf sides |
| `COTTON_CERCOSPORA_LEAF_SPOT` | Cercospora leaf spot | Photo of both leaf sides |
| `COTTON_MYROTHECIUM_LEAF_SPOT` | Myrothecium leaf spot | Photo of both leaf sides |
| `COTTON_TARGET_SPOT` | Target spot | Photo of both leaf sides |
| `COTTON_RUST` | Cotton rust | Photo of both leaf sides |
| `COTTON_ANTHRACNOSE` | Anthracnose | Photo of both leaf sides |
| `COTTON_ROOT_ROT` | Root rot | Root |
| `COTTON_BOLL_ROT_FUNGAL` | Fungal boll rot | Laboratory to name the fungus |
| `COTTON_BOLL_ROT_INTERNAL` | Internal boll rot | Cut boll, then laboratory |
| `COTTON_TOBACCO_STREAK_VIRUS` | Tobacco streak virus disease | Laboratory |
| `COTTON_PARAWILT` | Parawilt | Rain or irrigation history |
| `COTTON_ROOT_NEMATODES` | Root-knot and reniform nematodes | Root, then laboratory |

## Codes for groundnut

| Code | Problem | Evidence to look for |
| --- | --- | --- |
| `GROUNDNUT_EARLY_LEAF_SPOT` | Early leaf spot | Photo of both leaf sides |
| `GROUNDNUT_LATE_LEAF_SPOT` | Late leaf spot | Photo of both leaf sides |
| `GROUNDNUT_RUST` | Rust | Photo of both leaf sides |
| `GROUNDNUT_ALTERNARIA_LEAF_DISEASE` | Alternaria leaf spot and blight | Photo of both leaf sides |
| `GROUNDNUT_ROSETTE` | Groundnut rosette | **Laboratory required.** Not confirmed in India |
| `GROUNDNUT_BUD_NECROSIS` | Peanut bud necrosis disease | Laboratory |
| `GROUNDNUT_STEM_NECROSIS` | Peanut stem necrosis disease | Laboratory |
| `GROUNDNUT_PEANUT_CLUMP` | Peanut clump disease | Laboratory |
| `GROUNDNUT_PEANUT_MOTTLE` | Peanut mottle | Laboratory |
| `GROUNDNUT_COLLAR_ROT` | Collar rot | Stem base |
| `GROUNDNUT_STEM_ROT` | Stem rot | Stem base |
| `GROUNDNUT_DRY_ROOT_ROT` | Dry root rot | Root, then laboratory |
| `GROUNDNUT_AFLATOXIN_RISK` | Aflatoxin risk (yellow mould) | Laboratory only; a photo cannot show it |
| `GROUNDNUT_IRON_CHLOROSIS` | Iron deficiency (lime-induced chlorosis) | Soil or leaf test |
| `GROUNDNUT_WEB_BLOTCH` | Web blotch | **Laboratory required.** Not listed for India |
| `GROUNDNUT_LEAF_SCORCH` | Pepper spot and leaf scorch | Photo of both leaf sides |
| `GROUNDNUT_ROOT_KNOT_NEMATODE` | Root-knot nematode | Root |

If you cannot separate early from late leaf spot, write `mixed` when both are present and `unknown_unresolved` when you cannot tell.

The evidence column is a project suggestion. Please correct it where your practice differs. Descriptions and sources for each code are in the [knowledge base](../../../ml/knowledge_base/index.json).

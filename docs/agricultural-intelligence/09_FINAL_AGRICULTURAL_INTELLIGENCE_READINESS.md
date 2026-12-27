# 09. Agricultural intelligence readiness

For the project team. Updated 26 December 2026, knowledge base version 1.2.0.

**Status: partly complete. Not ready to advise farmers.** The files, checks and API work. No expert has reviewed any entry, no model has been tested on Gujarat photos, and no model is approved for use in India.

| Question | Answer |
| --- | --- |
| Knowledge complete? | 34 of 38 entries cover every core topic. It was 33 in version 1.1.0 |
| Research verified? | 8 entries: two or more independent sources agree on the cause and main symptoms. It was 12 in version 1.1.0; the rule is now stricter. The others are partly verified |
| Expert reviewed? | None. No reviewer has been named |
| Dataset available? | 15 of 38 entries have 100 or more public photos, one of them from Kenya only. None are from Gujarat |
| Model trained? | 15 entries match a class in V1 and V2. One more has an experimental model |
| Model evaluated? | On public photos only |
| Approved for use in India? | **None** |

## Each disease

**Research verified** is "Yes" when two independent sources that we read in full agree on the cause and on the early or late symptoms. The numbers show how many of all filled fields meet that test. **Dataset** counts usable photos; 100 is our minimum to try training.

| Disease | Knowledge complete | Research verified | Expert reviewed | Dataset | Model trained | Model evaluated | Approved for India |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Cotton: Bacterial blight | Yes | Yes (8 of 14) | No | Yes, public (435) | V1 and V2 | Public photos only | No |
| Cotton: Alternaria leaf spot | Yes | Partly (3 of 13) | No | Yes, public (158) | V1 and V2 | Public photos only | No |
| Cotton leaf curl disease | Yes | Partly (0 of 13) | No | Yes, public (426) | V1 and V2 | Public photos only | No |
| Cotton: Fusarium wilt | Yes | Yes (6 of 14) | No | Yes, public (316) | V1 and V2 | Public photos only | No |
| Cotton: Verticillium wilt | Yes | Partly (1 of 13) | No | Yes, public (291) | V1 and V2 | Public photos only | No |
| Cotton: Leaf reddening | Yes | Partly (0 of 10) | No | Yes, public (578) | V1 and V2 | Public photos only | No |
| Cotton: Leafhopper (jassid) injury | Yes | Partly (0 of 13) | No | Yes, public (225) | V1 and V2 | Public photos only | No |
| Cotton: Herbicide injury | Yes | Partly (0 of 10) | No | Yes, public (280) | V1 and V2 | Public photos only | No |
| Cotton: Leaf variegation | No: early signs, crop stage | Partly (0 of 8) | No | Yes, public (116) | V1 and V2 | Public photos only | No |
| Cotton: Grey mildew | Yes | Yes (7 of 13) | No | Too few (25) | No | No | No |
| Cotton: Cercospora leaf spot | Yes | Partly (0 of 11) | No | Too few (40) | No | No | No |
| Cotton: Myrothecium leaf spot | Yes | Partly (0 of 13) | No | No | No | No | No |
| Cotton: Target spot | Yes | Partly (1 of 13) | No | Too few (about 40) | No | No | No |
| Cotton rust | Yes | Partly (1 of 11) | No | No | No | No | No |
| Cotton: Anthracnose | Yes | Partly (2 of 13) | No | No | No | No | No |
| Cotton: Root rot | Yes | Partly (3 of 15) | No | No | No | No | No |
| Cotton: Fungal boll rot | Yes | Partly (2 of 12) | No | Too few (about 40) | No | No | No |
| Cotton: Internal boll rot | Yes | Partly (0 of 11) | No | No | No | No | No |
| Cotton: Tobacco streak virus disease | Yes | Partly (3 of 14) | No | No | No | No | No |
| Cotton: Parawilt | Yes | Partly (1 of 11) | No | No | No | No | No |
| Cotton: Root-knot and reniform nematodes | Yes | Partly (0 of 11) | No | No | No | No | No |
| Groundnut: Early leaf spot | Yes | Yes (6 of 13) | No | Yes, public (885) | V1 and V2 | Public photos only | No |
| Groundnut: Late leaf spot | Yes | Yes (6 of 13) | No | Yes, public (689) | V1 and V2 | Public photos only | No |
| Groundnut: Rust | Yes | Partly (1 of 12) | No | Yes, public (346) | V1 and V2 | Public photos only | No |
| Groundnut: Alternaria leaf spot and blight | Yes | Partly (1 of 13) | No | Yes, public (448) | V1 and V2 | Public photos only | No |
| Groundnut rosette | No: conditions, prevention | Partly (4 of 9) | No | Slightly too few (95), label disputed | V1 and V2, label disputed | Public photos only | No |
| Peanut bud necrosis disease | Yes | Yes (7 of 13) | No | No | No | No | No |
| Peanut stem necrosis disease | Yes | Partly (0 of 12) | No | No | No | No | No |
| Peanut clump disease | Yes | Partly (1 of 12) | No | No | No | No | No |
| Peanut mottle | No: conditions, crop stage | Partly (3 of 10) | No | No | No | No | No |
| Groundnut: Collar rot | Yes | Partly (2 of 13) | No | No | No | No | No |
| Groundnut: Stem rot | Yes | Yes (6 of 13) | No | No | No | No | No |
| Groundnut: Dry root rot | Yes | Yes (3 of 12) | No | No | No | No | No |
| Groundnut: Aflatoxin risk (yellow mould) | Yes | Partly (0 of 10) | No | No | No | No | No |
| Groundnut: Iron deficiency (lime-induced chlorosis) | Yes | Partly (2 of 10) | No | Yes, public (329) | V1 and V2 | Public photos only | No |
| Groundnut: Web blotch | Yes | Partly (2 of 11) | No | Yes, Kenya only (116) | Experiment | Failed on Indian photos | No |
| Groundnut: Pepper spot and leaf scorch | No: crop stage | Partly (1 of 10) | No | No | No | No | No |
| Groundnut: Root-knot nematode | Yes | Partly (4 of 15) | No | No | No | No | No |

V1 is already the service default. That is a fact about the software, not an approval.

## Knowledge entries

**Completed in version 1.2.0 (1):** Groundnut: Root-knot nematode. "Complete" means every core topic has at least one point. Some evidence comes from the United States or from old surveys, and says so. In 1 complete entry, a topic rests only on project guidance with no source: Cotton: Leaf reddening.

**Still incomplete (4):**

| Entry | Missing | Why |
| --- | --- | --- |
| Cotton: Leaf variegation | early signs, crop stage | No source describes the early signs or crop stage |
| Groundnut rosette | conditions, prevention | African advice exists, but giving it for a disease not confirmed in India could mislead. Left empty on purpose |
| Peanut mottle | conditions, crop stage | No source links it to weather, soil or a crop stage |
| Groundnut: Pepper spot and leaf scorch | crop stage | Only a search extract mentions the stage; the page could not be read |

## Points an expert must check

All 38 entries need review. These 29 points are the least certain and carry a `review_note`:

| Entry | Point | Question |
| --- | --- | --- |
| Cotton: Leaf reddening | Give balanced nutrition based on a soil test | This follows from the reported causes; no source we could read again states it. |
| Cotton: Leaf reddening | Avoid both dry stress and standing water | This follows from the reported causes; no source we could read again states it. |
| Cotton: Leaf variegation | Our photo dataset uses this label but does not define it | An expert should say whether these photos show harmless variegation, a virus, a nutrient shortage or weedkiller damage. |
| Cotton: Cercospora leaf spot | In the United States it is linked to drought and nutrient shortage, mainly potassium | TNAU says wet weather favours it; United States sources say drought stress. An expert should decide which applies in Gujarat. |
| Cotton: Anthracnose | The EPPO list for India names Bihar, Madhya Pradesh and Maharashtra, not Gujarat | EPPO says many of its records are from before 1975. An expert should confirm the position in Gujarat. |
| Cotton: Root rot | A dry spell followed by sudden wet soil | CICR and TNAU give opposite orders of wet and dry weather. An expert should say which matters in Gujarat. |
| Cotton: Tobacco streak virus disease | Cool nights with high humidity and wet leaves | CICR stresses thrips and Parthenium; TNAU stresses humidity. An expert should decide. |
| Groundnut: Late leaf spot | ICAR-DGR gives 25 to 30 C | TNAU gives about 20 C with dew; ICAR-DGR gives 25 to 30 C. An expert should give the range for Gujarat. |
| Groundnut rosette | Every source we read places it only in Africa and Madagascar | The newest of these is from 2012. We found no recent survey, so this is not proof that it is absent from India today. |
| Groundnut rosette | Early Indian reports of rosette were later identified as other viruses, such as peanut clump | Read only as a search extract. A virologist should confirm. |
| Groundnut rosette | Our West Bengal training photos with this label may show another virus, such as bud necrosis | Needs a laboratory test or a plant virologist. |
| Peanut bud necrosis disease | Sow early, in the first half of June, and keep a full plant stand | ICAR-DGR advises mid to late June for central India. An expert should give the date for Saurashtra. |
| Peanut bud necrosis disease | Saurashtra is named as an Indian hot spot | An older ICAR-DGR leaflet lists hot spots without Saurashtra. A current survey should settle this. |
| Peanut clump disease | In affected patches avoid cereals in the rotation; broad-leaved crops lowered the disease | This conflicts with the advice to rotate with cereals against stem rot. An expert should give one rotation for Gujarat fields that have both. |
| Peanut clump disease | Sowing before the monsoon with careful irrigation lowered the disease in trials | The trials were not in Gujarat. |
| Peanut clump disease | A dense pearl millet trap crop, grown briefly before groundnut, lowered the disease in trials | A thin millet stand did not work. The trials were not in Gujarat. |
| Peanut clump disease | A strain of the virus was identified from Talod, Gujarat | No recent survey shows how common it is in Gujarat. |
| Peanut mottle | Start with virus-free seed (United States advice) | Read only as a search extract. An expert should say whether tested seed is available in Gujarat. |
| Peanut mottle | No special control is usually advised, because losses are small (United States advice) | Other authors report real yield loss. An expert should decide whether action is needed in Gujarat. |
| Peanut mottle | Seen in Gujarat, Punjab and Maharashtra in surveys from 1977 to 1979 | No recent Gujarat survey was found. |
| Groundnut: Stem rot | Can appear at any stage, most often when pegs and pods start to form in wet soil | Read only as a search extract. An expert should confirm the stage. |
| Groundnut: Stem rot | Rotate with cotton, wheat, maize, onion or garlic | This conflicts with the advice to avoid cereals where peanut clump occurs. An expert should give one rotation. |
| Groundnut: Dry root rot | ICAR-DGR's list of affected states does not name Gujarat | JAU treats it as a local problem, but the national leaflet does not list Gujarat. A survey should settle it. |
| Groundnut: Web blotch | Manage crop remains as for leaf spots (United States advice) | The disease is not listed for India. Send a suspected case to an expert. |
| Groundnut: Pepper spot and leaf scorch | Dew and rain help release spores; the exact conditions for infection are not well known | United States evidence. No Indian study of the conditions was found. |
| Groundnut: Pepper spot and leaf scorch | Usually minor and rarely needs treatment (United States advice) | An expert should confirm this for Gujarat. |
| Groundnut: Root-knot nematode | Many soils, but most damage in sandier soils (United States) | No Gujarat study of soil type or temperature was read. |
| Groundnut: Root-knot nematode | Wilting is clearest in hot, dry weather late in the season (United States) | No Indian source gave the crop stage most at risk. |
| Groundnut: Root-knot nematode | TNAU also names maize | A Florida guide says most maize varieties probably host this nematode. An expert should give the rotation for Gujarat. |

The expert should also:

- Rule on the source disagreements in document 02.
- Check every stored chemical against its current label. Our label list is dated 31 March 2024, and insecticide labels were not checked.
- Confirm whether cotton leaf curl, Verticillium wilt and tobacco streak virus matter in Gujarat.
- Look at a sample of the West Bengal photos labelled rosette.

## Model support

| Model | State |
| --- | --- |
| V1 | Default. Unchanged |
| V2 | Off by default. Unchanged |
| Rosette class, in V1 and V2 | Still predicted, but always marked `EXPERT_VERIFICATION_REQUIRED` with a safe message (document 10) |
| Web blotch experiment | Kenya only. The service refuses to load it (document 06) |

## Blockers

| Blocker | What it stops | Who can clear it |
| --- | --- | --- |
| No expert reviewer | Any advice to farmers, any chemical | Team lead, with Junagadh or Navsari Agricultural University or ICAR |
| No Gujarat photos | Knowing the accuracy in Gujarat; training new classes | Field team, with the [collection package](field-collection/README.md) |
| Licence conflict on two training datasets | Commercial use of V1 and V2 | Team lead, by writing to the authors (document 02) |
| Backend still calls rosette verified in some cases | Safe rosette results in the app | Member 2 (document 12) |
| Two sources of disease text | Showing one consistent answer | Member 2 and the AI team (document 12) |

## Integration

The knowledge API is working and tested, and the ID mapping and examples are ready. The backend does not call it yet, and we did not change the backend. Document 12 has the steps.

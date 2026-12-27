# Phase 7 — Disease environmental evidence register

For: the agricultural reviewer and the project team. Date: 26 December 2026. Knowledge base 1.3.0, rule registry 1.0.0.

**All 38 entries were checked. Five have a number that a sensor reading can be compared with. None has enough evidence for a conclusion about
risk, and none is approved by an expert.**

Sections 1, 3 and 4 were made from the knowledge base and the rule registry by a script, so they agree with the code.

## 1. Result

| Class | Meaning | Cotton | Groundnut | Together |
| --- | --- | ---: | ---: | ---: |
| `USABLE_FOR_EXPERIMENTAL_RULE` | A number for a clearly named measurement exists, is about this disease, and covers India including Gujarat | 4 | 1 | 5 |
| `INSUFFICIENT_EVIDENCE` | No number, an unclear number, or something that is not measured | 5 | 7 | 12 |
| `CONFLICTING_EVIDENCE` | Sources disagree on the condition itself | 2 | 1 | 3 |
| `GEOGRAPHICALLY_LIMITED` | The disease or the number is not established for Gujarat | 5 | 5 | 10 |
| `NOT_DISEASE_SPECIFIC` | Not an infection: a disorder, insect damage, product damage, nutrient shortage or unknown cause | 5 | 1 | 6 |
| `UNVERIFIED` | The source was not read in full | 0 | 2 | 2 |

If several classes fit, the one that matters most is given. "Usable" means usable for a comparison only.

## 2. The five entries in detail

| | Bacterial blight | Target spot | Root rot | Root nematodes | Collar rot |
| --- | --- | --- | --- | --- | --- |
| Crop | Cotton | Cotton | Cotton | Cotton | Groundnut |
| Comparable | Humidity 85 % and above | Air 25 to 30 °C; humidity above 85 % | Soil 35 to 39 °C | Soil 28 to 32 °C | Soil 30 to 35 °C |
| Source wording | CICR: "frequent spells of high humidity (>85) combined with ambient temperatures ranging between 25 °C and 35 °C". TNAU: "Relative humidity of 85 per cent", air 30 to 40 °C | CICR: "temperatures ranges between 25 and 30 °C, relative humidity exceeds 85%, and prolonged leaf wetness persists" | CICR: "Soil temperatures rising between 35 °C and 39 °C, coupled with intermittent moisture". TNAU: "High soil temperature (35-39 °C), low soil moisture (15-20 per cent)" | CICR: "Peak reproductive activity … when soil temperatures hover between 28 °C and 32 °C" | TNAU: "High soil temperature (30-35 °C)". ICAR-DGR: "develops best at temperature between 31 and 35 °C" |
| Duration | "Frequent spells", no number | "Prolonged", no number | Not stated | Not stated | Not stated |
| Crop stage | Seedling, and squaring to boll formation | 60 to 70 days after sowing; worst at flowering and boll stage | Not stated with the number | Highest numbers at the end of the season | Not stated with the number |
| Missing | Agreed number for warm air | Hours of leaf wetness | Moisture: the sources disagree | Soil type | How low moisture is measured |
| Disease in Gujarat | Field record | Field record | Named by a source; rated minor for the zone | Named by a source | Named by a source |
| Approved by an expert | No | No | No | No | No |

The crop stages are in the source texts but are not part of the statement that carries the rule. They are not used.

## 3. Decision for every entry

### Cotton

| Entry | Disease in Gujarat | Class | Reason |
| --- | --- | --- | --- |
| COTTON_BACTERIAL_BLIGHT | field record | USABLE_FOR_EXPERIMENTAL_RULE | Comparison only: rule `RISK-COT-BACTERIAL-BLIGHT` |
| COTTON_ALTERNARIA_LEAF_SPOT | field record | INSUFFICIENT_EVIDENCE | The sources give three different temperature ranges, humidity has no number, and rain is not measured. |
| COTTON_LEAF_CURL_DISEASE | none found | GEOGRAPHICALLY_LIMITED | No source places this disease in Gujarat. |
| COTTON_FUSARIUM_WILT | named by a source | GEOGRAPHICALLY_LIMITED | The soil temperature comes only from Tamil Nadu. |
| COTTON_VERTICILLIUM_WILT | wider zone only | GEOGRAPHICALLY_LIMITED | The temperature comes only from Tamil Nadu. |
| COTTON_LEAF_REDDENING | wider zone only | NOT_DISEASE_SPECIFIC | This is a disorder of the plant, not an infection. Its source was not read in full. |
| COTTON_LEAFHOPPER_INJURY | wider zone only | NOT_DISEASE_SPECIFIC | This is insect damage. The statement has no number. |
| COTTON_HERBICIDE_INJURY | named by a source | NOT_DISEASE_SPECIFIC | This is damage by a product, not a disease. |
| COTTON_LEAF_VARIEGATION | none found | NOT_DISEASE_SPECIFIC | The cause is not established, so it does not count as a disease. |
| COTTON_GREY_MILDEW | wider zone only | GEOGRAPHICALLY_LIMITED | The sources place it only in the wider zone. Rain is not measured either. |
| COTTON_CERCOSPORA_LEAF_SPOT | wider zone only | CONFLICTING_EVIDENCE | One source names wet weather, others name drought. |
| COTTON_MYROTHECIUM_LEAF_SPOT | wider zone only | INSUFFICIENT_EVIDENCE | The statement has no number. |
| COTTON_TARGET_SPOT | field record | USABLE_FOR_EXPERIMENTAL_RULE | Comparison only: rule `RISK-COT-TARGET-SPOT` |
| COTTON_RUST | wider zone only | INSUFFICIENT_EVIDENCE | The statement has no number. |
| COTTON_ANTHRACNOSE | none found | GEOGRAPHICALLY_LIMITED | The conditions come only from a worldwide source. |
| COTTON_ROOT_ROT | named by a source | USABLE_FOR_EXPERIMENTAL_RULE | Comparison only: rule `RISK-COT-ROOT-ROT` |
| COTTON_BOLL_ROT_FUNGAL | wider zone only | INSUFFICIENT_EVIDENCE | The statement names rain, crop density and nitrogen. None of them is measured. |
| COTTON_BOLL_ROT_INTERNAL | wider zone only | INSUFFICIENT_EVIDENCE | The statement has no number. |
| COTTON_TOBACCO_STREAK_VIRUS | wider zone only | CONFLICTING_EVIDENCE | One source names insects and weeds, the other cool and humid nights. |
| COTTON_PARAWILT | field record | NOT_DISEASE_SPECIFIC | This is a disorder of the plant, not an infection. The statement has no number. |
| COTTON_ROOT_NEMATODES | named by a source | USABLE_FOR_EXPERIMENTAL_RULE | Comparison only: rule `RISK-COT-ROOT-NEMATODES` |

### Groundnut

| Entry | Disease in Gujarat | Class | Reason |
| --- | --- | --- | --- |
| GROUNDNUT_EARLY_LEAF_SPOT | named by a source | INSUFFICIENT_EVIDENCE | The statement has no number. |
| GROUNDNUT_LATE_LEAF_SPOT | named by a source | CONFLICTING_EVIDENCE | One source gives 20 °C, the other 25 to 30 °C. |
| GROUNDNUT_RUST | named by a source | INSUFFICIENT_EVIDENCE | The source gives a single temperature of about 20 °C, not a range. Humidity and wetness have no number. |
| GROUNDNUT_ALTERNARIA_LEAF_DISEASE | field record | INSUFFICIENT_EVIDENCE | The source gives only a lower limit of 20 °C, which almost every warm day passes. Humidity and wetness have no number. |
| GROUNDNUT_ROSETTE | none found | GEOGRAPHICALLY_LIMITED | Our sources do not confirm this disease in India, and no conditions are recorded. |
| GROUNDNUT_BUD_NECROSIS | named by a source | INSUFFICIENT_EVIDENCE | The statement is about the insect that carries the virus and has no number. |
| GROUNDNUT_STEM_NECROSIS | none found | UNVERIFIED | The source was not read in full, and it names a weed and no weather. |
| GROUNDNUT_PEANUT_CLUMP | old record | INSUFFICIENT_EVIDENCE | The statement names heavy rain, which is not measured. |
| GROUNDNUT_PEANUT_MOTTLE | old record | INSUFFICIENT_EVIDENCE | No conditions are recorded. |
| GROUNDNUT_COLLAR_ROT | named by a source | USABLE_FOR_EXPERIMENTAL_RULE | Comparison only: rule `RISK-GNT-COLLAR-ROT` |
| GROUNDNUT_STEM_ROT | field record | INSUFFICIENT_EVIDENCE | The sources differ, and it is not clear whether the temperature is that of the air or the soil. |
| GROUNDNUT_DRY_ROOT_ROT | named by a source | GEOGRAPHICALLY_LIMITED | The conditions come from other states of India. |
| GROUNDNUT_AFLATOXIN_RISK | field record | UNVERIFIED | The source was read only in part. It is about drought, which is not measured. |
| GROUNDNUT_IRON_CHLOROSIS | named by a source | NOT_DISEASE_SPECIFIC | This is a nutrient shortage, not an infection. It depends on lime in the soil. |
| GROUNDNUT_WEB_BLOTCH | none found | GEOGRAPHICALLY_LIMITED | The conditions come only from the United States. |
| GROUNDNUT_LEAF_SCORCH | none found | GEOGRAPHICALLY_LIMITED | The conditions come only from the United States. |
| GROUNDNUT_ROOT_KNOT_NEMATODE | named by a source | GEOGRAPHICALLY_LIMITED | The conditions come only from the United States. |

## 4. Every statement about favourable conditions

The claim ID is `ENTRY/favourable_conditions/` followed by the code. "Strength" is the rating of the knowledge base.

| Entry | Code | Statement | Sources | Strength | Area of the evidence | Open question |
| --- | --- | --- | --- | --- | --- | --- |
| COTTON_BACTERIAL_BLIGHT | `1db9910b` | Warm, humid weather: relative humidity near or above 85 percent | SRC_CICR, SRC_T_BLB | strong | India incl. Gujarat | No |
| COTTON_ALTERNARIA_LEAF_SPOT | `cfe2786a` | High humidity, repeated rain and about 20 to 30 C | SRC_CICR, SRC_T_ALT | strong | India incl. Gujarat | No |
| COTTON_LEAF_CURL_DISEASE | `90e0ac36` | Warm, humid weather that favours whitefly, about 33 to 40 C | SRC_CICR | supporting | India incl. Gujarat | No |
| COTTON_FUSARIUM_WILT | `8f09e68b` | Heavy black alkaline soil and soil at 20 to 30 C | SRC_T_FUS | supporting | India, Gujarat unclear | No |
| COTTON_FUSARIUM_WILT | `78e12064` | Root damage from nematodes makes it worse | SRC_CICR, SRC_T_FUS | strong | India incl. Gujarat | No |
| COTTON_VERTICILLIUM_WILT | `5697d536` | Cool conditions of 15 to 20 C, and heavy, badly drained alkaline soil | SRC_T_VERT | supporting | India, Gujarat unclear | No |
| COTTON_LEAF_REDDENING | `58da53bc` | Low magnesium or nitrogen, a sudden fall in night temperature, dry soil or waterlogging | SRC_RED_R | insufficient | Not established | No |
| COTTON_LEAFHOPPER_INJURY | `3e678c68` | Hot, humid, cloudy weather with some rain | SRC_CICR | supporting | India incl. Gujarat | No |
| COTTON_HERBICIDE_INJURY | `fd2fdb0b` | Spraying weedkiller when the wind blows toward cotton | SRC_HERB | insufficient | Not established | Yes |
| COTTON_LEAF_VARIEGATION | `cd6b75dd` | Described as not linked to weather or field conditions | SRC_PLANTIX_VAR | supporting | Not established | No |
| COTTON_GREY_MILDEW | `156d1394` | Humid weather with repeated rain, about 20 to 30 C | SRC_CICR, SRC_T_GREY | strong | India incl. Gujarat | No |
| COTTON_CERCOSPORA_LEAF_SPOT | `35aed848` | Dense crop, cloudy weather with repeated rain, high humidity | SRC_T_CERC | supporting | India, Gujarat unclear | No |
| COTTON_CERCOSPORA_LEAF_SPOT | `f0f132fe` | In the United States it is linked to drought and nutrient shortage, mainly potassium | SRC_CPN_CERC, SRC_NCS_CERC | conflicting | Abroad | Yes |
| COTTON_MYROTHECIUM_LEAF_SPOT | `6293629e` | Humid weather with wet leaves | SRC_CICR | supporting | India incl. Gujarat | No |
| COTTON_TARGET_SPOT | `2cf0fad5` | 25 to 30 C, humidity above 85 percent and long leaf wetness | SRC_CICR | supporting | India incl. Gujarat | No |
| COTTON_RUST | `8f1435c8` | Warm, humid weather with dew | SRC_CICR | supporting | India incl. Gujarat | No |
| COTTON_ANTHRACNOSE | `21c425db` | High humidity, heavy rain and about 25 C | SRC_EPPO_A | supporting | Abroad | No |
| COTTON_ROOT_ROT | `c7049755` | Hot soil of about 35 to 39 C | SRC_CICR, SRC_T_ROOT | strong | India incl. Gujarat | No |
| COTTON_ROOT_ROT | `47491f3c` | A dry spell followed by sudden wet soil | SRC_CICR | conflicting | India incl. Gujarat | Yes |
| COTTON_ROOT_ROT | `5c741fc7` | Dry weather after heavy rain, with dry soil | SRC_T_ROOT | supporting | India, Gujarat unclear | No |
| COTTON_BOLL_ROT_FUNGAL | `5c67d3f5` | Heavy rain at boll stage, dense crop and too much nitrogen | SRC_CICR, SRC_T_BOLL | strong | India incl. Gujarat | No |
| COTTON_BOLL_ROT_INTERNAL | `fa9631b8` | Hot, humid weather and a dense canopy | SRC_CICR | supporting | India incl. Gujarat | No |
| COTTON_TOBACCO_STREAK_VIRUS | `2a8f2735` | Many thrips and Parthenium near the field | SRC_CICR | supporting | India incl. Gujarat | No |
| COTTON_TOBACCO_STREAK_VIRUS | `2c00f7a7` | Cool nights with high humidity and wet leaves | SRC_T_TSV | conflicting | India, Gujarat unclear | Yes |
| COTTON_PARAWILT | `178d9300` | Standing water after rain or heavy irrigation, then hot sun; heavy soil | SRC_PLANTIX, SRC_CICR | strong | India incl. Gujarat | No |
| COTTON_ROOT_NEMATODES | `57bcff89` | Warm soil of 28 to 32 C; sandy soil for root-knot, finer soil for reniform | SRC_CICR | supporting | India incl. Gujarat | No |
| GROUNDNUT_EARLY_LEAF_SPOT | `0c76f52c` | Warm weather, long leaf wetness and high humidity | SRC_DGR_DIS, SRC_OKS | strong | India incl. Gujarat | No |
| GROUNDNUT_LATE_LEAF_SPOT | `dbbad5de` | Long leaf wetness and high humidity | SRC_DGR_DIS, SRC_OKS, SRC_T_LLS | strong | India incl. Gujarat | No |
| GROUNDNUT_LATE_LEAF_SPOT | `fbcab444` | ICAR-DGR gives 25 to 30 C | SRC_DGR_DIS | conflicting | India incl. Gujarat | Yes |
| GROUNDNUT_LATE_LEAF_SPOT | `a35448c1` | TNAU gives about 20 C with dew | SRC_T_LLS | supporting | India, Gujarat unclear | No |
| GROUNDNUT_RUST | `e6959cc9` | About 20 C, long leaf wetness and high humidity | SRC_DGR_DIS | supporting | India incl. Gujarat | No |
| GROUNDNUT_RUST | `5d4530f2` | Often comes at the same time as late leaf spot | SRC_IBE36 | supporting | Abroad | No |
| GROUNDNUT_ALTERNARIA_LEAF_DISEASE | `baf0edc1` | Worse in rabi-summer crops and in weak plants | SRC_ALT_G | supporting | India incl. Gujarat | No |
| GROUNDNUT_ALTERNARIA_LEAF_DISEASE | `9ab14e7a` | Above 20 C, with long leaf wetness and high humidity | SRC_DGR_DIS | supporting | India incl. Gujarat | No |
| GROUNDNUT_BUD_NECROSIS | `c0d9cb0a` | Warm, dry weather that helps thrips | SRC_PBND | supporting | India incl. Gujarat | No |
| GROUNDNUT_STEM_NECROSIS | `aecf4c20` | Parthenium in flower close to the field | SRC_TSVG | insufficient | Not established | No |
| GROUNDNUT_PEANUT_CLUMP | `e140b7eb` | Heavy rain while the crop is young | SRC_CLUMP_I, SRC_CLUMP_M | supporting | India incl. Gujarat | No |
| GROUNDNUT_COLLAR_ROT | `27a1ca70` | Hot soil, about 30 to 35 C, with low moisture | SRC_T_CRP1, SRC_DGR_DIS | strong | India incl. Gujarat | No |
| GROUNDNUT_COLLAR_ROT | `0b80f4b9` | Deep sowing | SRC_T_CRP1, SRC_DGR_DIS | strong | India incl. Gujarat | No |
| GROUNDNUT_STEM_ROT | `c07d4e54` | Moist soil and about 25 to 30 C | SRC_SR_R, SRC_DGR_DIS | strong | India incl. Gujarat | No |
| GROUNDNUT_DRY_ROOT_ROT | `bc2a16c2` | Above 30 C with dry soil at flowering and pod growth | SRC_DRR | supporting | India, Gujarat unclear | No |
| GROUNDNUT_AFLATOXIN_RISK | `7e9a930b` | Drought before harvest raises the risk | SRC_AFLA_D | insufficient | Not established | No |
| GROUNDNUT_IRON_CHLOROSIS | `edea666b` | Lime-rich alkaline soil, especially when wet | SRC_FE | supporting | India incl. Gujarat | No |
| GROUNDNUT_WEB_BLOTCH | `043b2774` | Cool, wet weather, about 16 to 21 C, with leaves wet for a long time (United States) | SRC_OKS | indirect | Abroad | No |
| GROUNDNUT_WEB_BLOTCH | `3b392cb1` | Very humid air gives blotches; drier air gives the web pattern | SRC_PETTIT | insufficient | Not established | Yes |
| GROUNDNUT_LEAF_SCORCH | `c4695337` | Dew and rain help release spores; the exact conditions for infection are not well known | SRC_OKS | indirect | Abroad | Yes |
| GROUNDNUT_ROOT_KNOT_NEMATODE | `4fa31235` | Many soils, but most damage in sandier soils (United States) | SRC_UFNEM | indirect | Abroad | Yes |

47 statements. GROUNDNUT_ROSETTE and GROUNDNUT_PEANUT_MOTTLE have none.

## 5. Numbers in the sources that are not in the knowledge base

They were found again during this work. The knowledge base was not changed, so they are not used.

| Entry | Source | Text | Problem |
| --- | --- | --- | --- |
| Groundnut early and late leaf spot | ICAR-DGR | 25 to 30 °C, long leaf wetness, humidity above 80 % | For late leaf spot TNAU gives 20 °C. No hours of wetness |
| Groundnut late leaf spot | TNAU | "Prolonged high relative humidity for 3 days" | A real duration, but without a humidity value, and from Tamil Nadu |
| Cotton grey mildew | CICR | 23 to 29 °C, humidity 78 to 85 % in the morning and 45 to 60 % in the evening | TNAU gives 20 to 30 °C. The disease is not established in Gujarat |
| Cotton root nematodes | CICR | Reproduction almost stops below 15 °C or above 36 °C | Usable after a review |
| Groundnut stem rot | ICAR-DGR | 29 to 32 °C by day, 25 °C at night, 40 to 50 % of the water holding capacity | The other source gives 25 to 30 °C and 70 % of field capacity |
| Groundnut aflatoxin | Study in Andhra Pradesh | Soil 28 to 30 °C and more than 20 days of drought | Read only in part; drought is not measured |

These are the best candidates for the next version of the knowledge base, after an expert has looked at them.

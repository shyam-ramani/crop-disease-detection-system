# Phase 9 — Knowledge base review

For: the project lead and the experts. Date: 27 December 2026. Knowledge base version 1.3.0.

**All 38 entries (21 cotton, 17 groundnut) have a review record. All 38 are `PENDING_REVIEW`. No expert has read any of them.**

This page was made by a program from the knowledge base. The program counts sources and open points. **It cannot say whether a symptom or a cause is
right. That is the expert's decision.** The knowledge base itself was not changed.

## 1. What an expert must settle first

| Finding | Entries | Meaning |
| --- | ---: | --- |
| No evidence from Gujarat | 19 | The sources speak about a wider area, are very old, or say nothing |
| A statement without a source | 18 | Somebody must find a source, or remove the statement |
| A statement whose source was not read in full | 13 | The source must be read |
| Sources contradict each other | 12 | An expert must choose, or keep both views |
| A part is missing | 4 | Leaf variegation, rosette, peanut mottle, pepper spot and leaf scorch |
| None of these | 6 | Still needs a full review |

An entry can appear in several lines.

## 2. How to read the tables

| Column | Meaning |
| --- | --- |
| Symptoms | Number of statements by support. Strong: two independent sources. Supporting: one source. Indirect: only sources from other countries. Insufficient: no source was read in full |
| Cause | How well the cause is documented |
| Gujarat evidence; relevance | What the sources say about Gujarat, then the rating in the knowledge base |
| India | Whether a source documents it in India |
| Weather | Whether the statements about weather can be compared with a sensor. "Compared, not complete": Phase 7 compares a number, but two conditions of each rule are open |
| Contradictions | Topics on which sources differ, with their number |
| Expert review | The decision, from the review records |

The long version with all fields is [07_KNOWLEDGE_BASE_REVIEW_RECORDS.csv](07_KNOWLEDGE_BASE_REVIEW_RECORDS.csv). It adds the cause, the text about
places, the reason for each weather result, open points, blockers, approval scope, review date and date of the next review.

**The same for all 38 entries today:** correctness of the symptoms: not decided. Approval scope: none. Review date: none. Next step: first review.

## 3. Cotton

| Entry | Symptoms | Cause | Gujarat evidence; relevance | India | Weather | Contradictions | Missing | Expert review |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Bacterial blight<br>`COTTON_BACTERIAL_BLIGHT` | 6 strong | verified | field record; high | documented | compared, not complete | none recorded | none | `PENDING_REVIEW` |
| Alternaria leaf spot<br>`COTTON_ALTERNARIA_LEAF_SPOT` | 3 strong, 2 supporting | partially verified | field record; high | documented | insufficient evidence | none recorded | none | `PENDING_REVIEW` |
| Cotton leaf curl disease<br>`COTTON_LEAF_CURL_DISEASE` | 5 supporting | partially verified | none found; unverified | documented | geographically limited | none recorded | none | `PENDING_REVIEW` |
| Fusarium wilt<br>`COTTON_FUSARIUM_WILT` | 3 strong, 2 supporting | verified | named by source; high | documented | geographically limited | none recorded | none | `PENDING_REVIEW` |
| Verticillium wilt<br>`COTTON_VERTICILLIUM_WILT` | 4 supporting | verified | wider area only; low | documented | geographically limited | regional guidance (1) | none | `PENDING_REVIEW` |
| Leaf reddening<br>`COTTON_LEAF_REDDENING` | 3 supporting | partially verified | wider area only; medium | documented | not disease specific | none recorded | none | `PENDING_REVIEW` |
| Leafhopper (jassid) injury<br>`COTTON_LEAFHOPPER_INJURY` | 4 supporting | partially verified | wider area only; high | documented | not disease specific | none recorded | none | `PENDING_REVIEW` |
| Herbicide injury<br>`COTTON_HERBICIDE_INJURY` | 3 insufficient | partially verified | named by source; medium | documented | not disease specific | none recorded | none | `PENDING_REVIEW` |
| Leaf variegation<br>`COTTON_LEAF_VARIEGATION` | 2 supporting, 1 indirect | partially verified | none found; unverified | not in sources | not disease specific | none recorded | early signs, crop stage | `PENDING_REVIEW` |
| Grey mildew<br>`COTTON_GREY_MILDEW` | 3 strong, 2 supporting | verified | wider area only; high | documented | geographically limited | none recorded | none | `PENDING_REVIEW` |
| Cercospora leaf spot<br>`COTTON_CERCOSPORA_LEAF_SPOT` | 3 supporting | partially verified | wider area only; low | documented | conflicting evidence | favourable conditions (1) | none | `PENDING_REVIEW` |
| Myrothecium leaf spot<br>`COTTON_MYROTHECIUM_LEAF_SPOT` | 5 supporting | partially verified | wider area only; low | documented | insufficient evidence | none recorded | none | `PENDING_REVIEW` |
| Target spot<br>`COTTON_TARGET_SPOT` | 4 supporting | verified | field record; high | documented | compared, not complete | none recorded | none | `PENDING_REVIEW` |
| Cotton rust<br>`COTTON_RUST` | 3 supporting | verified | wider area only; low | documented | insufficient evidence | none recorded | none | `PENDING_REVIEW` |
| Anthracnose<br>`COTTON_ANTHRACNOSE` | 2 strong, 4 supporting | verified | none found; unverified | documented | geographically limited | none recorded | none | `PENDING_REVIEW` |
| Root rot<br>`COTTON_ROOT_ROT` | 1 strong, 6 supporting | verified | named by source; medium | documented | compared, not complete | favourable conditions (1); prevention (1); regional guidance (1) | none | `PENDING_REVIEW` |
| Fungal boll rot<br>`COTTON_BOLL_ROT_FUNGAL` | 1 strong, 4 supporting | verified | wider area only; medium | documented | insufficient evidence | none recorded | none | `PENDING_REVIEW` |
| Internal boll rot<br>`COTTON_BOLL_ROT_INTERNAL` | 4 supporting | partially verified | wider area only; high | documented | insufficient evidence | none recorded | none | `PENDING_REVIEW` |
| Tobacco streak virus disease<br>`COTTON_TOBACCO_STREAK_VIRUS` | 3 strong, 3 supporting | verified | wider area only; medium | documented | conflicting evidence | favourable conditions (1) | none | `PENDING_REVIEW` |
| Parawilt<br>`COTTON_PARAWILT` | 3 supporting, 1 insufficient | partially verified | field record; high | documented | not disease specific | none recorded | none | `PENDING_REVIEW` |
| Root-knot and reniform nematodes<br>`COTTON_ROOT_NEMATODES` | 5 supporting | partially verified | named by source; medium | documented | compared, not complete | none recorded | none | `PENDING_REVIEW` |

## 4. Groundnut

| Entry | Symptoms | Cause | Gujarat evidence; relevance | India | Weather | Contradictions | Missing | Expert review |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Early leaf spot<br>`GROUNDNUT_EARLY_LEAF_SPOT` | 4 strong, 1 supporting, 1 indirect | verified | named by source; high | documented | insufficient evidence | none recorded | none | `PENDING_REVIEW` |
| Late leaf spot<br>`GROUNDNUT_LATE_LEAF_SPOT` | 3 strong, 1 indirect | verified | named by source; high | documented | conflicting evidence | favourable conditions (1); prevention (1); management.cultural (1) | none | `PENDING_REVIEW` |
| Rust<br>`GROUNDNUT_RUST` | 5 supporting | verified | named by source; medium | documented | insufficient evidence | none recorded | none | `PENDING_REVIEW` |
| Alternaria leaf spot and blight<br>`GROUNDNUT_ALTERNARIA_LEAF_DISEASE` | 2 strong, 3 supporting | verified | field record; high | documented | insufficient evidence | none recorded | none | `PENDING_REVIEW` |
| Groundnut rosette<br>`GROUNDNUT_ROSETTE` | 3 strong, 1 supporting, 1 indirect | verified | none found; not reported | not confirmed | geographically limited | none recorded | conditions, prevention | `PENDING_REVIEW` |
| Peanut bud necrosis disease<br>`GROUNDNUT_BUD_NECROSIS` | 6 strong | verified | named by source; high | documented | insufficient evidence | prevention (1); management.cultural (2); regional guidance (1) | none | `PENDING_REVIEW` |
| Peanut stem necrosis disease<br>`GROUNDNUT_STEM_NECROSIS` | 4 supporting | partially verified | none found; unverified | documented | unverified | management.cultural (1) | none | `PENDING_REVIEW` |
| Peanut clump disease<br>`GROUNDNUT_PEANUT_CLUMP` | 4 supporting | verified | old record; unverified | documented | insufficient evidence | prevention (1) | none | `PENDING_REVIEW` |
| Peanut mottle<br>`GROUNDNUT_PEANUT_MOTTLE` | 2 strong, 3 supporting | verified | old record; unverified | documented | insufficient evidence | management.cultural (1) | conditions, crop stage | `PENDING_REVIEW` |
| Collar rot<br>`GROUNDNUT_COLLAR_ROT` | 5 supporting | verified | named by source; high | documented | compared, not complete | none recorded | none | `PENDING_REVIEW` |
| Stem rot<br>`GROUNDNUT_STEM_ROT` | 3 strong, 2 supporting | verified | field record; high | documented | insufficient evidence | prevention (1) | none | `PENDING_REVIEW` |
| Dry root rot<br>`GROUNDNUT_DRY_ROOT_ROT` | 2 strong, 4 supporting | verified | named by source; high | documented | geographically limited | regional guidance (1) | none | `PENDING_REVIEW` |
| Aflatoxin risk (yellow mould)<br>`GROUNDNUT_AFLATOXIN_RISK` | 4 supporting | partially verified | field record; high | documented | unverified | none recorded | none | `PENDING_REVIEW` |
| Iron deficiency (lime-induced chlorosis)<br>`GROUNDNUT_IRON_CHLOROSIS` | 4 supporting | verified | named by source; high | documented | not disease specific | none recorded | none | `PENDING_REVIEW` |
| Web blotch<br>`GROUNDNUT_WEB_BLOTCH` | 2 strong, 2 supporting, 1 indirect | verified | none found; not reported | not in sources | geographically limited | none recorded | none | `PENDING_REVIEW` |
| Pepper spot and leaf scorch<br>`GROUNDNUT_LEAF_SCORCH` | 1 strong, 3 supporting | verified | none found; unverified | documented | geographically limited | none recorded | crop stage | `PENDING_REVIEW` |
| Root-knot nematode<br>`GROUNDNUT_ROOT_KNOT_NEMATODE` | 5 strong, 1 supporting, 1 indirect | partially verified | named by source; medium | documented | geographically limited | prevention (2) | none | `PENDING_REVIEW` |

## 5. Points that stay open even after an approval

| Entry or class | What stays visible |
| --- | --- |
| Leaf variegation | The dataset does not define the photo label, and the cause is not established. No virus or gene is named as the cause |
| Photo class "nutrition deficiency" (groundnut) | It does not say which nutrient is missing. **No nutrient may be named from it, also not iron.** The entry on iron deficiency is a separate text |
| Rosette | No source confirms it in India. The photo class may show another virus. No advice from this entry |
| Bud necrosis and peanut clump | Belong to the same disputed photo class as rosette. A photo cannot separate these viruses |
| Early and late leaf spot | The combined photo class is not split. Nobody has proof which photo shows which |

The program adds these notes itself. An approval of the text does not remove them.

## 6. Places: what may be claimed

| Gujarat evidence | Entries | What may be said today |
| --- | ---: | --- |
| `field_record` | 7 | A source reports it from fields in Gujarat |
| `named_by_source` | 12 | A source names Gujarat, without field records |
| `wider_area_only` | 10 | A source speaks about a zone that includes Gujarat. **This is not evidence for Gujarat** |
| `old_record` | 2 | Only an old report |
| `none_found` | 7 | We found nothing |

- For the 10 entries with `wider_area_only`, the ratings "high", "medium" or "low" come from the wider zone. An expert must confirm them.
- **An approval for Gujarat stays open while the knowledge base holds no evidence from Gujarat.** The program then shows `GEOGRAPHIC_OVERCLAIM`,
  even if two experts have signed. The evidence must be added first.
- "Documented in India" is not a statement about Gujarat.

## 7. How an entry gets reviewed

1. The data keeper prepares a sheet for each expert: `review-sheet --subject kb_entry`. It names the exact version to read.
2. The expert answers six questions for each entry: disease, symptoms, claims, place, weather and management.
3. The answers go into `expert_reviews.csv` and are signed in the login system. **That system does not exist yet.**
4. `knowledge` writes this review again, with the new state.

The rules are in the [expert protocol](02_EXPERT_REVIEW_PROTOCOL.md). The [30 open questions](../../agricultural-intelligence/KNOWLEDGE_BASE_EXPERT_REVIEW_QUEUE.md) come first, because
their answers change the text.

**If the text of an entry changes, all its approvals end.** Only the note about the review itself may change. When the agreed time is over, the entry
needs a new review too.

## 8. What an approval would not do

- It does not make an entry visible to farmers. That needs its own decision.
- It does not approve pesticide products. Their labels must be checked separately. No chemical advice is shown today.
- It does not approve a photo label, a model or a weather rule.

## 9. Command

```powershell
ml\.venv\Scripts\python.exe -m ml.field_validation knowledge --out "D:\private\reports"
```

An automatic test compares both tables and the CSV file with the knowledge base. It fails if they no longer match.

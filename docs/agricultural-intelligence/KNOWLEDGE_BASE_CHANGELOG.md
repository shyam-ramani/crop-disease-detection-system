# Knowledge base changelog

For developers and reviewers who use the knowledge base.

## 1.3.0, 26 December 2026

**Compatible with 1.2.0.** No disease ID, class name, endpoint or existing field was removed or renamed. No model, threshold or prediction response changed. No entry was approved by an expert.

### What callers will notice

| Change | Effect |
| --- | --- |
| New path `/v1/knowledge/diseases/{disease_id}/farmer` | The only view meant to be shown to farmers as it is. Today it returns a message and no content for every disease |
| New entry fields: `geographic_evidence`, `diagnosis` | None for clients that ignore unknown fields |
| New fields in disease lists: `geographic_evidence`, `diagnosis_labels`, `farmer_display_blockers` | None |
| New `farmer_display` in the chemical section | `NOT_APPROVED_FOR_FARMER_DISPLAY` for every disease today |
| Points with a `review_note` also have a `review_reason` | None |
| The 422 error text no longer mentions an image | None, unless a client compares the exact text |
| Files older than 1.3.0 are refused when the service starts | Knowledge paths answer 503. Predictions keep working |

### Facts corrected

We had read one table in the CICR guide (page 74) in the wrong order. We checked every rating again, and a test now protects them.

| Entry | Before | Now |
| --- | --- | --- |
| Cotton anthracnose | Minor in all zones | Listed for the South zone only |
| Cotton Cercospora leaf spot | South zone only; boll development to harvest | Minor in all three zones; flowering and boll setting in the South table |
| Cotton bacterial blight | "Up to 22.5 percent in Surat" | 12 percent in farmers' fields; 22.5 percent on a research farm |

### Gujarat relevance changed

| Entry | Before | Now | Reason |
| --- | --- | --- | --- |
| Fusarium wilt, internal boll rot | medium | high | CICR rates both major in the Central zone |
| Root rot | high | medium | CICR says both "widespread in Gujarat" and "minor in the Central zone" |
| Myrothecium leaf spot | medium | low | CICR rates it minor |
| Cercospora leaf spot, Verticillium wilt | unverified | low | CICR rates both minor in the Central zone |
| Cotton tobacco streak virus | unverified | medium | CICR rates it moderate in the Central zone |

### New validator rules

- Look-alikes must point to each other and stay within one crop.
- The Gujarat status must match the sources. Advice that rests only on foreign sources must say so.
- Two entries cannot share a name or scientific name unless each lists the other as a look-alike.
- A source must cover the crop it is used for.
- An approval needs a matching signed row in the entry tracker.
- A product can be shown only if its label was checked in the last year.

Details: [phase 2 report](phase-2-knowledge-base-completion/10_FINAL_PHASE2_KNOWLEDGE_BASE_REPORT.md).

## 1.2.0, 26 December 2026

**Compatible with 1.1.0.** No disease ID, class name, endpoint or existing field was removed or renamed. No model file changed.

### What callers will notice

| Change | Effect |
| --- | --- |
| New entry fields: `review_status`, `last_reviewed`, `gaps`, `evidence_locations` | None for clients that ignore unknown fields. A strict client must allow them |
| New `safety_notice` in treatment responses | Show it with treatment text |
| New optional source field `shares_content_with` | None |
| Rosette `advisory_message` reworded | None, unless a client compares the exact text |
| `evidence_level` changed in 7 entries | Values are the same set; only the entries differ |
| Neem advice moved from `biological` to `organic` | Read both sections, as before |

### Why the new fields were needed

| Field | Reason |
| --- | --- |
| `review_status` | One overall status that keeps research checks and expert approval apart |
| `last_reviewed` | Shows when the evidence was last checked. It is not an expert review date |
| `gaps` | Says openly what is missing and why, instead of leaving an empty field unexplained |
| `evidence_locations` | Lets a reviewer find the claim in the source |
| `shares_content_with` | Stops two copies of the same text from counting as two sources |

### New validator rules

- "Verified" needs two **independent** sources read in full.
- `evidence_level` and `review_status` must match the content. Research can never set expert approval.
- Every empty or unsourced core topic must be listed in `gaps`.
- A disputed label can never be research verified.
- Every reference needs a page or section.
- No pesticide name or spray timetable outside the hidden chemical list.

### Entries changed (28)

| Entry | Parts | Why |
| --- | --- | --- |
| Cotton: Alternaria leaf spot | cause, management, region | Cause lowered to partly verified: only CICR names all three species. A trial point that depended on a fungicide was removed |
| Cotton leaf curl disease | management | Neem moved from biological to organic and worded as what CICR describes |
| Cotton: Fusarium wilt | spread, look-alikes | Spread split by source; root rot added as a look-alike |
| Cotton: Verticillium wilt | region | Region text corrected: a Surat paper lists it for two other states |
| Cotton: Leaf reddening | symptoms, early signs, late signs, crop stage, prevention, management | Symptoms rewritten to match the one source read in full. Prevention marked as project guidance |
| Cotton: Leafhopper (jassid) injury | management | Insect count for spraying removed. Neem moved to organic. Natural enemies added |
| Cotton: Herbicide injury | symptoms, conditions, crop stage, prevention | Conditions, stage and prevention now have a source. Leaf cupping removed: the source meant soybean |
| Cotton: Leaf variegation | other names, cause, affected parts, symptoms, development, conditions, prevention, region, look-alikes | Filled from one commercial guide. The label itself stays unconfirmed |
| Cotton: Grey mildew | management | Wettable sulphur removed from the open text, because it is a fungicide |
| Cotton: Cercospora leaf spot | symptoms | Spot description reworded to match the source |
| Cotton: Anthracnose | cause, symptoms, management, region | CICR added: it rates the disease minor in every zone (**wrong, corrected in 1.3.0**). Crop hygiene added from EPPO. "Widespread" corrected to the paper's own wording |
| Cotton: Root rot | early signs, conditions, prevention | Joined claims split. Conflict on wet and dry weather recorded |
| Cotton: Fungal boll rot | early signs, spread, prevention | Joined claims split, so each source backs only what it says |
| Cotton: Tobacco streak virus disease | cause, symptoms, conditions, management, region | Conflict on conditions recorded. CICR zone rating added. Neem moved to organic |
| Groundnut: Early leaf spot | cause, symptoms, early signs, late signs, conditions, crop stage, prevention, management, look-alikes | Independent United States sources and ICAR-DGR added. Fungicide name and spray days removed |
| Groundnut: Late leaf spot | cause, symptoms, early signs, late signs, development, spread, conditions, crop stage, prevention, management | Independent sources added. Temperature conflict recorded. Fungicide name and spray days removed |
| Groundnut: Rust | cause, early signs, conditions | Early signs lowered: the two sources share wording. Temperature added |
| Groundnut: Alternaria leaf spot and blight | symptoms, early signs, late signs | Sources that repeat each other no longer count as two; claims split |
| Groundnut rosette | cause, symptoms, late signs, spread, crop stage, region, look-alikes | Virus reference added. Region text now says what the sources cover and how old they are |
| Peanut bud necrosis disease | prevention, management, region, look-alikes | Plant extract sprays removed. Conflicts on sowing date and hot spots recorded |
| Peanut mottle | cause, symptoms, development, spread, prevention, management, region, look-alikes | Virus reference added. Old Indian survey described correctly. United States advice added and marked |
| Groundnut: Collar rot | prevention, management | Tolerant varieties and sowing depth added from ICAR-DGR. Treatment timing removed |
| Groundnut: Stem rot | symptoms, early signs, late signs, conditions, prevention, management | Temperature corrected to 25 to 30 C. Rotation crops named as in the sources |
| Groundnut: Dry root rot | prevention, region | Prevention now has a source. Conflict about Gujarat recorded |
| Groundnut: Aflatoxin risk (yellow mould) | prevention, management, region | Prevention and drying advice now have sources. The 2022 to 2024 survey result is stated more exactly |
| Groundnut: Web blotch | symptoms, late signs | Symptoms split by source |
| Groundnut: Pepper spot and leaf scorch | cause, symptoms | Cause now backed by independent sources; symptoms split by source |
| Groundnut: Root-knot nematode | symptoms, early signs, late signs, spread, conditions, crop stage, prevention | Conditions, stage and spread added from a Florida guide. Conflict on maize recorded |

**Text unchanged (10):** Cotton: Bacterial blight; Cotton: Myrothecium leaf spot; Cotton: Target spot; Cotton rust; Cotton: Internal boll rot; Cotton: Parawilt; Cotton: Root-knot and reniform nematodes; Peanut stem necrosis disease; Peanut clump disease; Groundnut: Iron deficiency (lime-induced chlorosis). These only gained the new fields.

### Sources

- Added: `SRC_DPV_GRV`, `SRC_DPV_GRAV`, `SRC_DPV_PMV`, `SRC_OKPMV`, `SRC_UFNEM`, `SRC_PLANTIX_VAR`.
- `SRC_IBE36`: licence corrected to non-commercial sharing only.
- `SRC_AFLA25`: its abstract now opens and was read.
- `SRC_RED_R`, `SRC_HERB`, `SRC_SARCLD` and `SRC_ROS`: limits described more exactly.

### Files

| File | Change |
| --- | --- |
| `ml/knowledge_base/cotton/`, `groundnut/`, `sources/sources.json`, `index.json` | Content and version |
| `ml/knowledge_base/schema/` | New fields |
| `ml/knowledge_base/validation/` | New rules and tests |
| `ai-service/app/core/label_safety.py` | Rosette message |
| `ai-service/app/services/knowledge.py` | `safety_notice`; status fields in the disease list |
| `ai-service/tests/test_label_safety.py`, `test_knowledge.py` | Exact message, new version and new fields |
| Documents 02, 03, 04, 07, 08, 09, 10 and 12 | Updated to match |

## 1.1.0, 26 December 2026

Filled nine entries, added 16 sources, added source review fields and marked the rosette label as disputed. See [document 08](08_TESTING_AND_VALIDATION_REPORT.md).

## 1.0.0, 26 December 2026

First version: 38 entries and 45 sources.

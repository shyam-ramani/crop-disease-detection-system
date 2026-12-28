# V3: diseases covered and missing

For: Member 1, the project lead and reviewers. Date: 27 December 2026.

**V3 adds no new disease. It adds two sources for diseases that V1 already knows. For the important missing diseases of Gujarat we found no usable open photos.**

| Letter | Meaning |
| --- | --- |
| A | Already in the model |
| B | Missing from the model |
| C | Usable images exist |
| D | Too few images, or only one source |
| E | Label conflict or broad label |
| F | Licence blocks research use |
| G | Images are known, but access is blocked |
| H | More images are required before any training |

| Crop | Disease or condition | Category | Evidence for Gujarat in our sources |
| --- | --- | --- | --- |
| Cotton | Bacterial blight | A, C | South Gujarat field studies |
| Cotton | Alternaria leaf spot | A, C, D | South Gujarat field studies |
| Cotton | Leaf curl disease | A, C | None found. Mainly the north of India |
| Cotton | Fusarium wilt | A, C, D | Named by CICR |
| Cotton | Verticillium wilt | A, C, D | Wider area only |
| Cotton | Leaf reddening | A, C, D | Wider area only |
| Cotton | Leafhopper injury | A, C, D | Wider area only |
| Cotton | Herbicide injury | A, C, D | Named by NAU |
| Cotton | Leaf variegation | A, C, D, E | None found |
| Cotton | Grey mildew | B, C, D, H | Wider area only |
| Cotton | Cercospora leaf spot | B, C, D, H | Wider area only |
| Cotton | Target spot | B, D, G, H | Surat, Bharuch and Narmada |
| Cotton | Fungal boll rot | B, D, G, H | Wider area only |
| Cotton | Parawilt | B, H | Surat |
| Cotton | Root rot | B, H | Named by CICR |
| Cotton | Internal boll rot, tobacco streak virus, rust, Myrothecium leaf spot, anthracnose, nematodes | B, H | Mixed, mostly wider area |
| Groundnut | Early leaf spot | A, C | Named by JAU |
| Groundnut | Late leaf spot | A, C | Named by JAU |
| Groundnut | Rust | A, C | Named by JAU |
| Groundnut | Alternaria leaf spot | A, C, D | Junagadh, Rajkot and Kutch |
| Groundnut | Nutrition deficiency | A, C, D, E | Iron deficiency: two sources |
| Groundnut | Rosette | B, C, E | None found. Not confirmed in India |
| Groundnut | Web blotch | B, C, D | Not reported from India |
| Groundnut | Stem rot | B, H | Saurashtra, 76 sites |
| Groundnut | Bud necrosis | B, H | One source names Saurashtra |
| Groundnut | Collar rot, dry root rot | B, H | Named by JAU |
| Groundnut | Aflatoxin risk | B, H | Junagadh, Jamnagar and Amreli |
| Groundnut | Stem necrosis, clump, mottle, leaf scorch, nematodes | B, H | Old or no records |

- **All labels and all entries still wait for an expert** (`EXPERT_VERIFICATION_REQUIRED`).
- No source is in category F. Two sources have an open licence question, which blocks commercial use. See [the sources](03_NEW_DATASET_SELECTION_AND_PROVENANCE.md).
- The evidence column comes from the [Gujarat relevance audit](../agricultural-intelligence/phase-2-knowledge-base-completion/04_INDIA_GUJARAT_RELEVANCE_AUDIT.md).
  **No photo in this project is known to come from Gujarat.**

## Severity

Only cotton leaf curl has photos with a recorded stage (72 early, 78 later). For every other disease, mild, medium and severe cases cannot be counted.
So V3 does not estimate severity.

## Why grey mildew, Cercospora leaf spot and web blotch were not added

| Disease | Photos | Reason |
| --- | ---: | --- |
| Grey mildew | 25 | One source, mostly one camera, below the project's minimum of 100 |
| Cercospora leaf spot | 40 | The same |
| Web blotch | 116 | One source, not reported from India. The earlier experiment failed on Indian photos |

They are more useful as a test: does the model hold back when it meets a disease that it does not know?

## What to collect first

Groundnut bud necrosis, stem rot and collar rot, and cotton grey mildew and target spot. Use the
[field collection package](../agricultural-intelligence/field-collection/README.md): at least 100 photos of 60 plants to try training, and 300 plants on 10
farms to trust a result.

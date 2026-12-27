# 4. Evidence traceability

For reviewers and developers. Engine version 1.0.0, 26 December 2026.

**Every step can be traced to one claim, its sources and its place.** A step without a claim or a source cannot be built: the schema refuses it.

## Claim ID

The knowledge base gives its claims no ID, so the engine works one out:

```text
COTTON_BACTERIAL_BLIGHT/cultural/1be19acb
entry                   field    first 8 characters of a SHA-256 fingerprint of the text
```

- The same text always gives the same ID.
- **If the text changes, the ID changes.** The old ID then points to nothing, and the new claim is withheld until someone sorts it.
- The [claim register](../phase-2-knowledge-base-completion/CLAIM_REGISTER.csv) does not hold these IDs yet. Find a claim there by its entry and text.

## What each step carries

| Field | Content |
| --- | --- |
| `action` | Exact claim text |
| `evidence_claim_ids`, `source_ids` | Where it comes from |
| `geographic_applicability` | How local the evidence is |
| `verification_status` | Always `EXPERT_APPROVED`, because nothing else is served |

The `evidence` list adds, for each claim, the entry, the strength, and the publisher and link of each source. We leave out source titles, because some could name a product.

## Place

| Value | Meaning | Served? |
| --- | --- | --- |
| `GUJARAT` | A source about Gujarat | Yes |
| `INDIA_INCLUDING_GUJARAT` | A national source that covers Gujarat | Yes |
| `INDIA_GUJARAT_UNCLEAR` | From another part of India, such as Tamil Nadu | No |
| `INTERNATIONAL_ONLY` | Abroad or worldwide only | No |
| `NOT_ESTABLISHED` | No trusted source | No |

Only sources that we read in full count here, and commercial websites do not. If two claims share the same text, the step gets the less local value.

Of the 54 usable claims, 53 are `INDIA_INCLUDING_GUJARAT` and only 1 is `GUJARAT`. **The advice would be national advice for the most part, not Gujarat research.**

## Strength

The engine uses the same rule as the knowledge base validator, and a test compares the two for all 115 claims. Strength says how many sources agree. It is not expert approval.

## Example

This comes from a **test copy with a made-up approval**. The real service returns no steps today.

```json
{
  "recommendation_type": "NUTRITION",
  "title": "Balance fertiliser",
  "description": "Field care step listed for: Bacterial blight.",
  "action": "Avoid too much nitrogen; keep potash balanced",
  "reason": "An expert approved this step. It is based on a national source that covers Gujarat.",
  "evidence_claim_ids": ["COTTON_BACTERIAL_BLIGHT/cultural/1be19acb"],
  "source_ids": ["SRC_CICR"],
  "geographic_applicability": "INDIA_INCLUDING_GUJARAT",
  "verification_status": "EXPERT_APPROVED",
  "safety_notes": [
    "This is general field care. It is not promised to stop the problem.",
    "Do not use any product based only on this advice."
  ]
}
```

# 2. Architecture

For developers. Engine version 1.0.0, 26 December 2026.

**The engine is a separate module in the AI service. It reads the loaded knowledge base, runs no model, and changes no prediction.** It writes no advice of its own: an advice text is always copied from the knowledge base word for word.

## Steps

```text
prediction values
   |
1. eligibility   prediction status -> model class -> knowledge entry
   |             any failure: safe message, no advice
2. evidence      each knowledge base point becomes a claim with an ID, a strength and a place
   |
3. builder       usable claims become items, grouped by kind of step
   |
4. safety        checks everything again, and withholds all advice if one rule fails
   |
response
```

## Files

All are in `ai-service/app/`.

| File | Job |
| --- | --- |
| [services/recommendation_engine/engine.py](../../../ai-service/app/services/recommendation_engine/engine.py) | Runs the steps and fills the response |
| [eligibility.py](../../../ai-service/app/services/recommendation_engine/eligibility.py) | Decides whether advice is allowed, with a code for every reason |
| [evidence.py](../../../ai-service/app/services/recommendation_engine/evidence.py) | Makes claims and says which are usable. Since Phase 6 the general part is in [claims.py](../../../ai-service/app/services/claims.py) |
| [builder.py](../../../ai-service/app/services/recommendation_engine/builder.py) | Makes the items |
| [safety.py](../../../ai-service/app/services/recommendation_engine/safety.py) | Final check |
| [messages.py](../../../ai-service/app/services/recommendation_engine/messages.py) | Every fixed text a farmer can see |
| [claim_categories.json](../../../ai-service/app/services/recommendation_engine/claim_categories.json) | What kind of step each claim is |
| [schemas/recommendation.py](../../../ai-service/app/schemas/recommendation.py) | Request and response |
| [api/recommendation_routes.py](../../../ai-service/app/api/recommendation_routes.py) | The endpoint |

## Main decisions

| Decision | Reason |
| --- | --- |
| Use the knowledge base that the service already loads | One copy, one version, one approval rule |
| Copy claim text exactly | No text generator can add advice that no source supports |
| Keep the kind of step outside the knowledge base | Version 1.3.0 stays unchanged |
| Stop at the first prediction problem, but list every problem of an entry | Farmers get one message; reviewers see all the work left |
| Same input, same ID | Easy to test, and safe to repeat |

## Kinds of step

| Type | Used now? |
| --- | --- |
| `MONITORING`, `FIELD_SANITATION`, `WATER_MANAGEMENT`, `CULTURAL_PRACTICE`, `NUTRITION` | Yes, if a usable claim exists |
| `BIOLOGICAL` | Off. The knowledge base does not clear neem or biological products for farmers |
| `CHEMICAL` | Off |

We sorted the claims by reading them. This says what a step is about, not whether it is right. Five claims are withheld: four could lead to spraying because they say "control" without saying how, and one names a product.

## Relation to the backend engine

Member 2's backend has its own engine with its own data. The two are not connected. [Document 8](08_MEMBER_2_INTEGRATION_HANDOFF.md) explains the choice to make.

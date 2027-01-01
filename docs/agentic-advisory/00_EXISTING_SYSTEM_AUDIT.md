# Agentic advisory: what already existed

For: the team. Date: 27 December 2026.

**Most of what an advisory needs was already in the AI service. The new module reuses it. Two things were missing in the whole project: a way to prove
that a prediction is real and belongs to the farmer, and a place for soil tests.**

| # | Topic | What exists | Used by the advisory |
| --- | --- | --- | --- |
| 1 | Prediction flow | App, then backend, then `/predict/{crop}`. The AI service gives an id but stores nothing. The backend stores the record | Reads the stored record, never the photo |
| 2 | Recommendation engine | `/v1/recommendations`: a strict check of the prediction, word-for-word steps, a word filter for chemicals and doses | Check, categories and word filter are reused |
| 3 | Knowledge base | Version 1.3.0: 38 entries, 67 sources. **No entry is approved by an expert** | The only origin of steps |
| 4 | Environmental intelligence | Checks sensor messages of a farm | Stays separate. Its place format is reused |
| 5 | Risk engine | Compares sensor readings with documented conditions. Gives no risk level | Not called: district weather is not a field reading |
| 6 | API | One FastAPI service. Research addresses are off by default and outside the agreed contract | Same pattern |
| 7 | Data structures | Evidence, place and prediction types | Reused |
| 8 | Tests | 1,021 tests of the AI service before this work | All kept, none changed |
| 9 | Integration gaps | The backend has no state, district, crop stage or soil test for a farm | [Handoff](09_MEMBER2_INTEGRATION_HANDOFF.md) |
| 10 | Security | The AI service has no login. A key check is written but not applied | The advisory has its own signature |
| 11 | Parts to reuse | Claim tracing, display rule, logging, counters, error format | Reused |
| 12 | Parts not to build twice | Disease models, risk rules, knowledge base, recommendation texts | Not duplicated |

## Problems found, not changed here

| Problem | Owner |
| --- | --- |
| The backend shows held-back results as disease names. A patch waits for approval | Member 2 |
| The backend adds fixed tips to each result and marks them as verified. No source is stored for them | Member 2 |
| The backend can store made-up results (`MOCK`). The advisory refuses them | Member 2 |

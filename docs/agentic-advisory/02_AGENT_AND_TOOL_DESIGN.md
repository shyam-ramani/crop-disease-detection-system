# Agentic advisory: tools and planner

For: developers. Date: 27 December 2026.

**Fixed rules run the advisory. A language model is optional, switched off, and was never called for real. Exact limits and formats are in
[advisory-tools.json](contracts/advisory-tools.json).**

| Tool | Always | Internet | When it runs | If it fails |
| --- | --- | --- | --- | --- |
| `soil` | Yes | No | First | Soil counts as missing |
| `knowledge_base` | Yes | No | Prediction is accepted | No advice |
| `weather` | No | Yes | Farmer agreed, district is known, a step is usable | No word about weather |
| `research` | No | Yes | Prediction is accepted | Empty list |
| `source_check` | No | Yes | A step is usable | Links count as not checked |

`tool_steps` in each answer shows what ran, what was skipped and why.

## Planner

| | Rules (default) | Language model (optional) |
| --- | --- | --- |
| Chooses | All optional tools, order of the knowledge base | Optional tools and the order of the claims |
| Can add text | No | No. An answer with any other field is thrown away |
| Can remove a step | No | No. Each claim id must come back exactly once |
| Sees | Nothing outside | Crop, crop stage, public claims. No farmer, farm, place or confidence |
| Limits | None needed | 1 call, 5 s, 4,000 output tokens, a daily token limit |
| Cost | None | At most about 0.09 US dollars for a call at the list price of 27 December 2026 |

To switch the model on, three things are needed: approval, a key, and the package `anthropic` (not installed). The default model is Claude Opus 5.6. Its
provider keeps data for 30 days. If it declines a question, the provider may let another of its models answer.

## Limits

| What | Value |
| --- | --- |
| Whole advisory, one tool, one web request | 9 s, 4 s, 3 s |
| Repeats after a failure | 1, never after "too many requests" |
| Weather kept, papers kept, same request kept | 30 minutes, 24 hours, 5 minutes |
| Requests in a minute | 30 in total, 6 for a farmer. Both can be set |

These counters live in memory. With several processes, each has its own.

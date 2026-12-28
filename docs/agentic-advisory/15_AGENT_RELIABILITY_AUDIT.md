# Agentic advisory: how reliable is the agent, and how safe is the signed request?

For: the team. Date: 27 December 2026.

**The agent cannot invent a step, because it can only copy checked statements. The signed request now stops copies, old requests and changed content. What stays
open is outside this code: whether the backend checks the record before it signs, and whether an expert agrees with the steps.**

## 1. The agent

| Question | Answer | Proof |
| --- | --- | --- |
| Can a language model invent a step? | No. It can only return tool names and ids of statements | 10 wrong answers, all thrown away |
| Can it leave out a warning or a step? | No. Each id must come back exactly once | Same test |
| Can it change the photo result? | No. No tool gets a way to write it, and the last check compares it | Test for each field |
| Can the agent run without end? | No. 5 tools, each once, 4 s each, 9 s together | Test with the time used up |
| Repeats after a failure | One, never after "too many requests" | Test |
| Can a web page or paper give orders? | No. They never reach the language model and never become a step. Papers with orders are dropped | Test |
| Statement without a usable source | Held back, with the reason in the answer | Test |
| Sources that disagree | Held back, with a warning | Test |
| Service fails | The answer says so. No value is filled in | Test for weather, papers and links |
| Order of steps | May change. The text may not | Word-for-word test over all results |
| Can one trace a step? | Yes: id of the statement, sources, version of the knowledge base and of the program, tools used | In each answer |
| Last check | Works everything out again, now also whether the prediction allows steps at all | 23 changed answers, all found. 7 uncertain predictions, all found |

**Limits**

- The last check uses the same functions as the build. A fault in such a function would pass both. The word-for-word tests lower this risk.
- "Word for word" means: as in our knowledge base. Whether the knowledge base says the same as the source was checked by reading, and one step failed
  ([evidence audit](13_AGRICULTURAL_EVIDENCE_AUDIT.md)).
- The language model was never called for real. No key and no approval exist.
- The filter for orders in papers knows typical phrases only. The real protection is that papers cannot reach a step.

## 2. The signed request

| Question | Answer |
| --- | --- |
| How is it made? | HMAC-SHA256 with a shared key over time, a one-time value and the exact bytes of the body |
| Which form of JSON? | None is needed. The bytes are signed as sent, so two programs cannot disagree about spaces or order |
| Comparison | In constant time |
| Valid for | 5 minutes before and after the time in the header |
| Sent twice | Refused with 409. The value is remembered for 10 minutes |
| Checked when | Before the content is parsed. The headers even before the body is read |
| Key | From the settings of the server, at least 32 characters. Too short or missing: 503 |

| Attack | Answer | Test |
| --- | --- | --- |
| No, empty or wrong signature | 401 | Yes |
| Changed content, time or one-time value | 401 | Yes |
| Older or newer than 5 minutes | 401 | Yes |
| Same request again | 409 | Yes, also with Node on a running server |
| Another farmer or another farm | 403 | Yes |
| Prediction without a farm, too old, or dated in the future | 200 without steps | Yes |
| Wrong prediction id | 422, 8 forms tried | Yes |
| Withdrawn, failed or made-up prediction | 200 without steps | Yes |
| Broken content | 401 unsigned, 422 signed | Yes |
| Too large, also without a stated length | 413 | Yes |
| Too many calls | 429 with `Retry-After`. Unsigned calls do not use up the limit | Yes |
| No key on the server | 503 | Yes |
| Key or farm values in log or answer | Not found, also when a tool or the service fails | Yes |

To see whether these tests really notice a fault, 13 rules were switched off one by one in a separate copy. **All 13 were noticed.**

## 3. A valid signature is not a proof of a real prediction

The signature proves that somebody with the key sent the request. The AI service stores no predictions, so it cannot look the record up.

| Check | AI service | Backend must do |
| --- | --- | --- |
| Id has a valid form | Yes | |
| Id exists in the database | **Cannot** | Yes |
| Values are those of the record, not of the browser | **Cannot** | Yes |
| Crop and disease fit together | Yes | |
| Status, confidence, age | Yes, for the values it gets | Send the true values |
| Prediction, farm and farmer belong together | Yes, for the ids it gets | Take the farmer from the login |
| Withdrawn | Yes, if told | Set `invalidated` |

**The backend has no such code yet.** So this chain is not proven from end to end.

## 4. Left open

| Risk | Size | What helps |
| --- | --- | --- |
| Used values and limits are kept in memory. After a restart, or with several processes, a captured request could work once more within 5 minutes | Small. The answer holds only a draft | Https between the servers. A shared store if there are several processes |
| One key, no overlap when it is changed | Short pause at the change | Change it on both servers at the same time |
| A slow sender can hold a connection open | Same for every address of the service | Time limits in front of the service |
| Whoever has the key can write any prediction | Large | Keep the key only on the two servers, and change it after any suspicion |

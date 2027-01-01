# Agentic advisory: security and privacy

For: the team and the project lead. Date: 27 December 2026.

**The advisory trusts only a request signed by the backend. It sends no farmer data to anybody. A lawyer has not checked this page, and it makes no legal
statement.**

| Danger | Protection | Tested |
| --- | --- | --- |
| Somebody invents a prediction | Signature over the whole request, valid for 5 minutes and only once | Yes |
| A farmer uses another farmer's record | Owner of prediction, farm and login must match. The answer does not tell which one failed | Yes |
| A web page gives orders to the system | Pages and papers are never sent to a language model and never become steps. Suspicious records are dropped | Yes |
| A language model writes advice | It can return tool names and claim ids only | Yes |
| An address leads to an internal machine | https only, fixed list of hosts, every address and redirect checked, connection to the checked address | Yes |
| A slow or huge answer | Limits on time and size | Yes |
| Too many calls | Limits for each farmer and in total | Yes |
| Secrets in logs | Keys are hidden in the settings object. The log holds ids of prediction and advisory, no farmer, farm or place, also after an error | Yes |

## What leaves the server

| Receiver | Data |
| --- | --- |
| Open-Meteo | Rounded position of a district town, only if the farmer agreed |
| Europe PMC | Crop and disease names |
| Hosts in the source register | The address of the page |
| Language model, if ever switched on | Crop, crop stage, public claims |

## Storage

Nothing is written to disk. An answer stays in memory for up to 5 minutes, so that a repeated request costs nothing. It holds the ids, state, district and
soil values of the request.

More detail: [reliability and signature](15_AGENT_RELIABILITY_AUDIT.md), [privacy](18_PRIVACY_AND_DATA_SAFETY.md).

## Left open

- The backend has to do its part: check the login and read the record itself. A signature proves who sent the request, not that the backend checked well.
- Used requests are remembered in memory only. After a restart, or with several processes, one could work once more within 5 minutes.
- Use https between the two servers if they are not on the same machine.
- Limits count in one process only.
- The consent text and the time of storage are not decided.

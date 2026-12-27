# Integration — Proof of the backend at the AI service

For: Member 1, Member 2 and the project lead. Date: 27 December 2026.

**Today the AI service answers everybody. A key check is built and tested as a proposal, but it is not switched on: decision 2 is missing. The key
alone is not complete protection. It also needs a private network, encryption outside one computer, and a safe place for the key.**

## 1. At a glance

| Item | Answer |
| --- | --- |
| Findings | No key, a wrong key and an empty key all get `200` |
| Evidence | [Results of today](e2e/results_today.json), topic "caller" |
| Owner | Member 1: check. Member 2: key in the backend, network, Compose. Both and the project lead: choice of method |
| Required action | Decision 2, then the steps in section 5 |
| Implementation status | [Patch](proposals/member1-service-key.patch) ready, not applied |
| Test evidence | 881 AI tests passed, 17 skipped, none failed on a copy with the patch. [End to end](e2e/results_with_both_proposals.json): `401` for all three |
| Remaining blockers | Decision 2, private network, place for the key |
| Approval status | None received |

## 2. Options

| | Method | Protects against | Not against | Effort |
| --- | --- | --- | --- | --- |
| A | Private network only | Callers from outside | Another program inside the network | Small |
| B | Shared key in `X-API-Key` | Callers without the key | A stolen key, reading along without encryption | Small. The backend already sends it |
| C | Signed token that ends after a short time | Also: old copies of a call | A stolen signing key | Medium |
| D | Certificates on both sides | Also: a false service | Mistakes with certificates | Large |

**Our view, not a decision:** A and B together for the start. C or D if both services run on different networks.

## 3. How the proposal works

| Point | Rule |
| --- | --- |
| Header | `X-API-Key`, exactly one |
| Key | 32 to 256 characters. A shorter key stops the start |
| Open paths | `/health` and `/ready` only |
| Protected | Everything else, also `/models`, `/metrics`, `/docs` and unknown paths |
| Wrong or missing | `401` with the code `UNAUTHORIZED`, before the photo is read |
| Setting | `AI_SERVICE_API_KEYS`: one key, or two while it is being changed |
| Shared installation | `AI_REQUIRE_API_KEY=true`: the service does not start without a key |
| One developer's computer | Without a key it stays open as today, with a warning at the start |
| Comparison | Takes the same time for every wrong key of the same length |
| Log | Shows that a call was refused, never a key |

The check reads the real path of the call. The address in the `Host` header can be forged, so it is not used.

**For Member 2:** monitoring of `/metrics` then needs the key too. If you want it open inside the network, please say so before the decision.

## 4. Tests of the proposal

| Case | Result |
| --- | --- |
| Missing, wrong, empty, shortened key | `401` |
| Malformed: two headers, two keys in one, other characters, other header | `401` |
| Correct key | `200` |
| 12 protected paths without a key | `401` |
| `/health` without a key | `200` |
| Forged address in the `Host` header | `401` |
| Log and answers contain no key | Passed |
| Change of the key: both work, then only the new one | Passed |
| Backend receives `401` | User gets an error (`502`). Nothing is stored |

## 5. Order of the introduction

1. Project lead and both members decide (decision 2).
2. Member 2 creates a key with a random generator and stores it outside Git: `AI_SERVICE_API_KEY` in the backend.
3. Member 2 adds this setting to Compose. **It is missing there today**, so the backend in a container would send no key.
4. Member 1 applies the patch and sets the same key in `AI_SERVICE_API_KEYS`, with `AI_REQUIRE_API_KEY=true`.
5. Both run the end-to-end test.
6. Member 2 closes port 8000 from outside.

**Way back:** set `AI_REQUIRE_API_KEY=false` and empty the key list, then start again. No data changes.

## 6. Changing the key

1. AI service: old and new key, then start again.
2. Backend: new key, then start again.
3. AI service: only the new key, then start again.

If a key becomes known, leave out the overlap: set the new key on both sides at once and accept a short break.

Open points for Member 2 and the project lead: how often the key changes, who may see it, and where it is stored.

## 7. What the key does not do

- It does not encrypt. Outside one computer the connection needs TLS or a protected network.
- It names the backend, not the farmer. The backend must still check who owns a farm.
- It does not limit the number of calls.
- A stolen key works until it is changed.

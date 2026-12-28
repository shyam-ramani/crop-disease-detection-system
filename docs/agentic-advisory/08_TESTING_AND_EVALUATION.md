# Agentic advisory: tests

For: the team. Date: 27 December 2026.

**2,290 tests passed, 2 were skipped, none failed. The tests show that the rules hold. They do not show that a step helps in a field.**

| Suite | Passed | Skipped |
| --- | --- | --- |
| Advisory (new) | 184 | 0 |
| AI service, tests from before | 1,019 | 2 |
| Knowledge base | 101 | 0 |
| Field validation | 456 | 0 |
| Data pipeline | 177 | 0 |
| Experiments and V3 research | 219 | 0 |
| Backend, not changed | 127 | 0 |
| Frontend, not changed | 7 | 0 |

Skipped: one needs a graphics card, one needs the right to make symbolic links in Windows. Both were skipped before this work too.

## What the new tests cover

| Group | Examples |
| --- | --- |
| Eligibility | 21 kinds of uncertain or wrong predictions. No tool runs for them |
| Signature and owner | Missing, wrong, old or moved signature. Farm of another farmer |
| Weather | Old, wrong place, wrong unit, impossible value, missing rain, time limit, no consent |
| Soil | Laboratory, farmer, district, simulated, old, conflicting, missing |
| Research | Old, no date, other crop, disease or region, withdrawn, text that gives orders |
| Steps | Word for word as in the source, soil test needed, crop stage, both languages |
| Chemicals | 11 incomplete or foreign records, and a complete one |
| Language model | 10 wrong answers, among them a diagnosis, a new confidence and a dose |
| Last check | 22 changes of a finished answer. All were found |
| Rest of the service | Same prediction with and without the advisory. Defaults of V1 and V2 |

No test uses the internet. The weather is one recorded answer. Papers, approvals and product records in tests are made up and marked as such.

## Runs with real services

| Run | Result |
| --- | --- |
| Local server, signed calls from Node | 6 examples answered as expected. Wrong key: 401. Seventh call in a minute: 429 |
| Open-Meteo, Europe PMC | Real answers |
| Link check | CICR and TNAU opened. ICAR-DGR did not answer |
| Time | 4.6 s for the first call with all three web tools, 7 ms when the answers were already known |
| `/predict/cotton` on the same server | Works as before |

## Not tested

- The language model with a real provider. There is no key and no approval.
- A call through the real backend. Member 2 has not built it.
- Many users at the same time.
- The Gujarati texts with a native reader.
- Any use in a field.

## How to run

```powershell
cd ai-service
.\venv\Scripts\python.exe -m pytest -q tests\test_agentic_advisory.py
.\venv\Scripts\python.exe tests\contract\export_advisory_contract.py   # after a change of the contract
```

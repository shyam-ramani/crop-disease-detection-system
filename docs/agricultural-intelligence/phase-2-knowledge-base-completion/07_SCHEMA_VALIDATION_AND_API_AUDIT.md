# 7. Schema, validation and API

For developers. Knowledge base and schema version 1.3.0, 26 December 2026.

**A valid entry is no longer treated as a finished one.** The validator checks the structure and rules, and reports completeness, evidence, Gujarat, approval and display separately.

## Six separate answers

| Level | Question | Result now |
| --- | --- | --- |
| 1. Structure | Are the files well formed, and do all rules pass? | 38 of 38, 0 errors |
| 2. Content | Are all core topics filled? | 34 of 38 |
| 3. Evidence | Are cause and signs verified, with no weak or conflicting claim? | 3 of 38 |
| 4. Geography | Does a source name Gujarat? | 19 of 38 |
| 5. Expert | Is there a signed approval? | 0 of 38 |
| 6. Farmer display | May it be shown? | 0 of 38 |

The three entries that pass level 3 are cotton bacterial blight, cotton Fusarium wilt and groundnut early leaf spot. Passing one level never implies another.

```powershell
ml\.venv\Scripts\python.exe ml\knowledge_base\validation\validate_kb.py
```

`RESEARCH_VERIFIED` (8 entries) is a narrower label: two full, independent sources for the cause and for the early or late signs. Do not read it as "everything is verified".

## Problems found in the validator, and fixed

| Problem | Fix |
| --- | --- |
| One-way look-alikes passed | Both entries must list each other |
| Gujarat relevance was free text with no check | It must match the sources |
| Foreign advice could look local | It must say where it comes from, or carry a note |
| "Approved" needed only a name | A matching signed row must exist in the tracker |
| Doses and pesticide names were checked in some fields only | All served text is checked |
| The same disease could be added under a second ID | Names and scientific names must be unique, or explained |
| A cotton source could support a groundnut entry | The source must cover the crop |

## Tests for each required mistake

Each test breaks a copy of the data and checks that the validator reports it.

| Mistake | Caught by |
| --- | --- |
| Missing source | "claim without a source", "chemical without source" |
| Broken reference | "unknown source", "uncited reference", "no place in the source" |
| Unsupported claim | "over-claimed evidence", "excerpt called verified", "Gujarat claimed without evidence" |
| Duplicate disease | "duplicate id", "same disease twice" |
| Wrong crop | "wrong crop", "source about the other crop" |
| Missing uncertainty | "uncertainty not stated", "laboratory need hidden", "uncertain place hidden", "photo called enough" |
| Unsafe chemical advice | "pesticide outside the hidden list", "dose", "spray timetable" |
| Unapproved product | "chemical shown without approval", "approved product, label too old" |
| False approval | "review without reviewer", "research called expert approval", and the signed record test |
| Incomplete entry | "incomplete called verified", "gap not declared" |

The tests are in [test_knowledge_base.py](../../../ml/knowledge_base/validation/test_knowledge_base.py).

## API

Full details: [API contract](../07_KNOWLEDGE_BASE_API_CONTRACT.md).

| Check | Result |
| --- | --- |
| All paths for all 38 diseases, on a running server | 228 of 228 answered 200 |
| Speed on this computer | Median 2 ms, slowest 22 ms |
| Chemicals returned, at confidence 0.99 | None |
| Unknown disease, wrong crop, bad confidence, unknown section | 404, 404, 422, 422, with clear messages |
| Damaged or old files | Knowledge paths answer 503; predictions keep working |
| Existing fields and paths | None removed or renamed |
| Who calls it today | Nobody. We found no use in the backend or frontend |

### Changes

| Change | Reason |
| --- | --- |
| New `/farmer` path | One view that is safe to show as it is |
| Chemical section says `NOT_APPROVED_FOR_FARMER_DISPLAY` | An empty list did not explain itself |
| Lists show warnings and display blockers | Callers can see the limits without loading each entry |
| Error text for bad requests | It talked about an image file |

### Known limits

- The service has no login. Call it only from the backend, not from the app. API keys are roadmap task CRIT-4.
- `/farmer` text is in English only.
- The service and the validator each hold the display rule, because they ship separately. A test checks that they agree.

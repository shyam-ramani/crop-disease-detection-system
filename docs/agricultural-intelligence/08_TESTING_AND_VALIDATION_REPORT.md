# 08. Testing and validation report

Run on 2026-12-26 on Windows 11, on branch `phase-2-field-validation` with uncommitted changes, after the update to knowledge base 1.2.0. **No test failed.**

| Suite | Passed | Skipped | Failed |
| --- | ---: | ---: | ---: |
| AI service | 152 | 2 | 0 |
| ML: earlier experiments | 48 | 0 | 0 |
| ML: knowledge base and field template | 54 | 0 | 0 |
| ML: E7 experiment | 29 | 0 | 0 |
| Backend | 127 | 0 | 0 |
| Frontend | 7 | 0 | 0 |

The AI service total includes 46 tests added with the knowledge base and the safety rules; the 106 tests from before still pass. The 2 skips are expected on this PC: one needs permission to create symlinks, the other a GPU build in that environment.

Knowledge base validator: 38 entries, 67 sources, 0 errors. Version 1.2.0 made its rules stricter (see the [changelog](KNOWLEDGE_BASE_CHANGELOG.md)). In version 1.0.0 its first run found 11 problems. Most were gaps in the data, now corrected; the rest were rules that wrongly flagged product strengths and unchecked insecticide groups, and those rules were refined.

## What the new tests cover

| Area | Checks |
| --- | --- |
| Knowledge base | Structure, unique IDs, crop mapping, sources and links, evidence status, doses, unapproved chemicals, version match, every V1 class mapped, backend keys exist |
| Validator | 43 deliberate mistakes, each of which must be caught |
| Knowledge API | Every entry and section, error format, read-only, chemicals hidden, research status never shown as expert approval, and predictions still work when the files are damaged |
| Rosette safety | Marked in V1 and V2 at high and low confidence; exact safe message; no spray or aphid advice; class and confidence unchanged; every other class unchanged; works without the knowledge base |
| Experimental models | The service refuses files in an `experimental` folder and entries marked experimental |
| Field template | Matches the existing kit, passes its checking tool, and the labelling guide lists every disease code |
| E7 data | File hashes, no leaf group in two splits, copies and conflicting labels removed, damaged images, blocked classes not trained |
| E7 model | Class order, wrong or missing file refused, each status, not listed in the AI service |

## Live check

We started the service and called it over HTTP. The knowledge endpoints answered correctly, `/ready` was ready, and a cotton prediction worked as before. We repeated this for version 1.2.0 with V1 only: the new message, `safety_notice` and version were returned, and V2 was off. In the earlier check, a photo from the rosette training class was marked `EXPERT_VERIFICATION_REQUIRED` by both V1 (56% confident) and V2 (99.8% confident). V2 was turned on only for this check; it is still off by default.

We also ran the unchanged backend logic with rosette results. Document 10 has the outcome.

## Existing models

All 32 backed-up weight and configuration files are identical to the backup taken before this work (SHA-256). Of the settings, V2 remains off by default.

## Changes to existing files

| File | Change |
| --- | --- |
| `ai-service/app/main.py` | Loads the knowledge base and adds its endpoints |
| `ai-service/app/core/config.py`, `.env.example` | New optional `KNOWLEDGE_BASE_DIR` |
| `ai-service/app/api/routes.py`, `v2_routes.py`, `app/schemas/` | Rosette safety fields |
| `ai-service/app/utils/artifacts.py`, `app/services/model_manager.py` | Refuse experimental models |
| `ai-service/tests/test_model_manager.py` | New tests for that refusal |
| `ai-service/tests/conftest.py` | Also clears the knowledge base between tests. No test was weakened |
| `ai-service/app/core/label_safety.py`, `app/services/knowledge.py` | New files; updated for version 1.2.0 |
| `ai-service/README.md` | One new endpoint row |
| `ml/pytest.ini` | Also runs the knowledge base tests |

## Not tested

- Accuracy on Gujarat photos: none are available.
- Agricultural correctness: tests check structure and sourcing, not whether advice is right. That needs an expert.
- E7 on photos that are not plants.
- The Linux CI. It does not run the Python tests; it only checks that the AI service code compiles.

## To repeat

```powershell
ml\.venv\Scripts\python.exe ml\knowledge_base\validation\validate_kb.py
cd ml; .\.venv\Scripts\python.exe -m pytest
cd ..\ai-service; .\venv\Scripts\python.exe -m pytest -ra
cd ..\backend; npm test
cd ..\frontend; npm test
```

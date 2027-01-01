# Advanced AI: tests and gates for each phase

For: Member 1, Member 2 and the project lead. Date: 27 December 2026.

**In phases B to I we broke our own plan: the full tests ran once at the end, not after each phase. The end result is tested, but we cannot show in which phase a
problem would have come in. From now on, these gates apply. This is a proposal until the project lead agrees.**

## 1. Gates

| # | Gate | Proof to keep | Stop if |
| ---: | --- | --- | --- |
| 1 | Baseline before any change | Commit, list of open changes, full test numbers, checksums | A test already fails |
| 2 | Tests of the phase | Command, numbers, time | Any failure |
| 3 | Regression after each phase | Test files of every changed part, contract tests, `/predict` compared with the baseline | Any difference that was not planned |
| 4 | Full tests at a milestone | All groups, skipped tests with their reason | Any failure |
| 5 | Model files | Checksums of the 52 protected files | Any change |
| 6 | Security | Switch off by default, no secret in the files, logs, upload limits | Any open P0 |
| 7 | Integration | Backend and app against the AI service, in a test database | Any failure |
| 8 | Review by a person who did not write the code | Name, date, findings | No review |
| 9 | Release approval | Written, with name and date | No approval |

Gates 2, 3, 5 and 6 are needed for each phase. Gates 4, 7, 8 and 9 are needed for a milestone. **A program or an AI assistant can never fill in gates 8 and 9.**

## 2. Which tests after which change

| Changed | At least |
| --- | --- |
| A step in `image_analysis/` | `test_image_analysis.py`, `test_observation_comparison.py` |
| Settings, `main.py`, metrics or errors | The full tests of the AI service |
| Knowledge base | `ml/knowledge_base` and the tests of the AI service |
| Training or field tools | Their own group |
| Nothing but documents | Link check |

## 3. Record

| Field | Example |
| --- | --- |
| Phase, date, commit, open files | |
| Command and output file | Keep the output, not only the number |
| Passed, skipped, failed | Never "all tests passed" without numbers |
| Not done | With the reason |

## 4. State of phases B to I

| Gate | State |
| ---: | --- |
| 1 | Done: 1,998 passed, 2 skipped |
| 2 | Partly: the new tests ran during the work, without a report for each phase |
| 3 | **Not done for each phase** |
| 4 | Done at the end: 2,094 passed, 2 skipped, 0 failed |
| 5 | Done, repeated in the audit |
| 6 | Done by the developer, repeated in the audit |
| 7 | **Not done** |
| 8 | **Not done** |
| 9 | **Not done** |

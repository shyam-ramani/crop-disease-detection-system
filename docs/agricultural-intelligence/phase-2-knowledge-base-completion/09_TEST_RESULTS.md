# 9. Test results

For the project lead and developers. Run on 26 December 2026, after all changes.

**All tests passed: 682 passed, 0 failed, 2 skipped.**

| Check | Passed | Failed | Skipped | Time |
| --- | ---: | ---: | ---: | --- |
| Knowledge base validator | 38 entries, 67 sources | 0 errors | | About 1 second |
| AI service, part 1 | 199 | 0 | 0 | 71 s |
| AI service, part 2 | 183 | 0 | 2 | 71 s |
| ML: knowledge base and experiments | 300 | 0 | 0 | 57 s |

The knowledge base tests are 101 of the 300. There were 61 before this work.

## Commands

Run from the repository root in PowerShell. Node.js must be on the path, or 15 backend contract tests are skipped.

```powershell
ml\.venv\Scripts\python.exe ml\knowledge_base\validation\validate_kb.py

cd ai-service
venv\Scripts\python.exe -m pytest -q -rs      # all 384 tests; we ran them in two parts at once

cd ..\ml
.venv\Scripts\python.exe -m pytest -q
```

## Skipped

| Test | Reason |
| --- | --- |
| Symbolic link safety (`test_security_hardening.py`) | Windows needs administrator rights to create links |
| Graphics card test (`test_v2_reliability.py`) | The AI service environment uses the CPU version of PyTorch |

Both were skipped before this work too. There are no known failures from before.

In one earlier run Node.js was not on the path, so 15 more tests were skipped. We ran them again with Node.js and they passed.

## Live check

We started the real AI service on this computer and called the knowledge paths.

| Check | Result |
| --- | --- |
| 38 diseases, 6 paths each | 228 of 228 answered 200 |
| Chemical names returned | None |
| Farmer view for bacterial blight | Held back, with a message and no content |
| Rosette class | `EXPERT_VERIFICATION_REQUIRED` and a safe message |

## Environment

| Part | AI service | ML |
| --- | --- | --- |
| Python | 3.15.2 | 3.12.10 |
| PyTorch | 2.15.0, CPU | 2.6.0, CUDA 12.4 |
| Computer | Windows 11, about 6 GB of memory | Same |

## Not tested

- Backend and frontend test suites. We changed nothing there. The contract tests above do load the backend's own schemas.
- Linux, for these changes.
- Whether the facts are true. Tests check structure, sources and safety rules. Only an expert can confirm the content.

No existing test was removed or weakened. One test fixture for an approved entry now fills in more fields, because the approval rules became stricter.

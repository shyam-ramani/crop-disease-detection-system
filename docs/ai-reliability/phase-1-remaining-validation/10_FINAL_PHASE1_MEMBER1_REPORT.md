# 10. Final report: Member 1's remaining work in Phase 1

For the project lead, Member 2 and the institution. 26 December 2026.

> **Phase 1 is not complete.** Member 1 has prepared everything that is possible without new evidence.
>
> **Recommendation C: Phase 1 cannot safely continue without the project lead's approval or new evidence.** Needed are real photos, two experts, a Linux computer and a decision about V1's gap for wrong photos.

## Results

| Work | Result | State |
| --- | --- | --- |
| [Non-plant photos](02_REAL_NON_PLANT_VALIDATION_READINESS.md) | No usable real photo exists. The old set was also not clean. Specification and tool ready | Waits for photos |
| [Poor photos](03_POOR_QUALITY_PHOTO_VALIDATION.md) | The check sees 57% of a photo (median) and misses shadows and small leaves. The whole-photo method is not simply better | Waits for judged photos |
| [Gujarat](04_GUJARAT_FIELD_VALIDATION_READINESS.md) | Checklist and separation check ready. No approval, farm, expert or photo | Blocked |
| [Early leaf spot](05_EARLY_LEAF_SPOT_EXPERT_REVIEW.md) | "Six" not confirmed. 61 photos packed. **0 expert approvals** | Waits for experts |
| ["Healthy" limit](06_GROUNDNUT_HEALTHY_THRESHOLD_ANALYSIS.md) | Not enough evidence for a change. Stays at 0.70 | Waits for experts and photos |
| [Linux](07_LINUX_COMPATIBILITY_REPORT.md) | **Not tested.** No problem found in the service from Windows | Waits for a computer |
| [Whole service](08_INTEGRATED_AI_RELIABILITY_AUDIT.md) | 15 of 15 points met | Done |

## The most important facts

1. **V1 names wrong crops with confidence.** In a live test, a leaf of another crop was accepted as healthy groundnut (0.857).
2. **V1 may miss sick groundnut.** 27 of 483 sick test plants were shown as healthy. 22 of them have the early leaf spot label, which needs an expert.
3. **V1 is weak in new places.** It showed only 15 of 165 healthy Kenyan groundnut plants as healthy.
4. **We know nothing about Gujarat.** There is no photo from there.

## Tests and safety

| | |
| --- | --- |
| AI service tests | 368 passed, 0 failed, 2 skipped |
| ML tests | 260 passed, 0 failed |
| Linux tests | None run |
| Models, limits, settings | Unchanged |
| V1 default, V2 off | Unchanged |
| Member 2's files, existing documents | Unchanged |
| Downloads, training, contacts, commits | None |

## State of Member 1's work

| State | Work |
| --- | --- |
| **Completed** | Audit of data and tools; photo test tool; measurement of the photo check; separation check; review package; limit analysis; integrated audit |
| **Ready, waits for evidence** | Non-plant test, poor photo test, expert review, "healthy" limit |
| **Blocked by approval** | Field visits, sending photos to experts, better photo check, crop check, any training |
| **Not completed** | Test on Linux; anything that says how V1 works in Gujarat |

**Why not "the software side is complete"?** Almost. The service was never run on Linux, and we do not claim that without a test. The other work left for Member 1 depends on decisions or new evidence.

## Next actions

| Who | Action |
| --- | --- |
| **Project lead** | 1. Decide in writing about V1 without protection against wrong photos. 2. Decide on the pilot request. 3. Name two experts. 4. Provide a Linux computer |
| **Member 1** | After approval: run the Linux test, join the expert answers, repeat the "healthy" analysis, test the first photos |
| **Member 2** | Use the new warning fields in backend and app. Consider running the AI tests in the automatic check |
| **Experts** | Review the 61 photos independently |
| **Institution** | Check approval, consent forms, and data storage |

All blockers: [09](09_MEMBER1_REMAINING_BLOCKERS.md). Nothing here approves use by farmers, V2, or commercial use.

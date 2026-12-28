# Advanced AI: audit after phases B to I

For: the project lead, Member 1 and Member 2. Date: 27 December 2026.

**Status: `AUDIT_COMPLETE_RESEARCH_ONLY`. The module can be used for internal research on one computer, switched on by hand. It cannot influence what farmers see
today. It is not ready to be connected to the app, and farmers must not use it.**

**This is not an outside review.** The same AI assistant that wrote the code did this audit. It measured everything again through the real addresses, but a person who did not
write the code should still review it.

Marks: **[C]** seen in the code, **[T]** shown by a run today, **[R]** only reported, **[B]** blocked, evidence is missing.

## 1. Findings

| ID | Finding | Owner | Mark |
| --- | --- | --- | --- |
| **P0-1** | **The app shows a disease name also for held-back results of V1.** The backend uses `predicted_class` and never reads `prediction_status`. This existed before and does not come from the new module. A [tested patch](../integration-resolution/13_HELD_BACK_PREDICTION_FIX_REPORT.md) waits for Member 2 | Member 2 | C |
| P1-1 | The AI service has no login and by default listens on all network addresses. **If the module is switched on, everybody in the network can use it.** Start it with `AI_SERVICE_HOST=127.0.0.1` or `--host 127.0.0.1` for research. Patch for a key waits for decision 2 | All, then Member 1 | C |
| P1-2 | The answer does not say to which photo it belongs. Proposal: `image_sha256` | Member 1, after Member 2 agrees | C |
| P1-3 | Compose gives the AI service 10 s, but the service may take 12 s | Member 2 | C |
| P1-4 | Compose falls back to made-up mock results by default (`AI_FALLBACK_TO_MOCK=true`) | Member 2 | C |
| P1-5 | Tables, consent and owner check for photos and plants do not exist | Member 2, project lead | C |
| P2-1 | No photo from Gujarat, no expert label, no leaf with several labels, no plant over time, no photo of a person, animal, vehicle, building or soil | Team, experts | B |
| P2-2 | **On new sources the module accepted no diseased leaf correctly.** The 5 right answers were all healthy leaves | Member 1 | T |
| P2-3 | 6 of the 7 wrong names with a wrong crop were "bacterial blight" for a groundnut leaf | Member 1 | T |
| P2-4 | "Unknown disease" was also given to 5 of 52 healthy leaves from new sources | Member 1 | T |
| P2-5 | **Diseased leaves called healthy:** in one group from known sources (200 photos), 5 of the 8 wrong accepted names were "healthy" for a sick leaf. The added checks stopped none of the 5 | Member 1 | T |
| P3-1 | **Our own pages said that nothing is written to disk. This was wrong.** Uploads above 1 MB go to a temporary file for the time of the request, also in `/predict`. The pages are corrected | Member 1 | T |
| P3-2 | A switched-off address answers 404 to a normal request, but 405 to `GET` and 400 to a broken form. So a visitor can notice that it exists | Member 1 | T |
| P3-3 | 224 of the 1,101 photos of the recount are above 5 MB, the limit of the app. The app would refuse or shrink them | Member 1 | T |

**No P0 finding was found in the new module itself.**

## 2. Git

| Item | Value |
| --- | --- |
| Branch, commit | `phase-2-field-validation`, `8a02fed`, the same on GitHub |
| Staged, merge, rebase, stash | None |
| Open changes | 6 changed files in `ai-service/`, 19 new files or folders. The same before and after the audit, except for the audit pages |

## 3. Phases

The names follow the audit task. Our plan used other letters.

| Phase | Verified | Tests | Gap | Risk | Next |
| --- | --- | --- | --- | --- | --- |
| B. Photo type, quality, switch | Off unless the value is exactly `true`. Poor photos are held back. **Photo type is almost always `UNKNOWN`** [C, T] | Yes | Photos of other objects | Medium | Team photos |
| C. Better copy | The original stays unchanged, the copy can only hold back, its steps are listed. **There is no checksum of the original** [C] | Yes | `image_sha256` | Low | P1-2 |
| D. Crop | Only V2's crop check is loaded, no disease model of V2. `confirmed` is always `false` [C, T] | Yes | A check that works in new places | High if misused | Research only |
| E. Heat map, several diseases | 7 by 7 fields, called "area used by the model". `confirmed_diseases` is always empty. The label checks refuse contradictions [C] | Yes | Labels, outlines | Medium | Experts |
| F. Unknown, second model | Only holds back. No voting, no average [C]. **0 of 1,101 photos were made stronger** [T] | Yes | Independent second model | Medium | New data |
| G. Follow-up | Same farm, plant and crop, order in time, alike enough. Another model version is only noted [C, T] | Yes | Real plants | High if shown | Experts |
| H. Order of steps | Fixed order, trace, a failed step holds back [C, T]. **No language model anywhere** [C] | Yes | Load test | Low | Later |
| I. Evaluation, contract | Every number was repeated exactly [T]. Contract files fit the code [T] | Yes | Tests for each phase | Low | [Gates](10_PHASEWISE_TESTING_AND_RELEASE_GATES.md) |

Files read: all of `services/image_analysis/`, both schemas, `analysis_routes.py`, `predict_support.py`, `execution.py`, `main.py`, `config.py`, the AI client of the backend, and
Compose.

## 4. Is the module really separate?

| # | Question | Answer |
| ---: | --- | --- |
| 1 | Can `/predict` call it? | No. Only `main.py` and its own route import it [C]. For 6 requests, the last commit, "off" and "on" gave the same answers [T] |
| 2 | Can a request switch it on? | No. Tried with address, form field and header [T] |
| 3 | Missing or strange switch value? | Off for missing, empty, `0`, `1`, `yes`, `on`, `tru`, `enabled` [T] |
| 4 | Does a failed step lead to an accepted result? | No, `CHECK_MISSING` [C, T] |
| 5 | Can the second model or the copy improve a result? | No [C, T] |
| 6 | Can V2 influence farmers? | No. V2 is off, and the module is not connected [C] |
| 7 | Can the heat map be taken for an outline? | The answer says no, but a picture can mislead. Do not show it to farmers [C] |
| 8 | Can an unknown photo get a disease name? | **Yes, sometimes**: 7 of 200 photos with a wrong crop [T] |
| 9 | Is it reachable through the app? | No. The backend has no such call [C]. Directly in the network: see P1-1 |
| 10 | Camera data, logs, sizes | Pictures in the answer have no camera data. Logs have no photo or file name. Limit 10 MB for each request, plus 1 MB for the form [C] |

## 5. Numbers, calculated again

1,101 photos through `/predict` and `/v1/image-analyses`. No photo appears twice in a group, and none was in the training of V1. In brackets: 95% interval.

| Photos | | Accepted | Right of the accepted | Wrong of all | Right of all | Held back |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Same sources, 178 | V1 | 91.0% | 98.1% (95 to 99) | 1.7% | 89.3% | 9.0% |
| | All checks | 84.8% | 99.3% (96 to 100) | 0.6% | 84.3% | 15.2% |
| New source, known disease, cotton, 58 | V1 | 87.9% | 27.5% (17 to 41) | 63.8% | 24.1% | 12.1% |
| | All checks | 10.3% | 83.3% (44 to 97) | 1.7% | 8.6% | 89.7% |
| New source, known disease, groundnut, 100 | V1 | 16.0% | 25.0% (10 to 49) | 12.0% | 4.0% | 84.0% |
| | All checks | **0%** | none | 0% (0 to 4) | 0% | **100%** |
| New source, unknown disease, 165 | V1 | 61.2% | none can be right | 61.2% | | 38.8% |
| | All checks | 0% | | 0% (0 to 2) | | 100% |
| Wrong crop chosen, 200 | V1 | 49.0% | none can be right | 49.0% | | 51.0% |
| | All checks | 3.5% | | 3.5% (2 to 7) | | 96.5% |
| Other crops, 200 | V1 | 30.0% | none can be right | 30.0% | | 70.0% |
| | All checks | 0% | | 0% (0 to 2) | | 100% |

| Question | Answer |
| --- | --- |
| Safer? | **Yes**, fewer wrong names in every group |
| Better at recognising diseases? | **No.** It uses the same V1. The class is the same for all 1,101 photos |
| Does it just reject more? | **Mostly yes** on new sources |
| Who suffers? | All groundnut from the new source, and all diseased cotton from the new source, except one leaf that got a wrong name |
| New farms? | **Unknown.** No source names farms, and these photos were already used in earlier studies |

**Data.** The group "not seen by V1 and ResNet18" (200 photos) was mostly seen by V2's crop check in training. Its results are therefore too good for the crop check. The
178 photos above were seen by none of the models. The other-crop photos come from sources that the crop check knows.

**Heat map: 197 of 264 is right** [T]. There were 272 suitable photos. For 8 of them no fair comparison was possible. This shows that V1 reacts to the area, not that
the area is the diseased spot: nobody has marked the spots, a field covers 1/49 of the photo, and in 25% of the photos other areas mattered as much or more.

**Follow-up: repeated with the same numbers** [T]. All second photos are made by software from the first one. Nothing is known about real plants.

## 6. Protected files

| Files | Result |
| --- | --- |
| 52 model, class, limit and data files, with V1, V2 and ResNet18 | Unchanged |
| 32 files of the backup on drive D | Same as in the project |
| Backend, app, IoT, Compose, CI, model registry | No change against the last commit |

## 7. Tests of today

| Run | Result |
| --- | --- |
| Full tests, before the audit, same code | 2,094 passed, 2 skipped, 0 failed |
| Module and contract tests, during the audit | 118 passed |
| Backend or app together with the module | Not run, not connected |

## 8. Pages of this audit

| Topic | State | Page |
| --- | --- | --- |
| Member 2 | `REVIEW_READY`, no answer | [Checklist](06_MEMBER2_REVIEW_CHECKLIST.md) |
| Project lead | 6 decisions, all `PENDING` | [Decisions](07_PROJECT_LEAD_DECISIONS.md) |
| Team photos | Protocol ready, 0 photos | [Protocol](08_TEAM_TEST_PHOTO_PROTOCOL.md) |
| Gujarat | `BLOCKED_PENDING_APPROVAL_AND_DATA` | [Readiness](09_GUJARAT_FIELD_VALIDATION_READINESS.md) |
| Missing tests for each phase | Gates proposed | [Gates](10_PHASEWISE_TESTING_AND_RELEASE_GATES.md) |

## 9. Next steps

1. **Member 2 reviews the held-back patch (P0-1).** This matters more than anything in this module.
2. Decision 2 about the key, then the key check.
3. The team takes the test photos.
4. The project lead answers D1 to D6.
5. A person who did not write the code reviews the module.
6. Then `image_sha256`, tables and the field pilot.

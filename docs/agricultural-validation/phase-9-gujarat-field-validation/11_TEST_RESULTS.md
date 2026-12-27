# Phase 9 — Test results

For: the project team and reviewers. Date: 27 December 2026.

**All tests pass: 1,775 passed, 0 failed, 2 skipped. They show that the software follows its rules. They show nothing about crops, diseases or Gujarat.**

Every farm, plant, reviewer, signature and sensor value in these tests is invented. Their codes contain `_SYN_`, and they exist only in temporary folders.

## 1. Results

| Suite | Passed | Failed | Skipped |
| --- | ---: | ---: | ---: |
| **New: field validation** | 456 | 0 | 0 |
| Pipeline (Phase 8) | 177 | 0 | 0 |
| Older ML tests: knowledge base and field tools | 227 | 0 | 0 |
| Older ML tests: experiments | 73 | 0 | 0 |
| AI service | 842 | 0 | 2 |
| **Total** | **1,775** | **0** | **2** |
| Knowledge base check: 38 entries, 67 sources | 0 errors | | |

**The two skipped tests**

| Test | Reason |
| --- | --- |
| `test_security_hardening.py`, line 84 | Windows does not allow links to files without administrator rights |
| `test_v2_reliability.py`, line 236 | The service environment has no graphics card support |

Both were skipped in earlier phases too. No older test was changed or weakened.

## 2. Commands

Run from the project folder. We ran the suites in several parts at the same time to save time. Together the parts contain every test.

```powershell
$env:PYTHONUTF8 = "1"
ml\.venv\Scripts\python.exe -m pytest -c ml\pytest.ini -rs ml/field_validation/tests
ml\.venv\Scripts\python.exe -m pytest -c ml\pytest.ini -rs ml/pipeline/tests
ml\.venv\Scripts\python.exe -m pytest -c ml\pytest.ini -rs ml/knowledge_base ml/experiments/e6_field_collection
ml\.venv\Scripts\python.exe -m pytest -c ml\pytest.ini -rs ml/experiments --ignore=ml/experiments/e6_field_collection
ml\.venv\Scripts\python.exe ml\knowledge_base\validation\validate_kb.py
cd ai-service
venv\Scripts\python.exe -m pytest -rs
```

The contract tests of the AI service need Node on the search path.

## 3. The cases that the task asks for

**Field data**

| Case | Test |
| --- | --- |
| Missing metadata, invalid crop, unknown disease, missing consent, wrong time, unknown place | `test_each_problem_is_found` (38 cases) |
| Duplicate observations | `test_the_same_plant_and_visit_twice_is_a_duplicate` |
| Test rows among real ones, and the reverse | `test_test_rows_are_refused_in_a_real_dataset`, `test_real_codes_are_refused_among_test_rows` |
| Unproven labels | `test_an_unproven_label_is_reported_with_the_reason`, `test_a_label_that_the_experts_did_not_give_is_found` |
| Laboratory result without a complete record | `test_a_laboratory_result_needs_a_complete_record_of_this_plant` |

**Expert review**

| Case | Test |
| --- | --- |
| Missing qualification | `test_the_reviewer_must_be_qualified` |
| Missing decision | `test_a_review_without_a_decision_is_open` |
| Approval without login | `test_nothing_is_approved_without_a_login_system`, `test_an_approval_needs_a_signature_on_exactly_this_record` |
| Differing opinions | `test_differing_opinions_are_kept_and_never_outvoted` |
| Two reviews by one person | `test_a_second_review_of_the_same_person_is_not_a_second_opinion` |
| Expired review | `test_an_expired_approval_does_not_count` |
| Wrong place | `test_an_approval_holds_only_for_its_districts`, `test_a_photo_needs_approval_for_its_own_district` |
| Wrong version | `test_an_approval_of_another_version_does_not_count` |

**Model evaluation**

| Case | Test |
| --- | --- |
| Results for each class | `test_each_class_has_its_own_numbers` |
| Unknown disease | `test_any_name_for_a_wrong_crop_or_an_unknown_disease_is_unsafe` |
| Wrong crop | `test_even_the_right_name_is_unsafe_if_the_wrong_crop_was_chosen`, `test_other_crops_and_photos_without_a_plant_are_reported_apart` |
| Poor photo | `test_poor_photos_are_judged_and_their_warnings_counted` |
| Sure but wrong | `test_confident_errors_are_listed_worst_first` |
| Same farm in two parts | `test_groups_in_two_parts_are_found` |
| New farms | `test_v1_and_v2_have_no_result_on_new_farms`, `test_when_a_result_may_be_called_a_new_farm_result` |
| Calibration | `test_calibration_of_the_first_answer` |
| Class without photos | `test_a_class_without_photos_is_not_a_result` |
| Photo or table exchanged after the review | `test_the_model_must_have_scored_exactly_the_photos_that_the_experts_saw` |
| Intervals | `test_intervals_get_wider_when_photos_share_farms`, `test_one_farm_gets_no_interval_and_few_farms_no_conclusion` |

**Knowledge base**

| Case | Test |
| --- | --- |
| Statement without proof | `test_a_claim_from_a_source_that_was_never_read_in_full_is_unsupported` |
| Claim about Gujarat without evidence | `test_an_approval_for_gujarat_needs_evidence_from_gujarat` |
| Open conflict, missing source | `test_weak_content_is_named` |
| Content without approval | `test_today_all_38_entries_are_pending` |
| Expired approval, wrong place | `test_reviews_that_do_not_fit_leave_the_entry_pending` |

**Sensors**

| Case | Test |
| --- | --- |
| Missing, impossible or uncalibrated values | `test_a_bad_reading_is_named_and_left_out` (20 cases) |
| Old readings | `test_readings_outside_the_period_are_stale` |
| Gaps | `test_time_counts_only_between_close_readings` |
| Duration without proof | `test_one_reading_shows_no_duration` |
| Sensor without consent, or from another field | `test_a_sensor_needs_the_consent_of_the_farmer`, `test_a_sensor_history_must_exist_and_stand_in_the_same_field` |
| Made-up readings among real ones | `test_made_up_readings_are_refused_among_real_ones` |

**Approval gates**

| Case | Test |
| --- | --- |
| Missing consent, review, evidence or approver | `test_one_missing_item_blocks_the_release` (all 29 items) |
| Signature in place of missing facts | `test_a_signature_does_not_repair_missing_or_false_facts` |
| Missing limits | `test_limits_must_be_agreed_measured_and_met`, `test_limits_must_be_older_than_the_test` |
| Missing field data | `test_results_without_field_data_open_nothing_that_needs_them` |
| Approver without the right | `test_a_person_without_the_right_cannot_approve`, `test_a_program_cannot_approve_a_release` |
| Attempt to deploy by program | `test_no_command_deploys_or_approves`, `test_complete_evidence_opens_the_gates_and_still_deploys_nothing` |

## 4. Would the tests notice a fault?

We planted 204 faults in a copy of the program, one at a time, for example "accept a review without a signature".

| Run | Caught | Not caught |
| --- | ---: | ---: |
| First try | 182 | 22 |
| After we improved the tests and removed a rule that had no effect | **204** | **0** |

We also put 24 mistakes into a copy of these pages, such as a changed number or a missing message. An automatic test noticed all 24.

This does not prove that the program has no faults. The project files were not touched.

**Faults of our own that we found and corrected on the way**

- A sensor value with a time in the future was reported, but still used.
- A result file without a date escaped the rule that limits must be older than the test.
- A result file could be exchanged after the signature.
- Results for other crops and for photos without a plant could not be read by the final evaluation.
- A laboratory record could confirm a label without experts, and with missing details.
- Sensor histories were used without checking the farmer's consent, and a row could name the sensors of another field.
- A label could be exported although the experts had agreed on another one.
- A photo could be edited or exchanged between the expert review and the test.
- A field counted as free of a disease although somebody had recorded it there.
- One plant of another crop, or one declined reviewer, would have kept a gate closed forever.

## 5. One-time check with the real model

We sent invented pictures through all steps: tables, photo list, scoring with the unchanged V1, evaluation. All files fit together, and every report
said "TEST ROWS". Three software-made "wrong photos" were left out, as they should be. **These runs say nothing about the model**, so we give no numbers.

## 6. What stayed unchanged

| Item | Result |
| --- | --- |
| Model and data files | 52 of 52 checksums are the same |
| Backup of the models | 32 of 32 files match the project |
| 744 project files, recorded at the start | 743 are the same. `ml/pytest.ini` got one word: `field_validation` |
| V1 and V2 | V1 is the default, V2 is off |
| Files of Member 2 | None changed |
| Git | Same commit `c7e66c8`. Nothing staged, committed, stashed or removed |
| New files | 53: 38 in `ml/field_validation`, 15 on these pages |

## 7. Not tested

- Real field data, real reviewers, a real login system. None exists yet
- Linux and Docker
- Whether collectors and experts find the forms easy to use
- Two people working on the tables at the same time
- Very large datasets

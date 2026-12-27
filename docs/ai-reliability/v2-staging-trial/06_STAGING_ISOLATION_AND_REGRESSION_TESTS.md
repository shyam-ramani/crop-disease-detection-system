# 06. How the trial was kept apart, and the tests

For the AI team and Member 2. 26 December 2026. Status: **implemented and tested**.

## How V2 is selected

A command starts a separate process with its own copy of one model version. The web service is not involved.

```
ai-service\venv\Scripts\python.exe ml\evaluation\staging_trial.py --version v2
```

| Requirement | How it is met |
| --- | --- |
| Explicit choice | `--version` is required and has no default |
| No silent switch | If any file is missing or changed, the run stops with an error. It never uses the other version |
| Off by default, internal | Nothing in the service uses the tool, and there is no web address for it |
| Same behaviour as the service | It uses the service's own loading, photo checks and response builders |
| Cannot change models | It only reads them. It hashes the files before and after, and refuses to save a run if one changed |
| Traceable | Each run records a unique ID, version, model names, photo preparation, temperatures and file hashes. Each result repeats the ID and the version |
| Kept apart | Each run gets a new folder in `ml/evaluation/staging_runs/`, outside Git. It never touches the prediction history |
| Reversible | Delete the tool, its test and the results. Nothing else depends on them |

Two scripts could already compare the versions: `compare_v1_v2.py` and `analyse_decision_gates.py`. They always load both versions and keep no run ID, so they did not meet these rules.

## The 15 required tests

All are in [test_staging_trial.py](../../../ai-service/tests/test_staging_trial.py): **25 passed**.

| # | Requirement | Test |
| --- | --- | --- |
| 1, 2, 12 | V1 and V2 can be chosen, and the version is recorded | `test_the_chosen_version_is_used_and_recorded` |
| 3, 13 | V2 stays off, and the service answers with V1 | `test_v2_stays_off_and_the_service_still_answers_with_v1` |
| 4, 5 | Missing or changed models stop the run | `test_missing_or_changed_models_stop_the_run_without_fallback` |
| 6 | Unknown versions are refused | `test_unknown_versions_are_refused` |
| 7, 8, 9 | Model list, settings and weights do not change | `test_a_run_changes_no_registry_configuration_or_weight` |
| 10 | Results of V1 and V2 can be told apart | `test_results_are_kept_apart_and_say_which_version_made_them` |
| 11 | Run IDs are unique | `test_run_ids_are_unique` |
| 14 | Nothing from the trial appears in answers to farmers | `test_v2_stays_off_…` and `test_the_service_has_no_staging_code_or_address` |
| 15 | Predictions at the same time do not disturb each other | `test_runs_at_the_same_time_give_the_same_answers` |

Extra tests: a version must be chosen, environment settings cannot redirect a run, a file that changes during a run is noticed, and trial results equal the answers of the web service.

## All test suites

| Suite | Command | Result |
| --- | --- | --- |
| AI service | `python -m pytest -ra` in `ai-service` | **268 passed, 2 skipped** (243 before) |
| Machine learning | `ml\.venv\Scripts\python.exe -m pytest ml` | 227 passed |
| Backend, unchanged | `npm test` in `backend` | 127 passed |
| App, unchanged | `npm test` in `frontend` | 7 passed |

The Python suites ran in parallel parts. The two skipped tests need Windows developer rights and a graphics-card version of PyTorch.

## Repeat the trial

```
set PY=ai-service\venv\Scripts\python.exe
%PY% ml\evaluation\staging_trial.py --version v1 --sets labelled,other_crop,unknown_disease,unknown_disease_readable,generated
%PY% ml\evaluation\staging_trial.py --version v2 --sets labelled,other_crop,unknown_disease,unknown_disease_readable,generated
%PY% ml\evaluation\staging_trial.py --version v1 --sets wrong_crop --limit 300
%PY% ml\evaluation\staging_trial.py --version v2 --sets wrong_crop --limit 300
%PY% ml\evaluation\staging_trial.py --version v1 --sets labelled --fair-only --workers 1
%PY% ml\evaluation\staging_trial.py --version v2 --sets labelled --fair-only --workers 1
%PY% ml\evaluation\summarise_staging_trial.py RUN_FOLDERS --speed-runs SPEED_FOLDERS
```

The speed runs need an idle computer. Results: [summary](../../../ml/evaluation/staging_trial_results.json), [rejected groundnut photos](../../../ml/evaluation/staging_trial_groundnut_rejections.csv).

**Repeatability:** we changed the tool slightly after the large runs, to add a photo set and fix its folder check. The final tool then scored 178 of the same photos again with each version. All labels and statuses were the same, and one confidence differed by rounding. Compared with the previous work, no photo changed its V2 check result or its V1 low-confidence flag.

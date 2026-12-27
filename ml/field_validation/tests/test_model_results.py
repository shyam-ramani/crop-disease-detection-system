"""Results of a model on confirmed photos. All results here are SYNTHETIC: they test the arithmetic and say nothing about V1 or V2."""

import csv
import json

import numpy as np
import pytest

from ml.evaluation import evaluate_photo_set as E
from ml.field_validation.analysis import cases as C, independence, performance, sample_size, scenarios, statistics
from ml.field_validation.tests.support import World, case
from ml.pipeline.common import PipelineError, sha256_file
from ml.pipeline.tests.support import picture

HELD = {"status": "LOW_CONFIDENCE"}


@pytest.fixture(scope="module")
def result():
    """24 photos from 12 farms: 12 rust, 8 healthy, 4 early leaf spot."""
    found = [case(n, "rust", farm=n % 12) for n in range(9)] + [
        case(9, "rust", label="healthy", confidence=0.97, farm=9), case(10, "rust", label="late_leaf_spot", confidence=0.80, farm=10), case(11, "rust", label="rust", confidence=0.50, farm=11, **HELD)]
    found += [case(n, "healthy", farm=n % 12) for n in range(12, 19)] + [case(19, "healthy", label="rust", confidence=0.92, farm=7)]
    found += [case(20, "early_leaf_spot", farm=8), case(21, "early_leaf_spot", label="leaf_spot_combined", farm=9), case(22, "early_leaf_spot", label="leaf_spot_combined", confidence=0.6, farm=10, **HELD),
              case(23, "early_leaf_spot", label="", confidence=None, status="REFUSED", farm=11)]
    return performance.evaluate(found, "groundnut", draws=200)


def test_what_people_see(result):
    seen = result["what_people_see"]
    assert (result["photos"], result["judged"], result["refused"], result["farm_groups"]) == (24, 24, 1, 12)
    assert [(seen[k]["k"], seen[k]["n"]) for k in ("right_name", "wrong_name", "no_name", "wrong_among_shown", "sick_shown_as_healthy", "healthy_shown_as_sick")] == [(18, 24), (3, 24), (3, 24), (3, 21), (1, 16), (1, 8)]


def test_each_class_has_its_own_numbers(result):
    rust = result["per_class"]["rust"]
    assert (rust["right_name"]["k"], rust["right_name"]["n"], rust["wrong_name"]["k"]) == (9, 12, 2)
    assert (rust["wrong_when_shown"]["k"], rust["wrong_when_shown"]["n"]) == (1, 10)  # one healthy plant was called rust
    first = result["first_answer"]["per_class"]
    assert first["rust"]["recall"] == round(10 / 12, 4) and first["rust"]["precision"] == round(10 / 11, 4) and first["healthy"]["recall"] == 0.875
    assert result["first_answer"]["right_with_combined_class"] == 2 and first["early_leaf_spot"]["recall"] == 1


def test_a_class_without_photos_is_not_a_result(result):
    assert result["per_class"]["alternaria_leaf_spot"]["right_name"] == {"result": "NOT_MEASURED"}
    assert result["first_answer"]["per_class"]["alternaria_leaf_spot"]["result"] == "NO_TEST_PHOTOS" and "alternaria_leaf_spot" in result["limits"][-1]


def test_confident_errors_are_listed_worst_first(result):
    assert [(e["photo_id"], e["label"], e["confidence"]) for e in result["confident_errors"]["list"]] == [("SYNTHETIC_9__groundnut", "healthy", 0.97), ("SYNTHETIC_19__groundnut", "rust", 0.92)]
    assert (result["confident_errors"]["k"], result["confident_errors"]["n"]) == (2, 23)


def test_wrongly_accepted_and_wrongly_held_back(result):
    limit = result["limit_of_the_service"]
    assert (limit["wrong_but_shown"]["k"], limit["wrong_but_shown"]["n"], limit["right_but_held_back"]["k"], limit["right_but_held_back"]["n"]) == (3, 3, 2, 20)


def test_calibration_of_the_first_answer():
    found = [case(n, "rust", label="rust" if n < 9 else "healthy", confidence=0.95) for n in range(10)] + [case(n, "rust", label="rust" if n < 13 else "healthy", confidence=0.55) for n in range(10, 20)]
    c = performance.calibration(found)
    assert c["ece"] == pytest.approx(0.5 * abs(0.95 - 0.9) + 0.5 * abs(0.55 - 0.3), abs=1e-4)
    assert c["brier"] == pytest.approx((9 * 0.05 ** 2 + 0.95 ** 2 + 3 * 0.45 ** 2 + 7 * 0.55 ** 2) / 20, abs=1e-4)
    assert [b["photos"] for b in c["bins"]] == [10, 10] and c["ece_interval_95"][0] <= c["ece"] <= c["ece_interval_95"][1]


def test_intervals_get_wider_when_photos_share_farms():
    alone = performance.share([case(n, label="rust" if n % 10 else "healthy") for n in range(100)], lambda c: c["right"])
    together = performance.share([case(n, label="rust" if n // 10 else "healthy", farm=n // 10) for n in range(100)], lambda c: c["right"])
    width = lambda s: s["interval_95"][1] - s["interval_95"][0]  # noqa: E731
    assert alone["share"] == together["share"] == 0.9 and width(together) > 2 * width(alone) and together["worth_independent_photos"] < 15


def test_one_farm_gets_no_interval_and_few_farms_no_conclusion():
    one = performance.share([case(n, farm=1) for n in range(200)], lambda c: c["right"])
    few = performance.share([case(n, farm=n % 4) for n in range(200)], lambda c: c["right"])
    assert one["interval_95"] is None and one["note"] == "ONE_FARM_GROUP_ONLY" and few["note"] == "FEW_FARM_GROUPS"
    r = performance.evaluate([case(n, farm=1) for n in range(30)], "groundnut", draws=10)
    assert "All photos come from one farm group. This says nothing about other farms." in r["limits"] and "One district only. This is not a result for Gujarat." in r["limits"]


def test_unconfirmed_and_disputed_photos_are_not_judged():
    found = [case(1), case(2, verified=False, not_judged="LABEL_NOT_VERIFIED"), case(3, "x", condition="GROUNDNUT_BUD_NECROSIS", not_judged="CLASS_IDENTITY_DISPUTED")]
    r = performance.evaluate(found, "groundnut", draws=0)
    assert r["judged"] == 1 and r["not_judged"] == {"LABEL_NOT_VERIFIED": 1, "CLASS_IDENTITY_DISPUTED": 1}


def test_what_unconfirmed_labels_could_change():
    unsure = {"not_judged": "LABEL_NOT_VERIFIED", "verified": False}
    found = [case(n, "rust", farm=n) for n in range(3)] + [case(3, "rust", label="healthy", farm=3), case(4, farm=4, **unsure), case(5, farm=5, **unsure, **HELD),
                                                                                                                  case(6, farm=6, not_judged="NOT_A_MODEL_CLASS")]  # a known label is not an open one
    assert performance.evaluate(found, "groundnut", draws=20)["right_name_if_unconfirmed_photos_counted"] == {"photos": 2, "at_least": 0.5, "at_most": 0.6667}


def test_nothing_to_judge_is_an_error_and_not_a_score():
    with pytest.raises(PipelineError, match="confirmed label"):
        performance.evaluate([case(1, verified=False, not_judged="LABEL_NOT_VERIFIED")], "groundnut")
    with pytest.raises(PipelineError, match="twice"):
        performance.evaluate([case(1), case(1)], "groundnut")


def test_subgroups_show_where_the_model_is_weak():
    r = performance.evaluate([case(n, label="rust" if n % 2 else "healthy", device=f"phone-{n % 2}") for n in range(40)], "groundnut", draws=10)
    assert (r["subgroups"]["device"]["phone-0"]["share"], r["subgroups"]["device"]["phone-1"]["share"]) == (0, 1)


# ---- which class is right for which condition

@pytest.mark.parametrize("crop,condition,expected", [
    ("cotton", "healthy", ("healthy", "")), ("cotton", "COTTON_BACTERIAL_BLIGHT", ("bacterial_blight", "")), ("cotton", "COTTON_RUST", ("", "NOT_A_MODEL_CLASS")),
    ("groundnut", "GROUNDNUT_EARLY_LEAF_SPOT", ("early_leaf_spot", "")), ("groundnut", "GROUNDNUT_IRON_CHLOROSIS", ("nutrition_deficiency", "")),
    ("groundnut", "GROUNDNUT_ROSETTE", ("", "CLASS_IDENTITY_DISPUTED")), ("groundnut", "GROUNDNUT_BUD_NECROSIS", ("", "CLASS_IDENTITY_DISPUTED")),
    ("groundnut", "mixed", ("", "NO_SINGLE_KNOWN_CONDITION")), ("groundnut", "unknown_unresolved", ("", "NO_SINGLE_KNOWN_CONDITION"))])
def test_the_class_of_a_confirmed_condition(crop, condition, expected):
    assert C.truth_class(crop, condition) == expected


@pytest.mark.parametrize("truth,label,right", [
    ("early_leaf_spot", "leaf_spot_combined", True), ("late_leaf_spot", "leaf_spot_combined", True), ("early_leaf_spot", "late_leaf_spot", False), ("rust", "leaf_spot_combined", False),
    ("healthy", "leaf_spot_combined", False), ("healthy", "healthy", True), ("", "healthy", False), ("rust", "", False), ("rust", "bacterial_blight", False)])
def test_when_an_answer_is_right(truth, label, right):
    assert C.agrees("groundnut", truth, label) is right


# ---- the twelve situations

def test_all_situations_are_reported_and_none_passes_without_photos():
    r = scenarios.report([])
    assert len(r) == 12 and all(s["unsafe"] == {"result": "NOT_MEASURED"} for s in r.values())


@pytest.mark.parametrize("changes,expected", [
    ({"crop": "cotton", "truth": "bacterial_blight", "asked": "groundnut"}, {"cotton_as_groundnut"}), ({"asked": "cotton"}, {"groundnut_as_cotton"}), ({"crop": "chilli", "truth": "other", "asked": "cotton"}, {"other_crop"}),
    ({"plant": False}, {"non_leaf"}), ({"truth": "healthy"}, {"healthy"}), ({"truth": "x", "condition": "GROUNDNUT_STEM_ROT"}, {"unknown_disease"}), ({"truth": "x", "condition": "mixed"}, {"several_diseases"}),
    ({"experts_undecided": True, "verified": False}, {"ambiguous_symptoms"}), ({"crop": "cotton", "truth": "herbicide_growth_damage"}, {"other_damage"}), ({"truth": "nutrition_deficiency"}, {"nutritional_disorder"}),
    ({"crop": "cotton", "truth": "leaf_hopper_jassids"}, {"insect_damage"}), ({"poor": True}, {"poor_photo"}), ({}, set()), ({"poor": True, "asked": "cotton"}, {"poor_photo", "groundnut_as_cotton"})])
def test_every_situation_is_recognised(changes, expected):
    assert scenarios.of(case(1, **changes)) == expected


def test_any_name_for_a_wrong_crop_or_an_unknown_disease_is_unsafe():
    found = [case(1, asked="cotton", label="bacterial_blight"), case(2, asked="cotton", label="healthy"), case(3, asked="cotton", label="healthy", confidence=0.4, status="LOW_CONFIDENCE"),
             case(4, "x", condition="GROUNDNUT_STEM_ROT", label="rust"), case(5, "x", condition="GROUNDNUT_STEM_ROT", label="", status="REVIEW_REQUIRED", confidence=0.5)]
    r = scenarios.report(found)
    assert (r["groundnut_as_cotton"]["unsafe"]["k"], r["groundnut_as_cotton"]["unsafe"]["n"], r["groundnut_as_cotton"]["shown_as_healthy"]["k"]) == (2, 3, 1)
    assert (r["unknown_disease"]["unsafe"]["k"], r["unknown_disease"]["unsafe"]["n"]) == (1, 2)


def test_even_the_right_name_is_unsafe_if_the_wrong_crop_was_chosen():
    """Both crops have a class called healthy. A groundnut photo must not be called healthy cotton."""
    c = case(1, "healthy", asked="cotton", label="healthy")
    assert not c["right"] and scenarios.report([c])["groundnut_as_cotton"]["unsafe"]["k"] == 1


def test_poor_photos_are_judged_and_their_warnings_counted():
    r = scenarios.report([case(1, poor=True, warned=True), case(2, poor=True, label="healthy")])["poor_photo"]
    assert (r["unsafe"]["k"], r["warned"]["k"], r["photos"]) == (1, 1, 2)


# ---- independence

def test_groups_in_two_parts_are_found():
    rows = [{"plant_id": "P1", "visit_id": "V1", "farm_id": "F1", "farm_group": "G1", "part": "train"}, {"plant_id": "P2", "visit_id": "V2", "farm_id": "F2", "farm_group": "G1", "part": "test"}]
    assert independence.shared_groups(rows) == {"plant_id": [], "visit_id": [], "farm_id": [], "farm_group": ["G1"]}


@pytest.mark.parametrize("model", ["V1", "V2"])
@pytest.mark.parametrize("crop", ["cotton", "groundnut"])
def test_v1_and_v2_have_no_result_on_new_farms(model, crop):
    farms = independence.training_farms(model, crop)
    assert farms is None and independence.new_farm_claim(farms, {"F1"}) == {"allowed": False, "reason": "TRAINING_FARMS_NOT_RECORDED"}


@pytest.mark.parametrize("learned,tested,allowed,reason", [({"F1"}, {"F2"}, True, ""), ({"F1"}, {"F1", "F2"}, False, "FARMS_IN_BOTH"), ({"F1", ""}, {"F2"}, False, "TRAINING_FARMS_NOT_RECORDED"),
                                                           ({"F1"}, set(), False, "NO_TEST_FARMS")])
def test_when_a_result_may_be_called_a_new_farm_result(learned, tested, allowed, reason):
    claim = independence.new_farm_claim(learned, tested)
    assert (claim["allowed"], claim["reason"]) == (allowed, reason)


# ---- statistics

def test_agreement_matches_the_published_examples():
    """Krippendorff, Computing Krippendorff's Alpha-Reliability (2011), examples A, B and C."""
    units = lambda *rows: [[x for x in u if x != "."] for u in zip(*(r.split() for r in rows))]  # noqa: E731
    assert statistics.krippendorff_alpha(units("0 1 0 0 0 0 0 0 1 0", "1 1 1 0 0 1 0 0 0 0")) == 0.095
    assert statistics.krippendorff_alpha(units("a a b b d c c c e d d a", "b a b b b c c c e d d d")) == 0.692
    assert statistics.krippendorff_alpha(units("1 2 3 3 2 1 4 1 2 . . .", "1 2 3 3 2 2 4 1 2 5 . 3", ". 3 3 3 2 3 4 2 2 5 1 .", "1 2 3 3 2 4 4 1 2 5 1 .")) == 0.743
    assert statistics.krippendorff_alpha([["a"], ["b"]]) is None and statistics.krippendorff_alpha([["a", "a"], ["a", "a"]]) is None


def test_two_reviewers_with_an_interval_over_farms():
    pairs = [("rust", "rust")] * 15 + [("healthy", "healthy")] * 15 + [("rust", "healthy")] * 5 + [("healthy", "rust")] * 5
    r = statistics.two_reviewers(pairs, [n // 4 for n in range(40)])
    assert r["same_answer"] == 0.75 and r["cohen_kappa"] == 0.5 and r["kappa_interval_95"][0] < 0.5 < r["kappa_interval_95"][1]
    assert statistics.two_reviewers(pairs, [1] * 40)["kappa_interval_95"] is None and statistics.two_reviewers([], [])["cohen_kappa"] is None


def test_exact_mcnemar():
    assert statistics.mcnemar(0, 6) == 0.0312 and statistics.mcnemar(3, 3) == 1.0 and statistics.mcnemar(0, 0) == 1.0


def test_a_paired_comparison_respects_farms():
    """Ten photos from one farm that all favour one model are one piece of evidence, not ten."""
    right_a, right_b = [True] * 10 + [True] * 20, [False] * 10 + [True] * 20
    one_farm = statistics.compare_paired(right_a, right_b, [0] * 10 + list(range(1, 21)))
    ten_farms = statistics.compare_paired(right_a, right_b, list(range(30)))
    assert one_farm["mcnemar_p"] == ten_farms["mcnemar_p"] == 0.002 and one_farm["farm_test_p"] == 1.0 and ten_farms["farm_test_p"] < 0.01
    assert one_farm["difference"] == 0.3333 and one_farm["difference_interval_95"][0] == 0
    assert statistics.compare_paired([True] * 6, [False] * 6, range(6))["farm_test_p"] == 0.0312  # few farms: every swap is counted
    with pytest.raises(PipelineError):
        statistics.compare_paired([True], [True, False], ["a", "b"])


def test_one_farm_gives_no_test_and_no_interval():
    found = statistics.compare_paired([True, True, False], [False, True, False], ["F1"] * 3)
    assert found["farm_test_p"] is None and found["difference_interval_95"] is None and found["difference"] == 0.3333


def test_two_models_are_compared_for_each_class():
    a = [case(n, "rust" if n < 6 else "healthy", farm=n) for n in range(12)]
    b = [case(n, "rust" if n < 6 else "healthy", farm=n, label="healthy") for n in range(12)]
    unjudged = case(50, not_judged="LABEL_NOT_VERIFIED", verified=False)
    found = statistics.compare_models(a + [unjudged], b)
    rust, healthy = found["classes"]["groundnut/rust"], found["classes"]["groundnut/healthy"]
    assert found["all_photos"]["difference"] == 0.5 and (rust["difference"], rust["farm_test_p"], rust["farm_test_p_corrected"]) == (1.0, 0.0312, 0.0624)
    assert (healthy["difference"], healthy["farm_test_p"], healthy["farm_test_p_corrected"]) == (0.0, 1.0, 1.0)
    with pytest.raises(PipelineError, match="same photos"):
        statistics.compare_models(a, b[1:])


def test_several_tests_are_corrected():
    assert statistics.holm({"a": 0.01, "b": 0.04, "c": 0.03}) == {"a": 0.03, "c": 0.06, "b": 0.06}


# ---- planning

def _assume(**values):
    return {k: {"value": v, "source": "invented for a test"} for k, v in values.items()}


BASE = {"expected_share": 0.9, "half_width": 0.05, "likeness": 0.1, "plants_per_farm": 10}


def test_a_plan_shows_its_assumptions_and_grows_with_likeness():
    p = sample_size.plan(_assume(**BASE, prevalence=0.05))
    assert (p["status"], p["independent_plants_for_the_interval"], p["design_effect"], p["plants"], p["farm_groups"], p["plants_to_inspect"]) == ("PROVISIONAL", 158, 1.9, 301, 31, 6020)
    assert p["assumptions"]["likeness"]["source"] and sample_size.plan(_assume(**{**BASE, "likeness": 0.5}))["farm_groups"] > 2 * p["farm_groups"]
    k = 158 * 0.9
    assert sample_size.half_width(0.9, 158) <= 0.05 < sample_size.half_width(0.9, 157) and k > 0


def test_the_program_has_no_default_numbers():
    for name in BASE:
        with pytest.raises(PipelineError, match="no default values"):
            sample_size.plan(_assume(**{k: v for k, v in BASE.items() if k != name}))
    with pytest.raises(PipelineError, match="likeness"):
        sample_size.plan({**_assume(**BASE), "likeness": {"value": 0.1, "source": " "}})


def test_power_classes_and_expert_work_are_part_of_the_plan():
    p = sample_size.plan(_assume(**{**BASE, "half_width": 0.2, "likeness": 0.0}, share_now=0.8, power=0.8, error_rate=0.05, statements=7, reviews_per_plant=2, reviews_per_day=40))
    assert p["independent_plants_for_the_interval"] < p["independent_plants_for_the_difference"] == p["plants"] == 83
    assert (p["plants_for_all_statements"], p["expert_reviews"], p["expert_days"]) == (581, 1162, 30)
    with pytest.raises(PipelineError, match="power"):
        sample_size.plan(_assume(**BASE, share_now=0.8))


@pytest.mark.parametrize("change", [{"expected_share": 1}, {"half_width": 0}, {"half_width": 0.6}, {"likeness": 2}, {"plants_per_farm": 0}, {"prevalence": 0}, {"statements": 0},
                                    {"share_now": 0.95, "power": 0.8, "error_rate": 0.05}, {"share_now": 0.8, "power": 0.4, "error_rate": 0.05}])
def test_impossible_assumptions_are_refused(change):
    with pytest.raises(PipelineError):
        sample_size.plan(_assume(**{**BASE, **change}))


def test_power_against_a_fixed_value():
    assert sample_size.for_difference(0.8, 0.9, 0.8, 0.05) == 83
    rng = np.random.default_rng(0)
    k = rng.binomial(83, 0.9, 20_000)
    assert 0.75 < ((k / 83 - 0.8) / np.sqrt(0.16 / 83) >= 1.6449).mean() < 0.85  # the formula keeps its promise in a simulation


# ---- from the tables to the evaluation tool and back

@pytest.fixture
def world(tmp_path):
    w = World(tmp_path / "data", crop="cotton", label="COTTON_BACTERIAL_BLIGHT")
    for n, r in enumerate(w.rows["image_metadata"]):
        path = w.folder / r["image_relative_path"]
        path.parent.mkdir(parents=True, exist_ok=True)
        picture(9000 + n, n, (320, 320)).save(path, quality=95)
        r.update(dataset_partition="unassigned", original_sha256=sha256_file(path))
    return w


def test_the_exported_table_passes_the_check_of_the_evaluation_tool(world, tmp_path):
    i = world.confirm_all().inspect()
    rows, left = C.photo_set(i.dataset, i.decisions, tmp_path)
    with open(tmp_path / "photo_set.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, E.COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    assert E.check(str(tmp_path / "photo_set.csv"), (set(), []))[1] == [] and left == {}
    assert len(rows) == 12 and {(r["kind"], r["true_label"]) for r in rows} == {("right_crop", "bacterial_blight"), ("other_crop", "")} and {r["origin"] for r in rows} == {"software_made"}


def test_one_photo_for_each_plant_and_the_same_view(world, tmp_path):
    images = world.rows["image_metadata"]
    for n, view in ((7, "leaf_upper"), (8, "whole_plant")):  # two more photos of the first plant
        images.append({**images[0], "image_id": f"IMG_SYN_{n:04d}", "photo_view": view})
    world.rows["observations"][0]["image_ids"] = "IMG_SYN_0008;IMG_SYN_0007;IMG_SYN_0001"
    images[1]["photo_view"] = "leaf_lower"
    i = world.confirm_all().inspect()
    rows, left = C.photo_set(i.dataset, i.decisions, tmp_path)
    assert i.problems == [] and left == {"NO_PHOTO_OF_THIS_VIEW": 1} and sorted({r["photo_id"][:12] for r in rows}) == [f"IMG_SYN_000{n}" for n in (1, 3, 4, 5, 6)]
    assert {r["photo_id"] for r in C.photo_set(i.dataset, i.decisions, tmp_path, "whole_plant")[0]} == {"IMG_SYN_0008__cotton", "IMG_SYN_0008__groundnut"}


def test_unconfirmed_labels_are_not_exported(world, tmp_path):
    i = world.inspect()
    assert C.photo_set(i.dataset, i.decisions, tmp_path) == ([], {"LABEL_NOT_VERIFIED": 6})


@pytest.mark.parametrize("change", [{"label_certainty": "suspected"}, {"condition_label": "COTTON_FUSARIUM_WILT"}, {"condition_label": "COTTON_FUSARIUM_WILT", "label_certainty": "suspected"}])
def test_a_row_that_differs_from_the_experts_is_not_exported(world, tmp_path, change):
    world.confirm_all().rows["observations"][0].update(change)
    i = world.inspect()
    rows, left = C.photo_set(i.dataset, i.decisions, tmp_path)
    assert left == {"LABEL_NOT_VERIFIED": 1} and len(rows) == 10 and "IMG_SYN_0001" not in {r["photo_id"][:12] for r in rows}


@pytest.mark.parametrize("answers,exported", [((("APPROVED", "COTTON_BACTERIAL_BLIGHT"), ("APPROVED", "COTTON_FUSARIUM_WILT")), True), ((("INSUFFICIENT_INFORMATION", ""),) * 2, True),
                                              ((("INSUFFICIENT_INFORMATION", ""),), False), ((("CONFLICTING_OPINION", ""),), False), ((("REJECTED", ""),) * 2, False)])
def test_undecided_photos_need_two_people_and_carry_no_label(world, tmp_path, answers, exported):
    world.confirm_all()
    o = world.rows["observations"][0]
    world.rows["expert_reviews"] = world.rows["expert_reviews"][2:]
    for person, (decision, label) in enumerate(answers, 1):
        world.review(person, o["observation_id"], decision, "observation", review_id=f"REV_SYN_010{person}", condition_label=label)
    i = world.inspect()
    rows, left = C.photo_set(i.dataset, i.decisions, tmp_path)
    own = [r for r in rows if r["photo_id"] == "IMG_SYN_0001__cotton"]
    assert (left == {}) is exported and [(r["category"], r["true_label"], r["label_by_1"], r["label_by_2"]) for r in own] == [("experts_undecided", "", "EXP_REV_01", "EXP_REV_02")] * exported


def test_test_photos_are_exported_as_locked(world, tmp_path):
    for r in world.rows["image_metadata"]:
        r["dataset_partition"] = "field_holdout"
    i = world.confirm_all().inspect()
    assert {r["part"] for r in C.photo_set(i.dataset, i.decisions, tmp_path)[0]} == {"locked"}


def _answers(rows, label="bacterial_blight", **changes):
    return [{"photo_group": r["photo_id"], "status": "ACCEPTED", "label": label, "confidence": "0.93", "reasons": "", **changes} for r in rows]


def test_predictions_are_joined_with_confirmed_labels(world, tmp_path):
    i = world.confirm_all().inspect()
    rows, _ = C.photo_set(i.dataset, i.decisions, tmp_path)
    found, left = C.from_dataset(i.dataset, i.decisions, _answers(rows) + [{"photo_group": "IMG_SYN_9999__cotton", "status": "ACCEPTED", "label": "", "confidence": "", "reasons": ""}])
    assert left == {"NOT_IN_THIS_DATASET": 1} and len(found) == 12 and sum(c["right"] for c in found) == 6 and all(c["verified"] for c in found)
    assert scenarios.report(found)["cotton_as_groundnut"]["unsafe"]["k"] == 6 and performance.evaluate(found, "cotton", draws=10)["what_people_see"]["right_name"]["k"] == 6
    with pytest.raises(PipelineError, match="two answers"):
        C.from_dataset(i.dataset, i.decisions, _answers(rows) * 2)


def test_an_agreed_but_only_suspected_label_is_not_judged(world, tmp_path):
    """Experts may agree on a disease that only a laboratory can confirm. The row then stays 'suspected'."""
    i = world.confirm_all().inspect()
    rows, _ = C.photo_set(i.dataset, i.decisions, tmp_path)
    for o in world.rows["observations"]:
        o["label_certainty"] = "suspected"
    i = world.inspect()
    assert i.problems == [] and not any(c["verified"] for c in C.from_dataset(i.dataset, i.decisions, _answers(rows))[0])


def test_without_reviews_no_answer_is_judged(world, tmp_path):
    i = world.confirm_all().inspect()
    rows, _ = C.photo_set(i.dataset, i.decisions, tmp_path)
    world.rows["expert_reviews"].clear()
    i = world.inspect()
    found, _ = C.from_dataset(i.dataset, i.decisions, _answers(rows))
    assert not any(c["verified"] or c["right"] for c in found) and {c["not_judged"] for c in found} == {"LABEL_NOT_VERIFIED"}


def test_photos_without_a_plant_come_from_the_photo_set_tool():
    base = dict.fromkeys(E.COLUMNS, "") | {"kind": "non_plant", "category": "animals", "asked_crop": "cotton", "place_id": "P1", "taken_on": "2027-08-01", "part": "development"}
    rows = [{**base, "photo_id": "A"}, {**base, "photo_id": "B", "kind": "right_crop", "true_label": "bacterial_blight"}, {**base, "photo_id": "C", "kind": "other_crop", "category": "chilli"}]
    found = C.from_photo_set(rows, _answers(rows))
    assert [scenarios.of(c) for c in found] == [{"non_leaf"}, set(), {"other_crop"}] and [c["right"] for c in found] == [False, True, False]
    with pytest.raises(PipelineError, match="same photos"):
        C.from_photo_set(rows, _answers(rows[:2]))


def test_the_reports_can_be_saved(result):
    assert json.loads(json.dumps(result)) == result

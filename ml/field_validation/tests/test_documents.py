"""The pages of Phase 9 and the program must say the same. If one of them changes alone, a test here fails. Page 14 also shows that nothing is approved."""

import csv
import json
import re
from pathlib import Path

import pytest

from ml.field_validation import __main__ as cli
from ml.field_validation.analysis import sample_size
from ml.field_validation.analysis.scenarios import SCENARIOS
from ml.field_validation.expert_review import identity, knowledge, materials, policy
from ml.field_validation.reports import gates, readiness
from ml.field_validation.schemas import DISTRICTS, TABLES
from ml.field_validation.tests.support import NOW
from ml.field_validation.validation import tables
from ml.pipeline.common import CROPS, ROOT

PAGES = ROOT / "docs" / "agricultural-validation" / "phase-9-gujarat-field-validation"
NAMES = ("INITIAL_AUDIT", "EXPERT_REVIEW_PROTOCOL", "GUJARAT_FIELD_PROTOCOL", "CONSENT_AND_DATA_GOVERNANCE", "IMAGE_COLLECTION_STANDARD", "MODEL_VALIDATION_METHODOLOGY", "KNOWLEDGE_BASE_REVIEW",
         "ENVIRONMENTAL_AND_RISK_VALIDATION", "STATISTICAL_ANALYSIS_PLAN", "FIELD_DATA_SCHEMA", "TEST_RESULTS", "MEMBER_2_INTEGRATION_HANDOFF", "KNOWN_LIMITATIONS", "FINAL_PHASE9_REPORT")


def page(number: int) -> str:
    return (PAGES / f"{number:02d}_{NAMES[number - 1]}.md").read_text(encoding="utf-8")


def rows(number: int, heading: str) -> list:
    """The cells of the first table under a heading, without its two top lines."""
    text = re.search(rf"^#+ [^\n]*{re.escape(heading)}[^\n]*\n(.*?)(?=^#|\Z)", page(number), re.M | re.S)[1]
    lines = re.search(r"(?:^\|[^\n]*\n)+", text, re.M)[0].splitlines()
    return [[cell.strip() for cell in line.strip("|").split("|")] for line in lines[2:]]


def codes(cells) -> set:
    return {code for cell in cells for code in re.findall(r"`([^`]+)`", cell)}


def source(*files) -> str:
    return "".join((Path(cli.__file__).parent / f).read_text(encoding="utf-8") for f in files)


@pytest.fixture(scope="module")
def today():
    """The state of the project without any field data and without a login system."""
    return readiness.Inspection(None, identity.NoLogin(), NOW)


def test_all_fourteen_pages_exist():
    assert all(page(n).startswith("# ") for n in range(1, 15))


def test_the_review_page_shows_all_38_entries_as_they_are_today(today):
    records = today.knowledge()
    assert all(knowledge.markdown(records, crop) in page(7) for crop in CROPS)
    with open(PAGES / "07_KNOWLEDGE_BASE_REVIEW_RECORDS.csv", encoding="utf-8", newline="") as f:
        assert list(csv.DictReader(f)) == [{k: str(v) for k, v in r.items()} for r in records]


@pytest.mark.parametrize("name", TABLES)
def test_the_schema_page_shows_every_column(name):
    shown = rows(10, f"`{name}.csv`")
    assert [(r[0], r[1], r[3]) for r in shown] == [(f"`{c}`", "Yes" if rule.get("required") else "", rule["about"]) for c, rule in TABLES[name].items()]
    for r in shown:
        rule = TABLES[name][r[0].strip("`")]
        if "values" in rule and r[0] != "`district`":
            assert codes([r[2]]) - {";"} == set(rule["values"]), r[0]
    assert f"One of the {len(DISTRICTS)} districts" in page(10)


def test_the_schema_page_explains_every_problem_code():
    program = source("validation/tables.py", "validation/observations.py", "validation/environment.py", "expert_review/records.py")
    known = {*re.findall(r'problems\.add\("([a-z_]+)"', program), *tables._IF_EMPTY.values(), *tables._IF_WRONG.values(), "missing_metadata", "label_not_for_crop"}
    assert codes(r[0] for r in rows(10, "Problems that the check reports")) == known


def test_the_protocol_page_matches_the_review_rules():
    proposals = policy.load_proposals()
    assert codes(r[1] for r in rows(2, "What is reviewed")) == set(policy.CATEGORIES)
    assert codes(r[1] for r in rows(2, "Who may review")) == set(policy.ROLES)
    assert codes(r[0] for r in rows(2, "The six answers")) == set(TABLES["expert_reviews"]["decision"]["values"])
    program = source("expert_review/records.py", "expert_review/identity.py")
    messages = set(re.findall(r'"([A-Z]+(?:_[A-Z]+)+)"', program)) - {*TABLES["expert_reviews"]["decision"]["values"], "OTHER_VERSION"}  # the last one is a state, its message is VERSION_MISMATCH
    listed, disputes = codes(r[1] for r in rows(2, "When an approval counts")), re.search(r"^## 8\..*?^\| Case", page(2), re.M | re.S)[0]
    assert listed <= messages <= listed | codes([disputes])
    decisions = rows(2, "Review policy: six open decisions")
    assert len(decisions) == len(policy._RULES) == 6 and decisions[0][1] == str(proposals["minimum_independent_reviewers"]) and {r[3] for r in decisions} == {"No"}
    questions = len(proposals["categories_needed"]["kb_entry"])
    assert f"{21 * questions} questions (21 entries × {questions})" in page(2) and f"{17 * questions} (17 × {questions})" in page(2)


def test_the_method_page_lists_the_twelve_situations():
    assert codes(r[1] for r in rows(6, "Wrong crops and unknown problems")) == set(SCENARIOS) and len(SCENARIOS) == 12


def test_the_rules_page_lists_every_rule_and_reason():
    assert codes(r[0] for r in rows(8, "The present rules")) == {number for _, number in (*materials.risk_rules(), *materials.environment_descriptions())}
    reasons = re.findall(r'(?:left\["|reasons"\]\.append\(")([A-Z_]+)"', source("validation/environment.py"))
    assert codes(r[1] for r in rows(8, "could a disease rule be tested")) == set(reasons) and len(set(reasons)) == 8


def _plan(**values) -> dict:
    return sample_size.plan({k: {"value": v, "source": "example on page 9"} for k, v in values.items()})


def test_the_examples_on_the_statistics_page_can_be_repeated():
    percent = lambda text: int(re.search(r"\d+", text)[0]) / 100  # noqa: E731
    examples = re.findall(r"^\| (\d+%) \| (±\d+ points) \| ([\d.]+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \|$", page(9), re.M)
    assert len(examples) == 7
    for line in examples:
        expected, half, likeness, each, single, plants, farms = line
        found = _plan(expected_share=percent(expected), half_width=percent(half), likeness=float(likeness), plants_per_farm=int(each))
        assert [found["independent_plants_for_the_interval"], found["plants"], found["farm_groups"]] == [int(single), int(plants), int(farms)], line
    basis = {"expected_share": 0.9, "half_width": 0.1, "likeness": 0.1, "plants_per_farm": 10}
    better = _plan(**basis, share_now=0.8, power=0.8, error_rate=0.05)
    assert f"{better['independent_plants_for_the_difference']} independent plants are needed. That is {better['plants']} plants from\n  {better['farm_groups']} farm groups" in page(9)
    rare = _plan(**basis, prevalence=0.05, statements=9, reviews_per_plant=2, reviews_per_day=60)
    assert f"{rare['plants']} sick plants mean about {rare['plants_to_inspect']:,} inspected plants" in page(9)
    assert f"{rare['plants_for_all_statements']} plants, {rare['expert_reviews']:,} reviews, {rare['expert_days']} expert days" in page(9)


def test_the_final_page_shows_every_gate_item_as_open(today):
    form = gates.form()
    found = gates.evaluate(form, readiness.facts(today, {}, form["subject"]), {}, today.login, NOW)
    for n, gate in enumerate(found["gates"].values(), 1):
        assert [(r[0], r[1]) for r in rows(14, f"Gate {n}: {gate['title']} — {gate['status']}")] == [(f"`{k}`", v["question"]) for k, v in gate["items"].items()]
        assert gate["status"] == "BLOCKED" and all(v["status"] == "INCOMPLETE" for v in gate["items"].values())
    for name, text in readiness.statuses(today, found, {}).items():
        assert f"| `{name}` | {text} |" in page(14)


def test_every_command_on_the_pages_works_as_written():
    commands, seen = next(a for a in cli._parser()._actions if a.dest == "command").choices, set()
    for n in range(1, 15):
        for line in re.findall(r"^[^\n]*-m ml\.field_validation ([^\n#]*)", "\n".join(re.findall(r"```powershell\n(.*?)```", page(n), re.S)), re.M):
            name, options = line.split()[0], set(re.findall(r"--[a-z-]+", line))
            parser = commands[name]
            assert options <= set(parser._option_string_actions) and all(options & set(a.option_strings) for a in parser._actions if a.required), (n, line)
            seen.add(name)
    assert {"init", "check", "knowledge", "review-sheet", "disagreements", "photo-set", "evaluate", "status", "sample-size", "risk-evidence"} <= seen


def test_the_results_page_names_real_tests():
    named = set(re.findall(r"`(test_\w+)`", page(11)))
    program = source(*(f"tests/{f.name}" for f in (Path(cli.__file__).parent / "tests").glob("test_*.py")))
    assert len(named) > 40 and not {name for name in named if f"def {name}(" not in program}


def test_the_checksum_example_for_member_2_is_right():
    text, expected = re.search(r"^(\{\"explanation\".*\})\n([0-9a-f]{64})$", page(12), re.M).groups()
    assert identity.digest({**json.loads(text), "approval_reference": "is not part of the checksum"}) == expected

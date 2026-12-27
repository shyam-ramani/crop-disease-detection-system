"""Check one table on its own: columns, required values, codes, dates, personal data, and whether real and made-up rows are mixed."""

import re
from collections import Counter
from datetime import datetime

from ml.experiments.e6_field_collection.field_dataset import PERSONAL, label_error
from ml.field_validation.common import INDIA, REAL, SYNTHETIC, Problems, day, items, moment
from ml.field_validation.schemas import TABLES

_IF_EMPTY = {"region": "unknown_geographic_scope", "district": "unknown_geographic_scope", "consent_ref": "missing_consent", "decision": "missing_decision",
             "qualification": "missing_qualification"}
_IF_WRONG = {"crop": "invalid_crop", "region": "unknown_geographic_scope", "district": "unknown_geographic_scope", "consent_ref": "missing_consent"}


def _cell(problems, where, row, column, rule, origin, now) -> None:
    value = row[column]
    if not value:
        if rule.get("required") or column in _IF_EMPTY:
            problems.add(_IF_EMPTY.get(column, "missing_metadata"), where, f"{column} is empty")
        return
    wrong = _IF_WRONG.get(column, "invalid_value")
    allowed = rule.get("values") or rule.get("by_crop", {}).get(row.get("crop"))
    for part in items(value) if rule.get("list") else [value]:
        code = part.replace("_SYN_", "_GJ_") if origin == SYNTHETIC else part
        if (allowed and part not in allowed) or ("pattern" in rule and not re.fullmatch(rule["pattern"], code)):
            problems.add(wrong, where, f"{column}='{part}'")
    if rule.get("label"):
        text = label_error(value, row.get("crop", ""), collector=True)
        if text:
            problems.add("unknown_disease" if "not a known" in text else "label_not_for_crop", where, f"{column}: {text}")
    if "whole_number_from" in rule and not (re.fullmatch(r"\d{1,6}", value) and int(value) >= rule["whole_number_from"]):
        problems.add("invalid_value", where, f"{column}='{value}'")
    if "kind" in rule:
        found = day(value) if rule["kind"] == "date" else moment(value)
        latest = now.astimezone(INDIA).date() if rule["kind"] == "date" else now
        if found is None:
            problems.add("invalid_timestamp", where, f"{column}='{value}'")
        elif found > latest and not rule.get("may_be_future"):
            problems.add("invalid_timestamp", where, f"{column}={value} is in the future")
    if not {"values", "by_crop", "pattern", "label", "kind", "whole_number_from"} & set(rule) and column != "value":
        for kind, pattern in PERSONAL.items():
            if pattern.search(value):
                problems.add("personal_data", where, f"{column} looks like it holds a {kind}")


def _origin(problems, where, row, key, pattern, origin) -> None:
    """A made-up row never belongs to field data, and the other way round. Photos from the internet belong to neither."""
    made_up = any("_SYN_" in v for v in row.values()) or row.get("data_origin") == SYNTHETIC or "template example" in row.get("notes", "").lower()
    if origin == REAL and made_up:
        problems.add("synthetic_in_real_data", where, "a test row in a dataset of real observations")
    elif row.get("data_origin", origin) not in (origin, ""):
        problems.add("not_field_data", where, f"data_origin={row['data_origin']}; this dataset holds only {origin}")
    elif origin == SYNTHETIC and "_GJ_" in pattern and "_SYN_" not in row[key]:
        problems.add("real_code_in_test_data", where, "codes of test rows carry _SYN_")


def check(name: str, header, rows: list, origin: str, now: datetime) -> Problems:
    problems, columns = Problems(), TABLES[name]
    key = next(iter(columns))
    if header is None or set(header) != set(columns):
        found = set(header or ())
        problems.add("wrong_columns", name, f"missing {sorted(set(columns) - found)}, unexpected {sorted(found - set(columns))}")
        return problems  # the other rules need these columns
    for value, n in Counter(r[key] for r in rows).items():
        if value and n > 1:
            problems.add("duplicate_id", f"{name}:{value}", f"used {n} times")
    for line, row in enumerate(rows, 2):
        where = f"{name}:{row[key] or f'line {line}'}"
        for column, rule in columns.items():
            _cell(problems, where, row, column, rule, origin, now)
        _origin(problems, where, row, key, columns[key]["pattern"], origin)
    return problems

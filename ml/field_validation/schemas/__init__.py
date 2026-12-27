"""The new tables. Values that the photo tables already define are taken from there."""

import json
from pathlib import Path

from ml.experiments.e6_field_collection.field_dataset import TABLES as PHOTO_TABLES

_FILE = json.loads((Path(__file__).parent / "tables.json").read_text(encoding="utf-8"))
SCHEMA_VERSION = _FILE["schema_version"]
DISTRICTS = tuple(_FILE["gujarat_districts"])


def _complete(rule: dict) -> dict:
    rule = dict(rule)
    if "same_as" in rule:
        table, column = rule.pop("same_as").split(".")
        rule = {**{k: v for k, v in PHOTO_TABLES[table][column].items() if k in ("pattern", "values", "by_crop")}, **rule}
    if "values_from" in rule:
        rule["values"] = _FILE[rule.pop("values_from")]
    return rule


TABLES = {name: {column: _complete(rule) for column, rule in columns.items()} for name, columns in _FILE["tables"].items()}

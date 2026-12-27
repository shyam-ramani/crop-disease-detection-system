"""Shared parts: the list of problems, dates and moments, and two files of the service that this package reads."""

import importlib.util
import re
import sys
from datetime import date, datetime, timedelta, timezone

from ml.pipeline.common import ROOT

REAL, SYNTHETIC = "gujarat_field", "synthetic_test"
INDIA = timezone(timedelta(hours=5, minutes=30))
ALL_OF_GUJARAT = "Gujarat"


class Problems(list):
    """Everything that is wrong, as data. Nothing is ever repaired."""

    def add(self, code: str, where: str, detail: str = "") -> None:
        self.append({"code": code, "where": where, "detail": detail})

    def codes(self) -> set:
        return {p["code"] for p in self}


def day(text: str):
    """A date, or None."""
    try:
        return date.fromisoformat(text) if re.fullmatch(r"\d{4}-\d\d-\d\d", text) else None
    except ValueError:
        return None


def moment(text: str):
    """An exact moment, or None. A time without its zone is not a moment."""
    try:
        found = datetime.fromisoformat(text)
    except ValueError:
        return None
    return found.astimezone(timezone.utc) if found.tzinfo else None


def items(text: str) -> list:
    """The parts of a cell that holds a list."""
    return [part.strip() for part in text.split(";") if part.strip()]


def service_module(path: str):
    """A file of the AI service that needs nothing but Python. It is read from there, so its numbers exist only once."""
    name = "field_validation_" + re.sub(r"\W", "_", path)
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, ROOT / "ai-service" / "app" / "services" / path)
        sys.modules[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules[name])
    return sys.modules[name]

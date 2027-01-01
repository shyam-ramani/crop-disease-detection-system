"""Keeps the metadata of photos (EXIF, GPS position, camera, XMP) out of the log, at every level and for every handler.

It works on log records only. Photos, predictions and answers are never touched. Two sources are covered:
1. Pillow, which logs every EXIF value at DEBUG: its messages go nowhere.
2. Every other record, also those of uvicorn: a value or an error text that comes from Pillow or speaks of image metadata is
   replaced. The kind of error and the lines of code stay. Ordinary messages and errors are not changed.

It cannot recognise a bare value without any hint, such as the text "Canon". So never log anything read from a photo.
"""

import logging
import re
import traceback
from collections.abc import Mapping
from typing import Any, Iterator, List

WITHHELD = "[withheld: may hold image metadata]"
# The last part is a printed bytes value: that is how raw EXIF blocks look.
_HINT = re.compile(
    r"exif|gps|\bxmp|iptc|maker_?note|geo_?tag|latitude|longitude|(camera|lens|body)[ _-]?(make|model|serial|owner)|\bb['\"]", re.IGNORECASE)


def _from_pillow(module: Any) -> bool:
    return str(module).split(".")[0] == "PIL"


def is_sensitive(value: Any) -> bool:
    if value is None or isinstance(value, (bool, int, float)):
        return False
    if isinstance(value, (bytes, bytearray, memoryview)) or _from_pillow(type(value).__module__):
        return True
    if isinstance(value, BaseException):
        return any(_error_is_sensitive(e) for e in _chain(value))
    return bool(_HINT.search(str(value)))


def _chain(exc: BaseException) -> Iterator[BaseException]:
    """The error with its causes and, for a group, its members."""
    todo: List[BaseException] = [exc]
    seen = set()
    while todo:
        e = todo.pop(0)
        if id(e) not in seen:
            seen.add(id(e))
            yield e
            todo += [x for x in (e.__cause__, e.__context__, *getattr(e, "exceptions", ())) if isinstance(x, BaseException)]


def _error_is_sensitive(exc: BaseException) -> bool:
    if any(_from_pillow(frame.f_globals.get("__name__")) for frame, _ in traceback.walk_tb(exc.__traceback__)):
        return True
    return any(_HINT.search(str(text)) for text in (exc, *getattr(exc, "__notes__", ())))


def _traceback_without_texts(exc: BaseException) -> str:
    """Where it happened and which kind of error, for the error and everything behind it."""
    return "\nRelated error:\n".join(
        "".join(traceback.format_tb(e.__traceback__)) + f"{type(e).__module__}.{type(e).__qualname__}: {WITHHELD}" for e in _chain(exc))


def safe_fields(fields: Mapping) -> dict:
    return {k: WITHHELD if is_sensitive(v) or _HINT.search(str(k)) else v for k, v in fields.items()}


def _clean(record: logging.LogRecord) -> None:
    # logging takes a single dictionary as the values themselves, and the Exif object of Pillow counts as one
    if is_sensitive(record.msg) or _from_pillow(type(record.args).__module__):
        record.msg, record.args = WITHHELD, ()
    elif isinstance(record.args, Mapping):
        record.args = safe_fields(record.args)
    elif record.args:  # the number of values must stay: uvicorn's access log needs all of its five
        record.args = tuple(WITHHELD if is_sensitive(a) else a for a in record.args)
    exc = record.exc_info[1] if isinstance(record.exc_info, tuple) else None
    if exc is not None and is_sensitive(exc):
        record.exc_text = _traceback_without_texts(exc)  # every logging.Formatter prints this instead of the error


def install() -> None:
    """Safe to call more than once. Works before and after other handlers are set up."""
    pillow = logging.getLogger("PIL")
    pillow.setLevel(logging.CRITICAL)
    pillow.propagate = False  # also if a module of Pillow gets its own level
    if not pillow.handlers:
        pillow.addHandler(logging.NullHandler())

    make = logging.getLogRecordFactory()
    if getattr(make, "removes_image_metadata", False):
        return

    def factory(*args: Any, **kwargs: Any) -> logging.LogRecord:
        record = make(*args, **kwargs)
        try:
            _clean(record)
        except Exception:  # a value that cannot be checked is not written, and logging never stops a request
            record.msg, record.args, record.exc_info, record.exc_text = WITHHELD, (), None, None
        return record

    factory.removes_image_metadata = True
    logging.setLogRecordFactory(factory)

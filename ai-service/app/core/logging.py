"""Logging setup: one UTC timestamp format and a per-request id on every line."""

import json
import logging
import time
from contextvars import ContextVar
from typing import Any

from app.core import log_privacy

request_id_var: ContextVar[str] = ContextVar("request_id", default="-")


class RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get()
        return True


def _utc(record: logging.LogRecord) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(record.created)) + f".{int(record.msecs):03d}Z"


class TextFormatter(logging.Formatter):
    def formatTime(self, record: logging.LogRecord, datefmt: str | None = None) -> str:
        return _utc(record)


class JsonFormatter(logging.Formatter):
    """One JSON object per line. Event fields become keys of their own."""

    def format(self, record: logging.LogRecord) -> str:
        line = {
            "timestamp": _utc(record), "level": record.levelname, "logger": record.name,
            "request_id": getattr(record, "request_id", "-"),
        }
        fields = getattr(record, "event_fields", None)
        line.update({"event": record.event_name, **fields} if fields is not None else {"message": record.getMessage()})
        if record.exc_info:
            line["exception"] = record.exc_text or self.formatException(record.exc_info)
        return json.dumps(line, default=str)


def log_event(logger: logging.Logger, level: int, event: str, **fields: Any) -> None:
    """Log `event key=value ...`. Pass only safe values: no image data, file names, tokens or personal data."""
    if logger.isEnabledFor(level):
        fields = log_privacy.safe_fields(fields)
        text = " ".join(f"{k}={','.join(map(str, v)) or 'none' if isinstance(v, (list, tuple)) else v}"
                        for k, v in fields.items())
        logger.log(level, "%s %s", event, text, extra={"event_name": event, "event_fields": fields})


def configure_logging(level: str, fmt: str = "text") -> None:
    log_privacy.install()  # first, and also when the host process has its own handlers
    handler = logging.StreamHandler()
    handler.addFilter(RequestIdFilter())
    handler.setFormatter(JsonFormatter() if fmt == "json" else TextFormatter(
        "%(asctime)s | %(levelname)s | %(name)s | request_id=%(request_id)s | %(message)s"))
    # No-op when the host process (e.g. pytest) has already configured the root logger.
    logging.basicConfig(level=getattr(logging, level.upper(), logging.INFO), handlers=[handler])

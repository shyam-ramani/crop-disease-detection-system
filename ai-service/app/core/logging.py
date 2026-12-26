"""Logging setup with a per-request id on every line."""

import logging
from contextvars import ContextVar

request_id_var: ContextVar[str] = ContextVar("request_id", default="-")


class RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get()
        return True


def configure_logging(level: str) -> None:
    handler = logging.StreamHandler()
    handler.addFilter(RequestIdFilter())
    handler.setFormatter(
        logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | request_id=%(request_id)s | %(message)s")
    )
    # No-op when the host process (e.g. pytest) has already configured the root logger.
    logging.basicConfig(level=getattr(logging, level.upper(), logging.INFO), handlers=[handler])

"""Safe, machine-readable API errors."""

from fastapi import HTTPException

_DEFAULT_CODES = {
    400: "INVALID_IMAGE",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    413: "FILE_TOO_LARGE",
    415: "UNSUPPORTED_FORMAT",
    422: "INVALID_REQUEST",
    500: "INTERNAL_ERROR",
    503: "MODEL_UNAVAILABLE",
    504: "INFERENCE_TIMEOUT",
}


class ServiceError(HTTPException):
    """HTTPException carrying a stable error_code; detail must be safe to show publicly."""

    def __init__(self, status_code: int, error_code: str, detail: str) -> None:
        super().__init__(status_code=status_code, detail=detail)
        self.error_code = error_code


def error_code_for(exc: Exception, status_code: int) -> str:
    return getattr(exc, "error_code", None) or _DEFAULT_CODES.get(status_code, "HTTP_ERROR")
